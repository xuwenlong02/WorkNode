/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.sdkmanager.core.domain.ApiVersion
 *  com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil
 *  com.intellij.openapi.util.SystemInfo
 */
package com.huawei.deveco.projectmgmt.ohos.signature.utils;

import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmgmt.ohos.template.utils.TemplateConstant;
import com.huawei.deveco.sdkmanager.core.domain.ApiVersion;
import com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil;
import com.intellij.openapi.util.SystemInfo;
import java.io.File;

public class DebugSignPathUtil {
    private static final String OHOS_DEBUG_FILE_NAME_PREFIX = "auto_ohos_";
    private static final String OHOS_CONFIG_PATH = File.separator + ".ohos" + File.separator + "config" + File.separator + "openharmony" + File.separator;
    private static final String OHOS_UNDERLINE = "_";

    public static String getLocalAutoSignRootPath() {
        return AutoSignPathUtil.getUserHome() + OHOS_CONFIG_PATH;
    }

    public static String getDebugKeyStorePath(String configName, String bundleName, String projectBaseName) {
        return DebugSignPathUtil.getLocalAutoSignRootPath() + OHOS_DEBUG_FILE_NAME_PREFIX + configName + OHOS_UNDERLINE + projectBaseName + OHOS_UNDERLINE + bundleName + ".p12";
    }

    public static String getDebugCsrPath(String configName, String bundleName, String projectBaseName) {
        return DebugSignPathUtil.getLocalAutoSignRootPath() + OHOS_DEBUG_FILE_NAME_PREFIX + configName + OHOS_UNDERLINE + projectBaseName + OHOS_UNDERLINE + bundleName + ".csr";
    }

    public static String getDebugCertPath(String configName, String bundleName, String projectBaseName) {
        return AutoSignPathUtil.getSignCanonicalPath(DebugSignPathUtil.getLocalAutoSignRootPath() + OHOS_DEBUG_FILE_NAME_PREFIX + configName + OHOS_UNDERLINE + projectBaseName + OHOS_UNDERLINE + bundleName) + ".cer";
    }

    public static String getDebugProfilePath(String configName, String bundleName, String projectBaseName) {
        return AutoSignPathUtil.getSignCanonicalPath(DebugSignPathUtil.getLocalAutoSignRootPath() + OHOS_DEBUG_FILE_NAME_PREFIX + configName + OHOS_UNDERLINE + projectBaseName + OHOS_UNDERLINE + bundleName) + ".p7b";
    }

    public static String getHdcFile() throws SignException {
        String hdc = "hdc_std.exe";
        if (SystemInfo.isLinux || SystemInfo.isMac) {
            hdc = "hdc_std";
        }
        String ohosHdcPath = AutoSignPathUtil.getOhosHdcPath() + File.separator;
        ApiVersion compileSdkVersion = SignConfigManager.getInstance().getProjectModel().getFullCompileSdkVersion();
        if (ComponentVersionUtil.compareApiVersion((ApiVersion)compileSdkVersion, (ApiVersion)TemplateConstant.FULL_API_VERSION_9) >= 0) {
            String newHdc = "hdc.exe";
            if (SystemInfo.isLinux || SystemInfo.isMac) {
                newHdc = "hdc";
            }
            if (new File(ohosHdcPath + newHdc).exists()) {
                return ohosHdcPath + newHdc;
            }
        }
        return ohosHdcPath + hdc;
    }
}

