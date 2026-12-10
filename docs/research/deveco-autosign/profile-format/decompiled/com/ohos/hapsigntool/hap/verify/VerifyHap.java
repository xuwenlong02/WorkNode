/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.verify;

import com.ohos.hapsigntool.codesigning.exception.FsVerityDigestException;
import com.ohos.hapsigntool.codesigning.exception.VerifyCodeSignException;
import com.ohos.hapsigntool.codesigning.sign.VerifyCodeSignature;
import com.ohos.hapsigntool.entity.ContentDigestAlgorithm;
import com.ohos.hapsigntool.entity.Options;
import com.ohos.hapsigntool.entity.Pair;
import com.ohos.hapsigntool.entity.SignatureAlgorithm;
import com.ohos.hapsigntool.error.HapFormatException;
import com.ohos.hapsigntool.error.ProfileException;
import com.ohos.hapsigntool.error.SignToolErrMsg;
import com.ohos.hapsigntool.error.SignatureNotFoundException;
import com.ohos.hapsigntool.hap.entity.PermissionDigestItem;
import com.ohos.hapsigntool.hap.entity.SigningBlock;
import com.ohos.hapsigntool.hap.sign.SignHap;
import com.ohos.hapsigntool.hap.utils.HapUtils;
import com.ohos.hapsigntool.hap.verify.HapVerify;
import com.ohos.hapsigntool.hap.verify.VerifyResult;
import com.ohos.hapsigntool.hap.verify.VerifyUtils;
import com.ohos.hapsigntool.hap.verify.X509CertificateSelector;
import com.ohos.hapsigntool.utils.FileUtils;
import com.ohos.hapsigntool.utils.LogUtils;
import com.ohos.hapsigntool.utils.StringUtils;
import com.ohos.hapsigntool.zip.ByteBufferZipDataInput;
import com.ohos.hapsigntool.zip.RandomAccessFileZipDataInput;
import com.ohos.hapsigntool.zip.UnsignedDecimalUtil;
import com.ohos.hapsigntool.zip.Zip;
import com.ohos.hapsigntool.zip.ZipDataInput;
import com.ohos.hapsigntool.zip.ZipFileInfo;
import com.ohos.hapsigntool.zip.ZipUtils;
import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.OpenOption;
import java.nio.file.Paths;
import java.security.DigestException;
import java.security.InvalidAlgorithmParameterException;
import java.security.InvalidKeyException;
import java.security.NoSuchAlgorithmException;
import java.security.Security;
import java.security.Signature;
import java.security.SignatureException;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.security.spec.AlgorithmParameterSpec;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.StringJoiner;
import java.util.stream.Collectors;
import org.bouncycastle.cert.X509CertificateHolder;
import org.bouncycastle.cert.jcajce.JcaX509CertificateConverter;
import org.bouncycastle.cms.CMSException;
import org.bouncycastle.cms.CMSSignedData;
import org.bouncycastle.cms.SignerId;
import org.bouncycastle.cms.SignerInformation;
import org.bouncycastle.jce.provider.BouncyCastleProvider;
import org.bouncycastle.openssl.jcajce.JcaPEMWriter;
import org.bouncycastle.util.Arrays;
import org.bouncycastle.util.Store;
import org.bouncycastle.util.encoders.Hex;

public class VerifyHap {
    private static final LogUtils LOGGER = new LogUtils(VerifyHap.class);
    private static final int ZIP_HEAD_OF_SIGNING_BLOCK_LENGTH = 32;
    private static final int ZIP_HEAD_OF_SIGNING_BLOCK_COUNT_OFFSET_REVERSE = 28;
    private static final int ZIP_HEAD_OF_SUBSIGNING_BLOCK_LENGTH = 12;
    private static final int PERMISSION_SIGN_BLOCK_MIN_SIZE = 20;
    private final boolean isPrintCert;

    public VerifyHap() {
        this(true);
    }

    public VerifyHap(boolean isPrintCert) {
        this.isPrintCert = isPrintCert;
    }

    private static String getProfileContent(byte[] profile) throws ProfileException {
        byte[] profileContentBytes = VerifyHap.getProfileContentBytes(profile);
        return new String(profileContentBytes, StandardCharsets.UTF_8);
    }

    private static byte[] getProfileContentBytes(byte[] profile) throws ProfileException {
        try {
            CMSSignedData cmsSignedData = new CMSSignedData(profile);
            if (!VerifyUtils.verifyCmsSignedData(cmsSignedData)) {
                throw new ProfileException(SignToolErrMsg.VERIFY_PROFILE_INVALID.toString());
            }
            Object contentObj = cmsSignedData.getSignedContent().getContent();
            if (!(contentObj instanceof byte[])) {
                throw new ProfileException(SignToolErrMsg.VERIFY_PROFILE_FAILED.toString("Check profile failed, signed profile content is not byte array!"));
            }
            return (byte[])contentObj;
        }
        catch (CMSException e) {
            return profile;
        }
    }

    public boolean checkParams(Options options) {
        if (!options.containsKey("outCertChain")) {
            LOGGER.error("Missing parameter: {}", "outCertChain");
            return false;
        }
        if (!options.containsKey("outProfile")) {
            LOGGER.error("Missing parameter: {}", "outProfile");
            return false;
        }
        if (!options.containsKey("outproof")) {
            LOGGER.warn("Missing parameter: {}", "outproof");
        }
        return true;
    }

    public boolean verify(Options options) {
        VerifyResult verifyResult;
        try {
            if (!this.checkParams(options)) {
                LOGGER.error("Check params failed!");
                throw new IOException();
            }
            String filePath = options.getString("inFile");
            if (StringUtils.isEmpty(filePath)) {
                LOGGER.error("Not found verify file path!");
                throw new IOException();
            }
            File signedFile = new File(filePath);
            if (!this.checkSignFile(signedFile)) {
                LOGGER.error("Check input signature hap false!");
                throw new IOException();
            }
            verifyResult = this.verifyHap(filePath);
            if (!verifyResult.isVerified()) {
                LOGGER.error("verify: {}", verifyResult.getMessage());
                throw new IOException();
            }
            String outputCertPath = options.getString("outCertChain");
            if (verifyResult.getCertificates() != null) {
                this.writeCertificate(outputCertPath, verifyResult.getCertificates());
            }
        }
        catch (IOException e) {
            LOGGER.error("Write certificate chain error", e);
            return false;
        }
        String outputProfileFile = options.getString("outProfile");
        String outputProofFile = options.getString("outproof");
        String outputPropertyFile = options.getString("outproperty");
        try {
            this.outputOptionalBlocks(outputProfileFile, outputProofFile, outputPropertyFile, verifyResult);
        }
        catch (IOException e) {
            LOGGER.error("Output optional blocks error", e);
            return false;
        }
        LOGGER.info("verify: {}", verifyResult.getMessage());
        return true;
    }

    private void writeCertificate(String destFile, List<X509Certificate> certificates) throws IOException {
        try (JcaPEMWriter writer = new JcaPEMWriter(new FileWriter(destFile));){
            for (X509Certificate cert : certificates) {
                writer.write(cert.getSubjectDN().toString() + System.lineSeparator());
                writer.writeObject(cert);
            }
            LOGGER.info("Write certificate chain success!");
        }
    }

    private void outputOptionalBlocks(String outputProfileFile, String outputProofFile, String outputPropertyFile, VerifyResult verifyResult) throws IOException {
        byte[] profile;
        List<SigningBlock> optionalBlocks = verifyResult.getOptionalBlocks();
        if (optionalBlocks != null && optionalBlocks.size() > 0) {
            block6: for (SigningBlock optionalBlock : optionalBlocks) {
                int type = optionalBlock.getType();
                switch (type) {
                    case 0x20000002: {
                        this.writeOptionalBytesToFile(optionalBlock.getValue(), outputProfileFile);
                        continue block6;
                    }
                    case 0x20000001: {
                        this.writeOptionalBytesToFile(optionalBlock.getValue(), outputProofFile);
                        continue block6;
                    }
                    case 0x20000003: {
                        this.writeOptionalBytesToFile(optionalBlock.getValue(), outputPropertyFile);
                        continue block6;
                    }
                    case 0x20000000: 
                    case 0x20000004: 
                    case 0x20000005: {
                        continue block6;
                    }
                }
                throw new IOException("Unsupported Block Id: 0x" + Long.toHexString(type));
            }
        }
        if ((profile = verifyResult.getProfile()) != null) {
            this.writeOptionalBytesToFile(profile, outputProfileFile);
        }
    }

    private void writeOptionalBytesToFile(byte[] data, String outputFile) throws IOException {
        if (outputFile == null || outputFile.isEmpty()) {
            return;
        }
        try (OutputStream out = Files.newOutputStream(Paths.get(outputFile, new String[0]), new OpenOption[0]);){
            out.write(data);
            out.flush();
        }
    }

    private boolean checkSignFile(File signedFile) {
        try {
            FileUtils.isValidFile(signedFile);
        }
        catch (IOException e) {
            LOGGER.error("signedFile is invalid.", e);
            return false;
        }
        return true;
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    public VerifyResult verifyHap(String hapFilePath) {
        try (RandomAccessFile fle = new RandomAccessFile(hapFilePath, "r");){
            RandomAccessFileZipDataInput hapFile = new RandomAccessFileZipDataInput(fle);
            ZipFileInfo zipInfo = ZipUtils.findZipInfo(hapFile);
            long eocdOffset = zipInfo.getEocdOffset();
            if (ZipUtils.checkZip64EoCDLocatorIsPresent(hapFile, eocdOffset)) {
                String errorMsg = "ZIP64 format not supported!";
                LOGGER.error(errorMsg);
                VerifyResult verifyResult = new VerifyResult(false, 10003, errorMsg);
                return verifyResult;
            }
            HapUtils.HapSignBlockInfo hapSigningBlockAndOffsetInFile = HapUtils.findHapSigningBlock(hapFile, zipInfo);
            ByteBuffer signingBlock = hapSigningBlockAndOffsetInFile.getContent();
            signingBlock.order(ByteOrder.LITTLE_ENDIAN);
            Pair<ByteBuffer, List<SigningBlock>> blockPair = this.getHapSignatureSchemeBlockAndOptionalBlocks(signingBlock);
            ByteBuffer signatureSchemeBlock = blockPair.getFirst();
            List<SigningBlock> optionalBlocks = blockPair.getSecond();
            Collections.reverse(optionalBlocks);
            if (!this.checkCodeSign(hapFilePath, optionalBlocks)) {
                VerifyResult verifyResult = new VerifyResult(false, 10012, "code sign verify failed");
                return verifyResult;
            }
            HapVerify verifyEngine = this.getHapVerify(hapFile, zipInfo, hapSigningBlockAndOffsetInFile, signatureSchemeBlock, optionalBlocks);
            VerifyResult result = verifyEngine.verify();
            if (result.isVerified() && !this.verifyPermissionSign(hapFilePath, optionalBlocks, result)) {
                VerifyResult verifyResult = new VerifyResult(false, 10015, "permission sign verify failed");
                return verifyResult;
            }
            result.setZipInfo(zipInfo);
            result.setHapSignBlockInfo(hapSigningBlockAndOffsetInFile);
            result.setSignBlockVersion(hapSigningBlockAndOffsetInFile.getVersion());
            return result;
        }
        catch (IOException e) {
            LOGGER.error("Verify Hap has IO error!", e);
            return new VerifyResult(false, 10002, e.getMessage());
        }
        catch (SignatureNotFoundException e) {
            LOGGER.error("Verify Hap failed, signature not found.", e);
            return new VerifyResult(false, 10008, e.getMessage());
        }
        catch (HapFormatException e) {
            LOGGER.error("Verify Hap failed, unsupported format hap.", e);
            return new VerifyResult(false, 10003, e.getMessage());
        }
        catch (FsVerityDigestException e) {
            LOGGER.error("Verify Hap failed, fs-verity digest generate failed.", e);
            return new VerifyResult(false, 10007, e.getMessage());
        }
        catch (VerifyCodeSignException e) {
            LOGGER.error("Verify Hap failed, code sign block verify failed.", e);
            return new VerifyResult(false, 10013, e.getMessage());
        }
        catch (CMSException e) {
            LOGGER.error("Verify Hap failed, code signature verify failed.", e);
            return new VerifyResult(false, 10009, e.getMessage());
        }
        catch (ProfileException e) {
            LOGGER.error("Verify Hap failed, parse app-identifier from profile failed, profile is invalid", e);
            return new VerifyResult(false, 10013, e.getMessage());
        }
    }

    private HapVerify getHapVerify(ZipDataInput hapFile, ZipFileInfo zipInfo, HapUtils.HapSignBlockInfo hapSigningBlockAndOffsetInFile, ByteBuffer signatureSchemeBlock, List<SigningBlock> optionalBlocks) {
        long signingBlockOffset = hapSigningBlockAndOffsetInFile.getOffset();
        ZipDataInput beforeHapSigningBlock = hapFile.slice(0L, signingBlockOffset);
        ZipDataInput centralDirectoryBlock = hapFile.slice(zipInfo.getCentralDirectoryOffset(), zipInfo.getCentralDirectorySize());
        ByteBuffer eocdBbyteBuffer = zipInfo.getEocd();
        ZipUtils.setCentralDirectoryOffset(eocdBbyteBuffer, signingBlockOffset);
        ByteBufferZipDataInput eocdBlock = new ByteBufferZipDataInput(eocdBbyteBuffer);
        HapVerify verifyEngine = new HapVerify(beforeHapSigningBlock, signatureSchemeBlock, centralDirectoryBlock, eocdBlock, optionalBlocks);
        verifyEngine.setIsPrintCert(this.isPrintCert);
        return verifyEngine;
    }

    private boolean verifyPermissionSign(String hapFilePath, List<SigningBlock> optionalBlocks, VerifyResult verifyResult) throws IOException, ProfileException, HapFormatException {
        SigningBlock propertyBlock = this.findPropertyBlock(optionalBlocks);
        if (propertyBlock == null) {
            return true;
        }
        byte[] permissionSignBytes = this.findPermissionSignBytes(propertyBlock);
        if (permissionSignBytes == null) {
            return true;
        }
        ByteBuffer buffer = ByteBuffer.wrap(permissionSignBytes).order(ByteOrder.LITTLE_ENDIAN);
        PermissionVerifyInfo permissionVerifyInfo = this.parsePermissionSignBlock(buffer);
        if (permissionVerifyInfo.getMagic() != HapUtils.getHapPermissionSigningBlockMagic()) {
            LOGGER.error("verify permission sign failed, invalid magic number: {}", Long.toString(permissionVerifyInfo.getMagic(), 16));
            return false;
        }
        SignatureAlgorithm signatureAlgorithm = SignatureAlgorithm.findById(permissionVerifyInfo.getSignAlgId());
        if (signatureAlgorithm == null) {
            LOGGER.error("verify permission sign failed, unsupported sign alg id: {}", permissionVerifyInfo.getSignAlgId());
            return false;
        }
        if (!this.verifyPermissionSignature(permissionVerifyInfo.getUnsignedContent(), permissionVerifyInfo.getSignature(), signatureAlgorithm, verifyResult)) {
            LOGGER.error("verify permission sign failed.");
            return false;
        }
        File inputHap = new File(hapFilePath);
        Pair<byte[], byte[]> moduleAndShareFileFromHap = HapUtils.findModuleAndShareFileFromHap(inputHap, new Zip(inputHap));
        byte[] modelContent = moduleAndShareFileFromHap.getFirst();
        if (modelContent == null) {
            LOGGER.error("verify permission sign failed, input file is not a stage hap.");
            return false;
        }
        if (modelContent.length == 0) {
            LOGGER.info("verify permission sign failed, empty module.json");
            return false;
        }
        SignHap.PermissionSignContent permissionSignContent = this.generatePermissionContent(moduleAndShareFileFromHap, optionalBlocks, propertyBlock);
        if (!this.verifyDigestContents(permissionSignContent, permissionVerifyInfo.getDigestContent(), permissionVerifyInfo.getDigestCount(), signatureAlgorithm)) {
            LOGGER.error("verify permission sign failed, verify digest items failed.");
            return false;
        }
        LOGGER.info("verify permission sign success.");
        return true;
    }

    private PermissionVerifyInfo parsePermissionSignBlock(ByteBuffer buffer) throws HapFormatException {
        ByteBuffer bufferCopy = buffer.slice();
        if (buffer.remaining() < 20) {
            throw new HapFormatException("parse permission failed, invalid permission signing block length: " + buffer.remaining());
        }
        PermissionVerifyInfo permissionVerifyInfo = new PermissionVerifyInfo();
        long magic = buffer.getLong();
        permissionVerifyInfo.setMagic(magic);
        int signAlgId = buffer.getInt();
        permissionVerifyInfo.setSignAlgId(signAlgId);
        int digestLength = buffer.getInt();
        short digestCount = buffer.getShort();
        if (digestCount < 0) {
            throw new HapFormatException("parse permission sign block failed, invalid digest count: " + digestCount);
        }
        permissionVerifyInfo.setDigestCount(digestCount);
        if (digestLength < 0 || digestLength > buffer.remaining()) {
            throw new HapFormatException("parse permission sign block failed, invalid digest length: " + digestLength);
        }
        byte[] digests = new byte[digestLength];
        buffer.get(digests);
        permissionVerifyInfo.setDigestContent(digests);
        int position = buffer.position();
        byte[] signature = VerifyHap.getPermissionSignature(buffer);
        permissionVerifyInfo.setSignature(signature);
        byte[] unsignData = new byte[position];
        bufferCopy.get(unsignData);
        permissionVerifyInfo.setUnsignedContent(unsignData);
        return permissionVerifyInfo;
    }

    private static byte[] getPermissionSignature(ByteBuffer buffer) throws HapFormatException {
        if (buffer.remaining() < 4) {
            throw new HapFormatException("parse permission signature failed, buffer remaining: " + buffer.remaining() + " is too less");
        }
        int signatureLength = buffer.getInt();
        if (signatureLength < 0 || signatureLength > buffer.remaining()) {
            throw new HapFormatException("parse permission signature failed, buffer remaining: " + buffer.remaining() + " less than signature length: " + signatureLength);
        }
        byte[] signature = new byte[signatureLength];
        buffer.get(signature);
        return signature;
    }

    private SigningBlock findPropertyBlock(List<SigningBlock> optionalBlocks) {
        SigningBlock propertyBlock = this.findBlockByType(optionalBlocks, 0x20000005);
        if (propertyBlock == null) {
            propertyBlock = this.findBlockByType(optionalBlocks, 0x20000003);
        }
        return propertyBlock;
    }

    private SignHap.PermissionSignContent generatePermissionContent(Pair<byte[], byte[]> moduleAndShareFileFromHap, List<SigningBlock> optionalBlocks, SigningBlock propertyBlock) throws IOException, ProfileException {
        SigningBlock profileBlock = this.findBlockByType(optionalBlocks, 0x20000002);
        byte[] profileBytes = Optional.ofNullable(profileBlock).map(SigningBlock::getValue).orElse(new byte[0]);
        profileBytes = VerifyHap.getProfileContentBytes(profileBytes);
        byte[] codeSignBytes = this.findCodeSignBytes(propertyBlock);
        byte[] moduleContent = moduleAndShareFileFromHap.getFirst();
        byte[] shareFilesContent = moduleAndShareFileFromHap.getSecond();
        return new SignHap.PermissionSignContent(profileBytes, codeSignBytes, moduleContent, shareFilesContent);
    }

    private boolean verifyPermissionSignature(byte[] unsignData, byte[] signData, SignatureAlgorithm signatureAlgorithm, VerifyResult verifyResult) {
        List<SignerInformation> signerInfos = verifyResult.getSignerInfos();
        Store<X509CertificateHolder> certificateHolderStore = verifyResult.getCertificateHolderStore();
        for (SignerInformation signerInfo : signerInfos) {
            SignerId sid = signerInfo.getSID();
            X509CertificateSelector selector = new X509CertificateSelector(sid);
            Collection<X509CertificateHolder> matches = certificateHolderStore.getMatches(selector);
            if (matches.isEmpty()) continue;
            try {
                X509CertificateHolder next = matches.iterator().next();
                X509Certificate certificate = new JcaX509CertificateConverter().getCertificate(next);
                Pair<String, ? extends AlgorithmParameterSpec> signatureAlgAndParams = signatureAlgorithm.getSignatureAlgAndParams();
                Signature signature = Signature.getInstance(signatureAlgAndParams.getFirst());
                AlgorithmParameterSpec second = signatureAlgAndParams.getSecond();
                if (second != null) {
                    signature.setParameter(second);
                }
                signature.initVerify(certificate);
                signature.update(unsignData);
                boolean verify = signature.verify(signData);
                if (!verify) continue;
                return true;
            }
            catch (InvalidAlgorithmParameterException | InvalidKeyException | NoSuchAlgorithmException | SignatureException | CertificateException e) {
                LOGGER.error("verify permission signature failed, msg: {}", e.getMessage());
            }
        }
        return false;
    }

    private byte[] findCodeSignBytes(SigningBlock propertyBlock) throws IOException {
        byte[] value = propertyBlock.getValue();
        ByteBuffer buffer = ByteBuffer.wrap(value).order(ByteOrder.LITTLE_ENDIAN);
        byte[] codeSignBytes = null;
        while (buffer.remaining() >= 12) {
            int subBlockId = buffer.getInt();
            int length = buffer.getInt();
            buffer.getInt();
            if (buffer.remaining() < length) {
                throw new IOException("find permission sign block failed, block length " + length + ", out of buffer remaining bytes " + buffer.remaining());
            }
            if (subBlockId == 0x30000001) {
                codeSignBytes = new byte[length];
                buffer.get(codeSignBytes);
                break;
            }
            buffer.position(buffer.position() + length);
        }
        return codeSignBytes;
    }

    private boolean verifyDigestContents(SignHap.PermissionSignContent permissionSignContent, byte[] digestContents, int digestCount, SignatureAlgorithm signatureAlgorithm) {
        Object digestBytes;
        ContentDigestAlgorithm digestAlgorithm = signatureAlgorithm.getContentDigestAlgorithm();
        int digestOutputByteSize = digestAlgorithm.getDigestOutputByteSize();
        ByteBuffer byteBuffer = ByteBuffer.wrap(digestContents).order(ByteOrder.LITTLE_ENDIAN);
        HashMap<Integer, byte[]> exceptDigestMap = new HashMap<Integer, byte[]>();
        for (int i = 0; i < digestCount; ++i) {
            int digestType = byteBuffer.getInt();
            digestBytes = new byte[digestOutputByteSize];
            byteBuffer.get((byte[])digestBytes);
            exceptDigestMap.put(digestType, (byte[])digestBytes);
        }
        try {
            List<PermissionDigestItem> permissionDigestItems = HapUtils.calculatePermissionDigest(digestAlgorithm, permissionSignContent);
            Map<Integer, byte[]> actualDigestMap = permissionDigestItems.stream().collect(Collectors.toMap(PermissionDigestItem::getType, PermissionDigestItem::getDigest));
            digestBytes = actualDigestMap.entrySet().iterator();
            while (digestBytes.hasNext()) {
                Map.Entry entry = (Map.Entry)digestBytes.next();
                Integer realType = (Integer)entry.getKey();
                byte[] actualDigest = (byte[])entry.getValue();
                if (!exceptDigestMap.containsKey(realType)) {
                    LOGGER.error("verify permission digest failed, lost digest type: {}", Integer.toString(realType, 16));
                    return false;
                }
                byte[] exceptDigest = (byte[])exceptDigestMap.remove(realType);
                if (Arrays.areEqual(actualDigest, exceptDigest)) continue;
                LOGGER.error("verify permission digest failed, type: " + Integer.toString(realType, 16) + ", excepted digest: {}, actual digest: {}", (Object)Hex.toHexString(exceptDigest), Hex.toHexString(actualDigest));
                return false;
            }
            if (!exceptDigestMap.isEmpty()) {
                StringJoiner joiner = new StringJoiner(",");
                exceptDigestMap.keySet().forEach(type -> joiner.add(Integer.toString(type, 16)));
                LOGGER.error("verify permission digest failed, lost actual digest types: {}", joiner.toString());
                return false;
            }
        }
        catch (DigestException e) {
            LOGGER.error("calculate permission digest error, msg: {}", e.getMessage());
            return false;
        }
        return true;
    }

    private byte[] findPermissionSignBytes(SigningBlock propertyBlock) throws IOException {
        byte[] value = propertyBlock.getValue();
        ByteBuffer buffer = ByteBuffer.wrap(value).order(ByteOrder.LITTLE_ENDIAN);
        byte[] permissionSignBytes = null;
        while (buffer.remaining() >= 12) {
            int subBlockId = buffer.getInt();
            int length = buffer.getInt();
            buffer.getInt();
            if (buffer.remaining() < length) {
                throw new IOException("find permission sign block failed, block length " + length + ", out of buffer remaining bytes " + buffer.remaining());
            }
            if (subBlockId == 0x30000002) {
                permissionSignBytes = new byte[length];
                buffer.get(permissionSignBytes);
                break;
            }
            buffer.position(buffer.position() + length);
        }
        return permissionSignBytes;
    }

    private SigningBlock findBlockByType(List<SigningBlock> optionalBlocks, int type) {
        for (SigningBlock signingBlock : optionalBlocks) {
            if (signingBlock == null || signingBlock.getType() != type) continue;
            return signingBlock;
        }
        return null;
    }

    private boolean checkCodeSign(String hapFilePath, List<SigningBlock> optionalBlocks) throws FsVerityDigestException, IOException, VerifyCodeSignException, CMSException, ProfileException {
        Map<Integer, byte[]> map = optionalBlocks.stream().collect(Collectors.toMap(SigningBlock::getType, SigningBlock::getValue));
        byte[] propertyBlockArray = map.get(0x20000005);
        if (propertyBlockArray != null && propertyBlockArray.length > 0) {
            LOGGER.info("Locate enterprise code re-sign data success.");
        } else {
            propertyBlockArray = map.get(0x20000003);
        }
        if (propertyBlockArray != null && propertyBlockArray.length > 0) {
            LOGGER.info("trying verify codesign block");
            String[] fileNameArray = hapFilePath.split("\\.");
            if (fileNameArray.length < 2) {
                LOGGER.error("ZIP64 format not supported");
                return false;
            }
            ByteBuffer byteBuffer = ByteBuffer.wrap(propertyBlockArray);
            ByteBuffer header = HapUtils.reverseSliceBuffer(byteBuffer, 0, 12);
            long blockOffset = UnsignedDecimalUtil.getUnsignedInt(header);
            int blockLength = header.getInt();
            int blockType = header.getInt();
            if (blockType != 0x30000001) {
                LOGGER.error("Verify Hap has no code sign data error!");
                return false;
            }
            File outputFile = new File(hapFilePath);
            String suffix = fileNameArray[fileNameArray.length - 1];
            byte[] profileArray = map.get(0x20000002);
            String profileContent = VerifyHap.getProfileContent(profileArray);
            boolean isCodeSign = VerifyCodeSignature.verifyHap(outputFile, blockOffset, blockLength, suffix, profileContent);
            if (!isCodeSign) {
                LOGGER.error("Verify Hap has no code sign data error!");
                return false;
            }
            LOGGER.info("verify codesign success");
            return true;
        }
        LOGGER.info("can not find codesign block");
        return true;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private Pair<ByteBuffer, List<SigningBlock>> getHapSignatureSchemeBlockAndOptionalBlocks(ByteBuffer hapSigningBlock) throws SignatureNotFoundException {
        try {
            ByteBuffer header = HapUtils.reverseSliceBuffer(hapSigningBlock, hapSigningBlock.capacity() - 32, hapSigningBlock.capacity());
            ByteBuffer value = HapUtils.reverseSliceBuffer(hapSigningBlock, 0, hapSigningBlock.capacity() - 32);
            byte[] signatureValueBytes = new byte[value.capacity()];
            value.get(signatureValueBytes, 0, signatureValueBytes.length);
            signatureValueBytes = Arrays.reverse(signatureValueBytes);
            header.position(28);
            int blockCount = header.getInt();
            int current = value.capacity() - 12 * blockCount;
            value.position(current);
            int blockType = -1;
            int blockLength = -1;
            int blockOffset = -1;
            ByteBuffer hapSigningPkcs7Block = null;
            ArrayList<SigningBlock> optionalBlocks = new ArrayList<SigningBlock>();
            for (int i = 0; i < blockCount; ++i) {
                blockOffset = value.getInt();
                blockLength = value.getInt();
                blockType = value.getInt();
                if (blockOffset + blockLength > signatureValueBytes.length) {
                    throw new SignatureNotFoundException("block end pos: " + (blockOffset + blockLength) + " is larger than block len: " + signatureValueBytes.length);
                }
                if (HapUtils.getHapSignatureOptionalBlockIds().contains(blockType)) {
                    byte[] blockValue = Arrays.copyOfRange(signatureValueBytes, blockOffset, blockOffset + blockLength);
                    optionalBlocks.add(new SigningBlock(blockType, blockValue));
                }
                if (blockType != 0x20000000) continue;
                byte[] result = Arrays.copyOfRange(signatureValueBytes, blockOffset, blockOffset + blockLength);
                hapSigningPkcs7Block = ByteBuffer.wrap(result);
            }
            Pair pair = Pair.create(hapSigningPkcs7Block, optionalBlocks);
            return pair;
        }
        finally {
            hapSigningBlock.clear();
        }
    }

    static {
        Security.addProvider(new BouncyCastleProvider());
    }

    private static class PermissionVerifyInfo {
        private long magic;
        private int signAlgId;
        private short digestCount;
        private byte[] digestContent;
        private byte[] unsignedContent;
        private byte[] signature;

        private PermissionVerifyInfo() {
        }

        public long getMagic() {
            return this.magic;
        }

        public void setMagic(long magic) {
            this.magic = magic;
        }

        public int getSignAlgId() {
            return this.signAlgId;
        }

        public void setSignAlgId(int signAlgId) {
            this.signAlgId = signAlgId;
        }

        public byte[] getDigestContent() {
            return this.digestContent;
        }

        public void setDigestContent(byte[] digestContent) {
            this.digestContent = digestContent;
        }

        public byte[] getUnsignedContent() {
            return this.unsignedContent;
        }

        public void setUnsignedContent(byte[] unsignedContent) {
            this.unsignedContent = unsignedContent;
        }

        public byte[] getSignature() {
            return this.signature;
        }

        public void setSignature(byte[] signature) {
            this.signature = signature;
        }

        public short getDigestCount() {
            return this.digestCount;
        }

        public void setDigestCount(short digestCount) {
            this.digestCount = digestCount;
        }
    }
}

