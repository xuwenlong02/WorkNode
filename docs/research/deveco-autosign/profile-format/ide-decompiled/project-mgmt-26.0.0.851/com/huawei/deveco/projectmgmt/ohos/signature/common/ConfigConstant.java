/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.ohos.signature.common;

import com.huawei.deveco.projectmgmt.ohos.signature.common.OhosSignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil;

public class ConfigConstant {
    public static final String AUTO_KRY_STORE = SignConfigFuncUtil.getDebugData();
    public static final String SIGN_ALG = OhosSignatureMgmtBundle.message("auto.sign.sign.algorithm", new Object[0]);
    public static final String FLAG_FALSE = "false";
    public static final String DOUBLE_QUOTATION = "\"";
    public static final String KRY_STORE = AUTO_KRY_STORE;
    public static final String KRY_ALIAS = "debugKey";
    public static final int SIGN_ITEM_EMPTY = 0;
    public static final int SIGN_ITEM_NOT_EMPTY = 1;
    public static final int SIGN_ITEM_EXISTS_EMPTY = 2;
    public static final String KEY_MATERIAL = "material";
    public static final String KEY_SIGNING_CONFIGS = "signingConfigs";
    public static final String KEY_SIGNING_CONFIGS_INFO = "signingConfigsInfo";
    public static final String KEY_CHANGED_NAMES = "changedNames";
    public static final String KEY_IS_MODIFIED = "isModified";
    public static final String KEY_NAME = "name";
    public static final String VERIFY_PROFILE = "verify-profile";
    public static final String BUNDLE_INFO = "bundle-info";
    public static final String BUNDLE_NAME = "bundle-name";
    public static final String DIST_CERT = "distribution-certificate";
    public static final String DEV_CERT = "development-certificate";
    public static final String CAPABILITIES = "capabilities";
}

