/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import java.util.Set;
import org.apache.commons.lang3.StringUtils;

public enum SignatureCodeInfo {
    FAIL_TO_LOAD_AGREEMENT("error_00001", "auto.sign.query.agreement.error"),
    CANCEL_SIGN_AGREEMENT("error_00002", "auto.sign.agreement.sign.error"),
    UNABLE_TO_SIGN_SIGN_AGREEMENT("error_00003", "auto.sign.agreement.sign.fail.error"),
    ERROR_WHILE_GENERATE_KEY("error_00031", "auto.sign.generate.key.error"),
    ERROR_WHILE_GENERATE_CSR("error_00032", "auto.sign.generate.csr.error"),
    ERROR_HOME_PATH_INVALID("error_00033", "home.path.invalid"),
    NO_DEVICE("error_00061", "auto.sign.no.device.error"),
    ERROR_WHILE_ADD_DEVICE("error_00062", "auto.sign.add.device.error"),
    DEVICE_LIMIT_REACHED("error_00063", "auto.sign.device.exceed.limit.error"),
    DEVICE_NAME_REPEAT("error_00064", "auto.sign.add.device.duplicate.error"),
    OBTAIN_TOOLCHAINS_ERROR("error_00067", "auto.sign.openharmony.sdkpath.error"),
    OBTAIN_TOOLCHAINS_ERROR_MAC("error_00068", "auto.sign.openharmony.sdkpath.error.mac"),
    ERROR_WHILE_GET_TEAM_INFO("error_00101", "auto.sign.get.user.team.error"),
    ERROR_WHILE_DOWNLOAD_CER("error_00131", "auto.sign.download.cer.error"),
    ERROR_WHILE_READ_CSR("error_00132", "auto.sign.read.csrfile.error"),
    USER_NOT_HARMONY_ALLOW("error_00133", "auto.sign.no.harmony.user.error"),
    ERROR_DOWNLOAD_FILE_403("error_00134", "auto.sign.no.download.permission.error"),
    CERTIFICATES_EXCEEDS_LIMIT("error_00135", "auto.sign.certificate.exceed.limit.error"),
    LOGIN_INVALIDATE("error_00136", "auto.sign.login.invalidation.error"),
    CER_OR_PROFILE_INVALID("error_00137", "auto.sign.file.error"),
    ERROR_WHILE_DOWNLOAD_PROFILE("error_00161", "auto.sign.download.profile.error"),
    ERROR_WHILE_PARSE_PROFILE("error_00162", "auto.sign.parse.profile.error"),
    TEST_PROVISION_EXCEEDS_LIMIT("error_00163", "auto.sign.test.provision.exceed.limit"),
    INVALID_APPID("error_00164", "auto.sign.app.id.invalid"),
    TEST_PROVISION_CANCEL_ACL_APPLY("error_00165", "acl.permissions.apply.fail"),
    ADD_PROFILE_FAIL("error_00166", "auto.sign.add.profile.error"),
    PROFILE_NAME_REPEAT("error_00171", "auto.sign.provision.name.repeat"),
    QUERY_ACL_EXCEPTION("error_00172", "auto.sign.search.acl.permissions.validate.error"),
    ALL_ACL_NOT_SUBMIT("error_00173", "acl.real.has.not.requested.permission", 173),
    HAVE_ACL_NOT_SUBMIT("error_00174", "acl.real.has.not.requested.permission", 174),
    NO_SDK_INFO("error_00201", "auto.sign.hos.sdkpath.error"),
    ERROR_WHILE_ENCRYPTION("error_00231", "auto.sign.encryption.exist.error"),
    CERTIFICATE_HAS_EXPIRED("error_00261", "auto.sign.certificate.invalidation", 261),
    CERTIFICATE_AND_PROFILE_NOT_INCONSISTENT("error_00262", "auto.sign.certificate.inconsistent"),
    ACCOUNT_KIT_ABORT("error_00263", "capabilities.manual.abort.result.text"),
    MODULE_HAS_DUPLICATE_PERMISSION("error_00301", "auto.sign.duplicate.permission"),
    NO_AGC_PERMISSION("error_00331", "auto.sign.permissions.validate.error"),
    INTERNAL_ERR("error_00361", "internal.unknown.error"),
    SUBSCRIBE_CAPABILITIES_ERROR("error_00401", "capabilities.subscribe.fail"),
    SEARCH_CAPABILITIES_ERROR("error_00402", "search.capabilities.permissions.validate.error"),
    APP_NOT_HARMONY_ERROR("error_00403", "app.not.harmony.validate.error"),
    ATOMIC_BUNDLE_NAME_VALIDATE_ERROR("error_00431", ""),
    APPLICATION_BUNDLE_NAME_VALIDATE_ERROR("error_00432", ""),
    APP_BUNDLE_NAME_CONFLICT("error_00431", "check.bundle.name.conflict", 101),
    APP_BUNDLE_NAME_NOT_EXIST("error_00432", "check.bundle.name.not.exist", 102),
    ATOMIC_SERVICE_BUNDLE_NAME_INVALID_FORMAT("error_00433", "check.bundle.name.atomic.service.invalid.format", 103),
    ATOMIC_SERVICE_BUNDLE_NAME_CONFLICT("error_00434", "check.bundle.name.conflict", 104),
    ATOMIC_SERVICE_BUNDLE_NAME_NOT_EXIST("error_00435", "check.bundle.name.not.exist", 105),
    CHECK_BUNDLE_NAME_FAIL("error_00436", "check.bundle.name.fail"),
    CHECK_APPID_FAIL("error_00437", "check.appid.error"),
    DEFAULT_SUCCESS("success_00001", ""),
    NO_NEED_RESIGN("success_00002", ""),
    TEST_PROVISION_ACL_CONTINUE("success_00031", ""),
    ACCOUNT_KIT_CONTINUE("success_00061", ""),
    TEMPORARILY_CER("success_00063", ""),
    FETCH_ACL_PERMISSIONS_ERROR("error_00441", "apply.acl.fetch.remote.acl.failed");

    private final String code;
    private final String messageKey;
    private final int errorCode;
    public static final Set<Integer> ERROR_CODES_SHOULD_ADD_APP_ID;

    private SignatureCodeInfo(String code, String messageKey) {
        this.code = code;
        this.messageKey = messageKey;
        this.errorCode = 0;
    }

    private SignatureCodeInfo(String code, String messageKey, int errorCode) {
        this.code = code;
        this.messageKey = messageKey;
        this.errorCode = errorCode;
    }

    public String getCode() {
        return this.code;
    }

    public String getMessageKey() {
        return this.messageKey;
    }

    public int getErrorCode() {
        return this.errorCode;
    }

    public boolean isSuccess() {
        return this.code.contains("success");
    }

    public static ResultInfo setCodeMessage(ResultInfo resultInfo, SignatureCodeInfo signatureCodeInfo, Object ... params) {
        resultInfo.setCode(signatureCodeInfo.code);
        resultInfo.setErrorCode(signatureCodeInfo.errorCode);
        resultInfo.setResultContent(SignatureCodeInfo.getErrorMessage(signatureCodeInfo.messageKey, params));
        resultInfo.setSuccess(signatureCodeInfo.isSuccess());
        return resultInfo;
    }

    public static String getErrorMessage(String resultMessageKey, Object ... params) {
        if (StringUtils.isBlank((CharSequence)resultMessageKey)) {
            return "";
        }
        return HosProjectMgmtBundle.message(resultMessageKey, params);
    }

    static {
        ERROR_CODES_SHOULD_ADD_APP_ID = Set.of(Integer.valueOf(SignatureCodeInfo.APP_BUNDLE_NAME_NOT_EXIST.errorCode), Integer.valueOf(SignatureCodeInfo.ATOMIC_SERVICE_BUNDLE_NAME_INVALID_FORMAT.errorCode), Integer.valueOf(SignatureCodeInfo.ATOMIC_SERVICE_BUNDLE_NAME_CONFLICT.errorCode), Integer.valueOf(SignatureCodeInfo.ATOMIC_SERVICE_BUNDLE_NAME_NOT_EXIST.errorCode));
    }
}

