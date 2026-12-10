/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.exception;

import com.ohos.hapsigntool.error.ErrorMsg;

public class CodeSignErrMsg {
    public static final ErrorMsg FILE_FORMAT_UNSUPPORTED_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("06").addErrCode("001").addDescription("Invalid file format").addCause("Unsupported file to sign").addSolution("Support file format: %s").build();
    public static final ErrorMsg READ_INPUT_STREAM_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("10").addErrCode("001").addDescription("Input stream read error").addCause("Read buffer from input error").build();
    public static final ErrorMsg CERTIFICATES_CONFIGURE_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("11").addErrCode("001").addDescription("Certificates error").addCause("%s").addSolution("Please check whether the certificate is correct").build();
    public static final ErrorMsg SIGNATURE_VERIFY_FAILED_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("11").addErrCode("002").addDescription("Certificates error").addCause("Signing failed").addSolution("Please check whether the keyAlias is correct").build();
    public static final ErrorMsg PROFILE_TYPE_UNSUPPORTED_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("001").addDescription("Profile content error").addCause("Unsupported profile type").addSolution("Value of 'type' in profile file should be debug or release").build();
    public static final ErrorMsg PROFILE_TYPE_NOT_EXISTED_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("001").addDescription("Profile content error").addCause("'type' not found in profile file").addSolution("Add 'type' to the profile file").build();
    public static final ErrorMsg PROFILE_BUNDLE_INFO_NOT_EXISTED_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("001").addDescription("Profile content error").addCause("'bundle-info' not found in profile file").addSolution("Add 'bundle-info' to the profile file").build();
    public static final ErrorMsg PROFILE_PLUGIN_ID_NOT_EXISTED_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("001").addDescription("Profile content error").addCause("'pluginDistributionIDs' not found in profile file").addSolution("Add 'pluginDistributionIDs' to the profile file").build();
    public static final ErrorMsg PROFILE_APPID_VALUE_TYPE_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("001").addDescription("Profile content error").addCause("Value type of app-identifier is not string").addSolution("Value type of app-identifier should be string").build();
    public static final ErrorMsg PROFILE_PLUGIN_ID_VALUE_TYPE_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("001").addDescription("Profile content error").addCause("Value type of pluginDistributionIDs is not string").addSolution("Value type of pluginDistributionIDs should be string").build();
    public static final ErrorMsg PROFILE_APPID_VALUE_LENGTH_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("001").addDescription("Profile content error").addCause("Value length of app-identifier is invalid").addSolution("Modify to a valid app-identifier in profile file").build();
    public static final ErrorMsg PROFILE_PLUGIN_ID_VALUE_LENGTH_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("001").addDescription("Profile content error").addCause("Value length of pluginDistributionIDs is invalid").addSolution("Modify to a valid pluginDistributionIDs in profile file").build();
    public static final ErrorMsg PROFILE_JSON_PARSE_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("001").addDescription("Profile content error").addCause("Profile json content is invalid").addSolution("Please check whether the profile file is correct").build();
    public static final ErrorMsg MODULE_JSON_PARSE_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("002").addDescription("module.json content error").addCause("module.json content is invalid").addSolution("Please check whether the module.json is correct").build();
    public static final ErrorMsg HNP_FILE_DESCRIPTION_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("002").addDescription("module.json content error").addCause("Hnp {%s} is not described in module.json").addSolution("Hnp file should be described in module.json").build();
    public static final ErrorMsg ELF_FILE_HEADER_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("003").addDescription("Elf file error").addCause("ELF {%s} is incorrect").addSolution("Failed to read the elf file, please check whether the file header information is correct").build();
    public static final ErrorMsg EXTRACT_HNP_FILE_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("12").addErrCode("004").addDescription("File format error").addCause("Extract hnp file {%s} error").addSolution("Check whether the hnp file is packaged correctly").build();
    public static final ErrorMsg ALGORITHM_NOT_SUPPORT_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("13").addErrCode("001").addDescription("Digest algorithm error").addCause("Invalid algorithm {%s}").addSolution("Support SHA-256 and SHA-512, if an error occurs, please check the JDK version").build();
    public static final ErrorMsg CODE_SIGN_INTERNAL_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("14").addErrCode("001").addDescription("Code sign internal error").addCause("%s").build();
    public static final ErrorMsg FILE_4K_ALIGNMENT_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("14").addErrCode("001").addDescription("Code sign internal error").addCause("Invalid data size {%d}, not a multiple of 4096").build();
    public static final ErrorMsg PAGE_INFO_ERROR = ErrorMsg.getCodeSignErrBuilder().addTypeCode("14").addErrCode("001").addDescription("Code sign internal error").addCause("Page info error : %s").build();
}

