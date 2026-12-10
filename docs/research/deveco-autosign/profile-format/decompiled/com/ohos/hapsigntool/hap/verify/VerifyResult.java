/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.verify;

import com.ohos.hapsigntool.hap.entity.SigningBlock;
import com.ohos.hapsigntool.hap.utils.HapUtils;
import com.ohos.hapsigntool.zip.ZipFileInfo;
import java.security.cert.X509CRL;
import java.security.cert.X509Certificate;
import java.util.List;
import org.bouncycastle.cert.X509CertificateHolder;
import org.bouncycastle.cms.SignerInformation;
import org.bouncycastle.util.Store;

public class VerifyResult {
    public static final int RET_SUCCESS = 10000;
    public static final int RET_UNKNOWN_ERROR = 10001;
    public static final int RET_IO_ERROR = 10002;
    public static final int RET_UNSUPPORTED_FORMAT_ERROR = 10003;
    public static final int RET_FILE_NOT_FOUND_ERROR = 10004;
    public static final int RET_CERTIFICATE_ENCODING_ERROR = 10005;
    public static final int RET_UNSUPPORTED_ALGORITHM_ERROR = 10006;
    public static final int RET_DIGEST_ERROR = 10007;
    public static final int RET_SIGNATURE_NOT_FOUND_ERROR = 10008;
    public static final int RET_SIGNATURE_ERROR = 10009;
    public static final int RET_CERTIFICATE_REVOKED = 10010;
    public static final int RET_CRL_ERROR = 10011;
    public static final int RET_CODESIGN_DATA_ERROR = 10012;
    public static final int RET_CODE_SIGN_BLOCK_ERROR = 10013;
    public static final int RET_CODE_RESIGN_PROFILE_CHECK_ERROR = 10014;
    public static final int RET_PERMISSION_SIGN_ERROR = 10015;
    private boolean isResult;
    private int code;
    private String message;
    private List<X509Certificate> certificates;
    private List<X509CRL> crls;
    private List<SignerInformation> signerInfos;
    private List<SigningBlock> optionalBlocks;
    private Store<X509CertificateHolder> certificateHolderStore;
    private int signBlockVersion;
    private byte[] profile;
    private byte[] signatureSchemeBlock;
    private ZipFileInfo zipInfo;
    private HapUtils.HapSignBlockInfo hapSignBlockInfo;

    public VerifyResult() {
    }

    public VerifyResult(boolean isResult, int code, String message) {
        this.isResult = isResult;
        this.code = code;
        this.message = message;
    }

    public boolean isVerified() {
        return this.isResult;
    }

    public void setIsResult(boolean isResult) {
        this.isResult = isResult;
    }

    public int getCode() {
        return this.code;
    }

    public void setCode(int code) {
        this.code = code;
    }

    public String getMessage() {
        return this.message;
    }

    public void setMessage(String message) {
        this.message = message;
    }

    public List<X509Certificate> getCertificates() {
        return this.certificates;
    }

    public void setCertificates(List<X509Certificate> certificates) {
        this.certificates = certificates;
    }

    public List<X509CRL> getCrls() {
        return this.crls;
    }

    public void setCrls(List<X509CRL> crls) {
        this.crls = crls;
    }

    public List<SignerInformation> getSignerInfos() {
        return this.signerInfos;
    }

    public void setSignerInfos(List<SignerInformation> signerInfos) {
        this.signerInfos = signerInfos;
    }

    public List<SigningBlock> getOptionalBlocks() {
        return this.optionalBlocks;
    }

    public void setOptionalBlocks(List<SigningBlock> optionalBlocks) {
        this.optionalBlocks = optionalBlocks;
    }

    public Store<X509CertificateHolder> getCertificateHolderStore() {
        return this.certificateHolderStore;
    }

    public void setCertificateHolderStore(Store<X509CertificateHolder> certificateHolderStore) {
        this.certificateHolderStore = certificateHolderStore;
    }

    public int getSignBlockVersion() {
        return this.signBlockVersion;
    }

    public void setSignBlockVersion(int signBlockVersion) {
        this.signBlockVersion = signBlockVersion;
    }

    public byte[] getProfile() {
        return this.profile;
    }

    public void setProfile(byte[] profile) {
        this.profile = profile;
    }

    public void setSignatureSchemeBlock(byte[] signatureSchemeBlock) {
        this.signatureSchemeBlock = signatureSchemeBlock;
    }

    public byte[] getSignatureSchemeBlock() {
        return this.signatureSchemeBlock;
    }

    public void setZipInfo(ZipFileInfo zipInfo) {
        this.zipInfo = zipInfo;
    }

    public ZipFileInfo getZipInfo() {
        return this.zipInfo;
    }

    public void setHapSignBlockInfo(HapUtils.HapSignBlockInfo hapSignBlockInfo) {
        this.hapSignBlockInfo = hapSignBlockInfo;
    }

    public HapUtils.HapSignBlockInfo getHapSignBlockInfo() {
        return this.hapSignBlockInfo;
    }
}

