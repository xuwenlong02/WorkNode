/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.verify;

import com.ohos.hapsigntool.entity.ContentDigestAlgorithm;
import com.ohos.hapsigntool.entity.Pair;
import com.ohos.hapsigntool.entity.SignatureAlgorithm;
import com.ohos.hapsigntool.error.ProfileException;
import com.ohos.hapsigntool.error.VerifyCertificateChainException;
import com.ohos.hapsigntool.hap.entity.SigningBlock;
import com.ohos.hapsigntool.hap.utils.HapUtils;
import com.ohos.hapsigntool.hap.verify.VerifyResult;
import com.ohos.hapsigntool.hap.verify.VerifyUtils;
import com.ohos.hapsigntool.hap.verify.X509CertificateSelector;
import com.ohos.hapsigntool.profile.model.BundleInfo;
import com.ohos.hapsigntool.profile.model.Provision;
import com.ohos.hapsigntool.utils.CertUtils;
import com.ohos.hapsigntool.utils.DigestUtils;
import com.ohos.hapsigntool.utils.LogUtils;
import com.ohos.hapsigntool.zip.ZipDataInput;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.security.DigestException;
import java.security.InvalidKeyException;
import java.security.NoSuchAlgorithmException;
import java.security.NoSuchProviderException;
import java.security.PublicKey;
import java.security.SignatureException;
import java.security.cert.CRLException;
import java.security.cert.CertificateEncodingException;
import java.security.cert.CertificateException;
import java.security.cert.X509CRL;
import java.security.cert.X509CRLEntry;
import java.security.cert.X509Certificate;
import java.security.interfaces.DSAKey;
import java.security.interfaces.DSAParams;
import java.security.interfaces.ECKey;
import java.security.interfaces.RSAKey;
import java.text.DateFormat;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.Date;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;
import org.bouncycastle.cert.X509CRLHolder;
import org.bouncycastle.cert.X509CertificateHolder;
import org.bouncycastle.cert.jcajce.JcaX509CRLConverter;
import org.bouncycastle.cert.jcajce.JcaX509CertificateConverter;
import org.bouncycastle.cms.CMSException;
import org.bouncycastle.cms.CMSSignedData;
import org.bouncycastle.cms.SignerId;
import org.bouncycastle.cms.SignerInformation;
import org.bouncycastle.cms.SignerInformationStore;
import org.bouncycastle.util.Store;

public class HapVerify {
    private static final LogUtils LOGGER = new LogUtils(HapVerify.class);
    private static final DateFormat FORMAT = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss");
    private ZipDataInput beforeApkSigningBlock;
    private ByteBuffer signatureSchemeBlock;
    private ZipDataInput centralDirectoryBlock;
    private ZipDataInput eocd;
    private List<SigningBlock> optionalBlocks;
    private boolean isPrintCert;

    public HapVerify(ZipDataInput beforeApkSigningBlock, ByteBuffer signatureSchemeBlock, ZipDataInput centralDirectoryBlock, ZipDataInput eocd, List<SigningBlock> optionalBlocks) {
        this.beforeApkSigningBlock = beforeApkSigningBlock;
        this.signatureSchemeBlock = signatureSchemeBlock;
        this.centralDirectoryBlock = centralDirectoryBlock;
        this.eocd = eocd;
        this.optionalBlocks = optionalBlocks;
    }

    public HapVerify() {
    }

    public VerifyResult verify() {
        Map<Integer, SigningBlock> blockMap = this.optionalBlocks.stream().collect(Collectors.toMap(SigningBlock::getType, block -> block));
        if (blockMap.containsKey(0x20000004)) {
            SigningBlock profileBlock;
            ArrayList<SigningBlock> blocks = new ArrayList<SigningBlock>();
            SigningBlock propertyBlock = blockMap.get(0x20000003);
            if (propertyBlock != null) {
                blocks.add(propertyBlock);
            }
            if ((profileBlock = blockMap.get(0x20000002)) == null) {
                return new VerifyResult(false, 10014, "Profile block not found in HAP file");
            }
            blocks.add(profileBlock);
            ByteBuffer oldSignatureBlockBuffer = this.signatureSchemeBlock.slice();
            VerifyResult verifyResultOld = this.parserSigner(this.signatureSchemeBlock, blocks);
            if (!verifyResultOld.isVerified()) {
                LOGGER.error("Verify old signature block failed");
                return verifyResultOld;
            }
            LOGGER.info("Verify old signature block success");
            try {
                this.checkProfileAndSignatureCert(profileBlock.getValue(), verifyResultOld);
            }
            catch (VerifyHapException e) {
                return new VerifyResult(false, 10014, "Check profile and signer certificate failed: " + e.getMessage());
            }
            byte[] oldSignatureBlock = new byte[oldSignatureBlockBuffer.remaining()];
            oldSignatureBlockBuffer.get(oldSignatureBlock);
            blocks.add(new SigningBlock(0x20000000, oldSignatureBlock));
            if (blockMap.containsKey(0x20000005)) {
                blocks.add(blockMap.get(0x20000005));
            }
            byte[] reSignatureBlockBytes = blockMap.get(0x20000004).getValue();
            ByteBuffer reSignatureBlockBuffer = ByteBuffer.wrap(reSignatureBlockBytes);
            VerifyResult enterpriseReSignVerifyResult = this.parserSigner(reSignatureBlockBuffer, blocks);
            enterpriseReSignVerifyResult.setSignatureSchemeBlock(oldSignatureBlock);
            return enterpriseReSignVerifyResult;
        }
        return this.parserSigner(this.signatureSchemeBlock, this.optionalBlocks);
    }

    private void checkProfileAndSignatureCert(byte[] profileContent, VerifyResult verifyResult) throws VerifyHapException {
        X509Certificate certFromProvision;
        Pair<Provision, String> provision;
        if (profileContent == null || profileContent.length == 0) {
            return;
        }
        try {
            provision = VerifyUtils.parseProfile(profileContent);
        }
        catch (ProfileException e) {
            throw new VerifyHapException("Parse profile content failed", e);
        }
        String appDistributionType = provision.getFirst().getAppDistributionType();
        if (!Provision.isEnterpriseApp(appDistributionType)) {
            throw new VerifyHapException("The input file is not an enterprise application");
        }
        try {
            certFromProvision = this.getCertFromProvision(provision.getFirst());
            if (certFromProvision == null) {
                throw new VerifyHapException("Find certificate from profile failed");
            }
        }
        catch (VerifyCertificateChainException | CertificateException e) {
            throw new VerifyHapException("Get certificate from profile error", e);
        }
        List<X509Certificate> signatureCerts = this.getSignatureCerts(verifyResult);
        if (signatureCerts.isEmpty()) {
            throw new VerifyHapException("Can not find signer certificate");
        }
        for (X509Certificate signatureCert : signatureCerts) {
            if (!certFromProvision.equals(signatureCert)) continue;
            return;
        }
        throw new VerifyHapException("Certificate in profile do not match signer certificate");
    }

    private X509Certificate getCertFromProvision(Provision provision) throws CertificateException, VerifyCertificateChainException, VerifyHapException {
        if (provision == null) {
            throw new VerifyHapException("Provision is null");
        }
        String type = provision.getType();
        String certString = Provision.isBuildTypeRelease(type) ? Optional.ofNullable(provision.getBundleInfo()).map(BundleInfo::getDistributionCertificate).orElse("") : Optional.ofNullable(provision.getBundleInfo()).map(BundleInfo::getDevelopmentCertificate).orElse("");
        if (certString.isEmpty()) {
            throw new VerifyHapException("Certificate in profile is empty");
        }
        List<X509Certificate> certs = CertUtils.generateCertificates(certString.getBytes(StandardCharsets.UTF_8));
        if (certs == null || certs.size() != 1) {
            throw new VerifyHapException("Certificate in profile is invalid");
        }
        return certs.get(0);
    }

    private List<X509Certificate> getSignatureCerts(VerifyResult verifyResult) throws VerifyHapException {
        Store<X509CertificateHolder> certificateHolderStore = verifyResult.getCertificateHolderStore();
        if (certificateHolderStore == null) {
            return Collections.emptyList();
        }
        List<SignerInformation> signerInfos = verifyResult.getSignerInfos();
        if (signerInfos == null || signerInfos.isEmpty()) {
            return Collections.emptyList();
        }
        ArrayList<X509Certificate> signerCerts = new ArrayList<X509Certificate>();
        JcaX509CertificateConverter converter = new JcaX509CertificateConverter();
        try {
            for (SignerInformation signerInfo : signerInfos) {
                X509CertificateSelector selector;
                Collection<X509CertificateHolder> matches;
                SignerId sid = signerInfo.getSID();
                if (sid == null || (matches = certificateHolderStore.getMatches(selector = new X509CertificateSelector(sid))) == null || matches.isEmpty()) continue;
                for (X509CertificateHolder match : matches) {
                    signerCerts.add(converter.getCertificate(match));
                }
            }
        }
        catch (CertificateException e) {
            throw new VerifyHapException("Get certificate chain error!", e);
        }
        return signerCerts;
    }

    public VerifyResult verifyElfProfile(byte[] profile) {
        return this.parserSigner(ByteBuffer.wrap(profile), false, null);
    }

    public void setIsPrintCert(boolean isPrintCert) {
        this.isPrintCert = isPrintCert;
    }

    private boolean checkCRL(X509CRL crl, List<X509Certificate> certificates) {
        boolean isRet = false;
        for (X509Certificate cert : certificates) {
            if (!crl.getIssuerDN().getName().equals(cert.getIssuerDN().getName())) continue;
            X509CRLEntry entry = crl.getRevokedCertificate(cert);
            if (entry != null) {
                LOGGER.info("cert(subject DN = {}) is revoked by crl (IssuerDN = {})", cert.getSubjectDN().getName(), crl.getIssuerDN().getName());
                isRet = false;
                break;
            }
            isRet = true;
        }
        return isRet;
    }

    private boolean verifyCRL(X509CRL crl, X509Certificate cert, List<X509Certificate> certificates) throws SignatureException {
        try {
            crl.verify(cert.getPublicKey());
            return this.checkCRL(crl, certificates);
        }
        catch (InvalidKeyException | NoSuchAlgorithmException | NoSuchProviderException | SignatureException | CRLException e) {
            throw new SignatureException("crl verify failed.", e);
        }
    }

    private boolean verifyCRL(X509CRL crl, List<X509Certificate> certificates) throws SignatureException {
        boolean isRevoked = true;
        for (X509Certificate cert : certificates) {
            if (!crl.getIssuerDN().getName().equals(cert.getSubjectDN().getName()) || this.verifyCRL(crl, cert, certificates)) continue;
            isRevoked = false;
        }
        return isRevoked;
    }

    private void verifyCRLs(List<X509CRL> crls, List<X509Certificate> certificates) throws VerifyHapException {
        if (crls == null) {
            return;
        }
        boolean isRevoked = true;
        try {
            for (X509CRL crl : crls) {
                if (this.verifyCRL(crl, certificates)) continue;
                isRevoked = false;
            }
        }
        catch (SignatureException e) {
            throw new VerifyHapException("Verify CRL error!", e);
        }
        if (!isRevoked) {
            throw new VerifyHapException("Certificate is revoked!");
        }
    }

    private CMSSignedData verifyCmsSignedData(byte[] signingBlock) throws VerifyHapException {
        try {
            CMSSignedData cmsSignedData = new CMSSignedData(signingBlock);
            boolean isVerifyResult = VerifyUtils.verifyCmsSignedData(cmsSignedData);
            if (!isVerifyResult) {
                throw new VerifyHapException("Verify PKCS7 cms data failed!");
            }
            return cmsSignedData;
        }
        catch (CMSException e) {
            throw new VerifyHapException("Verify PKCS7 cms data error!", e);
        }
    }

    private VerifyResult parserSigner(ByteBuffer signer, List<SigningBlock> optionalBlocks) {
        return this.parserSigner(signer, true, optionalBlocks);
    }

    private VerifyResult parserSigner(ByteBuffer signer, boolean verifyContent, List<SigningBlock> optionalBlocks) {
        byte[] signingBlock = new byte[signer.remaining()];
        signer.get(signingBlock);
        try {
            CMSSignedData cmsSignedData = this.verifyCmsSignedData(signingBlock);
            List<X509Certificate> certificates = this.getCertChain(cmsSignedData);
            List<X509CRL> crlList = this.getCrlList(cmsSignedData);
            this.verifyCRLs(crlList, certificates);
            if (verifyContent) {
                this.checkContentDigest(cmsSignedData, optionalBlocks);
            }
            List<SignerInformation> signerInfos = this.getSignerInformations(cmsSignedData);
            VerifyResult result = new VerifyResult(true, 10000, "Verify success");
            result.setCrls(crlList);
            result.setCertificates(certificates);
            result.setCertificateHolderStore(cmsSignedData.getCertificates());
            result.setSignerInfos(signerInfos);
            result.setOptionalBlocks(optionalBlocks);
            result.setSignatureSchemeBlock(signingBlock);
            return result;
        }
        catch (VerifyHapException e) {
            LOGGER.error("Verify profile error!", e);
            return new VerifyResult(false, 10001, e.getMessage());
        }
    }

    private List<SignerInformation> getSignerInformations(CMSSignedData cmsSignedData) throws VerifyHapException {
        SignerInformationStore signerInfos = cmsSignedData.getSignerInfos();
        int size = signerInfos.size();
        if (size <= 0) {
            throw new VerifyHapException("PKCS7 cms data has no signer info, size: " + size);
        }
        Collection<SignerInformation> signers = signerInfos.getSigners();
        return new ArrayList<SignerInformation>(signers);
    }

    private void checkContentDigest(CMSSignedData cmsSignedData, List<SigningBlock> optionalBlocks) throws VerifyHapException {
        Object content = cmsSignedData.getSignedContent().getContent();
        byte[] contentBytes = null;
        if (!(content instanceof byte[])) {
            throw new VerifyHapException("PKCS cms content is not a byte array!");
        }
        contentBytes = (byte[])content;
        try {
            boolean isCheckResult = this.parserContentinfo(contentBytes, optionalBlocks);
            if (!isCheckResult) {
                throw new VerifyHapException("Hap content digest check failed.");
            }
        }
        catch (IOException | DigestException | SignatureException e) {
            throw new VerifyHapException("Check Hap content digest error!", e);
        }
    }

    private List<X509Certificate> getCertChain(CMSSignedData cmsSignedData) throws VerifyHapException {
        Store<X509CertificateHolder> certificates = cmsSignedData.getCertificates();
        try {
            List<X509Certificate> certificateList = this.certStoreToCertList(certificates);
            if (certificateList.isEmpty()) {
                throw new VerifyHapException("Certificate chain is empty!");
            }
            if (this.isPrintCert) {
                for (int i = 0; i < certificateList.size(); ++i) {
                    LOGGER.info("+++++++++++++++++++++++++++certificate #{} +++++++++++++++++++++++++++++++", i);
                    this.printCert(certificateList.get(i));
                }
            }
            return certificateList;
        }
        catch (CertificateException e) {
            throw new VerifyHapException("Get certificate chain error!", e);
        }
    }

    private List<X509CRL> getCrlList(CMSSignedData cmsSignedData) throws VerifyHapException {
        Store<X509CRLHolder> crLs = cmsSignedData.getCRLs();
        if (crLs == null) {
            return Collections.emptyList();
        }
        Collection<X509CRLHolder> matches = crLs.getMatches(null);
        if (matches == null || !matches.iterator().hasNext()) {
            return Collections.emptyList();
        }
        Iterator<X509CRLHolder> iterator = matches.iterator();
        ArrayList<X509CRL> crlList = new ArrayList<X509CRL>();
        try {
            JcaX509CRLConverter crlConverter = new JcaX509CRLConverter();
            while (iterator.hasNext()) {
                X509CRLHolder crlHolder = iterator.next();
                crlList.add(crlConverter.getCRL(crlHolder));
            }
        }
        catch (CRLException e) {
            throw new VerifyHapException("Get CRL error!", e);
        }
        return crlList;
    }

    private List<X509Certificate> certStoreToCertList(Store<X509CertificateHolder> certificates) throws CertificateException {
        if (certificates == null) {
            return Collections.emptyList();
        }
        Collection<X509CertificateHolder> matches = certificates.getMatches(null);
        if (matches == null || !matches.iterator().hasNext()) {
            return Collections.emptyList();
        }
        ArrayList<X509Certificate> certificateList = new ArrayList<X509Certificate>();
        Iterator<X509CertificateHolder> iterator = matches.iterator();
        JcaX509CertificateConverter certificateConverter = new JcaX509CertificateConverter();
        while (iterator.hasNext()) {
            X509CertificateHolder next = iterator.next();
            certificateList.add(certificateConverter.getCertificate(next));
        }
        return certificateList;
    }

    private boolean parserContentinfo(byte[] data, List<SigningBlock> blocks) throws DigestException, SignatureException, IOException {
        ByteBuffer digestDatas = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
        HashMap<ContentDigestAlgorithm, byte[]> digestMap = new HashMap<ContentDigestAlgorithm, byte[]>();
        while (digestDatas.remaining() > 4) {
            int signBlockVersion = digestDatas.getInt();
            int signBlockCount = digestDatas.getInt();
            LOGGER.info("version is: {}, number of block is: {}", signBlockVersion, signBlockCount);
            int digestBlockLen = digestDatas.getInt();
            int signatureAlgId = digestDatas.getInt();
            int digestDataLen = digestDatas.getInt();
            if (digestBlockLen != digestDataLen + 8) {
                throw new SignatureException("digestBlockLen: " + digestBlockLen + ", digestDataLen: " + digestDataLen);
            }
            ByteBuffer digestBuffer = HapUtils.sliceBuffer(digestDatas, digestDataLen);
            byte[] digestData = new byte[digestBuffer.remaining()];
            digestBuffer.get(digestData);
            SignatureAlgorithm signatureAlgorithm = SignatureAlgorithm.findById(signatureAlgId);
            if (signatureAlgorithm == null) {
                throw new SignatureException("Unsupported SignatureAlgorithm ID : " + signatureAlgId);
            }
            digestMap.put(signatureAlgorithm.getContentDigestAlgorithm(), digestData);
        }
        Set<ContentDigestAlgorithm> keySet = digestMap.keySet();
        Map<ContentDigestAlgorithm, byte[]> actualDigestMap = HapUtils.computeDigests(keySet, new ZipDataInput[]{this.beforeApkSigningBlock, this.centralDirectoryBlock, this.eocd}, blocks);
        boolean isResult = true;
        for (Map.Entry entry : digestMap.entrySet()) {
            ContentDigestAlgorithm digestAlg = (ContentDigestAlgorithm)((Object)entry.getKey());
            byte[] exceptDigest = (byte[])entry.getValue();
            byte[] actualDigest = actualDigestMap.get((Object)digestAlg);
            if (!Arrays.equals(actualDigest, exceptDigest)) {
                isResult = false;
                LOGGER.error("digest data do not match! DigestAlgorithm: {}, actualDigest: <{}> VS exceptDigest : <{}>", digestAlg.getDigestAlgorithm(), HapUtils.toHex(actualDigest, ""), HapUtils.toHex(exceptDigest, ""));
            }
            LOGGER.info("Digest verify result: {}, DigestAlgorithm: {}", isResult, digestAlg.getDigestAlgorithm());
        }
        return isResult;
    }

    private void printCert(X509Certificate cert) throws CertificateEncodingException {
        byte[] encodedCert = cert.getEncoded();
        LOGGER.info("Subject: {}", cert.getSubjectX500Principal());
        LOGGER.info("Issuer: {}", cert.getIssuerX500Principal());
        LOGGER.info("SerialNumber: {}", cert.getSerialNumber().toString(16));
        LOGGER.info("Validity: {} ~ {}", this.formatDateTime(cert.getNotBefore()), this.formatDateTime(cert.getNotAfter()));
        LOGGER.info("SHA256: {}", HapUtils.toHex(DigestUtils.sha256Digest(encodedCert), ":"));
        LOGGER.info("Signature Algorithm: {}", cert.getSigAlgName());
        PublicKey publicKey = cert.getPublicKey();
        LOGGER.info("Key: {}, key length: {} bits", publicKey.getAlgorithm(), this.getKeySize(publicKey));
        LOGGER.info("Cert Version: V{}", cert.getVersion());
    }

    private int getKeySize(PublicKey publicKey) {
        DSAParams dsaParams;
        int result = -1;
        if (publicKey instanceof RSAKey) {
            result = ((RSAKey)((Object)publicKey)).getModulus().bitLength();
        }
        if (publicKey instanceof ECKey) {
            result = ((ECKey)((Object)publicKey)).getParams().getOrder().bitLength();
        }
        if (publicKey instanceof DSAKey && (dsaParams = ((DSAKey)((Object)publicKey)).getParams()) != null) {
            result = dsaParams.getP().bitLength();
        }
        return result;
    }

    private String formatDateTime(Date date) {
        if (date != null) {
            return FORMAT.format(date);
        }
        return "";
    }

    private static class VerifyHapException
    extends Exception {
        VerifyHapException(String message) {
            super(message);
        }

        VerifyHapException(String message, Throwable cause) {
            super(message, cause);
        }
    }
}

