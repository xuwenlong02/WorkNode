/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.constants;

import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.resources.SignatureMgmtBundle;

public class CommonConstants {
    public static final String CERT_DEBUG_TYPE = "1";
    public static final String CERT_RELEASE_TYPE = "2";
    public static final String AUTO_FILE_NAME_PREFIX = "auto_debug_";
    public static final String MANUAL_SIGN_FILE_NAME_PREFIX = "manual_release_";
    public static final String CONFIG_PATH = "\\.ohos\\config\\";
    public static final String AUTO_SIGN_PARSE_PROVISION_FILE = "provision_verified_result.json";
    public static final String PROVISION_TYPE = "1";
    public static final String ERROR_CODE_NOT_HARMONY_USER = "205389904";
    public static final String ERROR_CODE_CER_EXCEEDS_LIMIT = "205389872";
    public static final String ERROR_CODE_DEVICE_EXCEEDS_LIMIT = "205389859";
    public static final String ERROR_CODE_DEVICE_NAME_REPEAT = "205389857";
    public static final String ERROR_CODE_PROVISION_EXCEEDS_LIMIT = "205389845";
    public static final String ERROR_CODE_PROVISION_TEST_EXCEEDS_LIMIT = "205389938";
    public static final String ERROR_CODE_APP_ID_INVALID = "205389959";
    public static final String ERROR_PROVISION_NAME_REPEAT = "205389830";
    public static final String SIGN_ALG = SignatureMgmtBundle.message("auto.sign.sign.algorithm", new Object[0]);
    public static final String END_HTML = "</html>";
    public static final String KEY_PERMISSIONS = "reqPermissions";
    public static final String KEY_OUTPUT = "output";
    public static final String ARTIFACT_NAME = "artifactName";
    public static final int DEFAULT_ERROR_CODE = 0;
    public static final String ACTION_PROXY_SETTINGS = HosProjectMgmtBundle.message("auto.sign.error.bar.button.http.proxy.settings", new Object[0]);
    public static final String ACTION_TRY_AGAIN = HosProjectMgmtBundle.message("auto.sign.error.bar.button.try.again", new Object[0]);
    public static final int PURE_SINGLE_APP = 1;
    public static final int CEF_ERROR_DEFAULT_CODE = -1;
}

