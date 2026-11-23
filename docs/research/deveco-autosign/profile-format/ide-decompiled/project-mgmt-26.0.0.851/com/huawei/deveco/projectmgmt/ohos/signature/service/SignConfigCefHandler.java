/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.apache.commons.lang3.StringUtils
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.ohos.signature.service;

import com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.service.SignConfigService;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignTraceUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.ide.BrowserUtil;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.net.MalformedURLException;
import java.net.URL;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import org.apache.commons.lang3.StringUtils;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class SignConfigCefHandler {
    private static final Logger LOGGER = Logger.getInstance(SignConfigCefHandler.class);
    private static final int NONSENSE_ERROR_CODE = -1;
    private static final ExecutorService LOAD_SIGN_CONFIG_EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-LOAD_SIGN_CONFIG", (int)1);

    public static class HvigorFileContainSigningConfigHandler
    implements CefQueryHandler {
        private final ProjectModel projectModel;

        public HvigorFileContainSigningConfigHandler(HvigorProjectModelV2<?> projectModel) {
            this.projectModel = projectModel;
        }

        @Override
        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                HvigorFileContainSigningConfigHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                HvigorFileContainSigningConfigHandler.$$$reportNull$$$0(1);
            }
            LOGGER.info("Check is hvigorfile.ts contain sigingConfig");
            LOAD_SIGN_CONFIG_EXECUTOR.execute(() -> callback.success(SignConfigService.checkHvigorFileContainSigningConfig(this.projectModel)));
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2 = new Object[3];
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[0] = "data";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[0] = "callback";
                    break;
                }
            }
            objectArray[1] = "com/huawei/deveco/projectmgmt/ohos/signature/service/SignConfigCefHandler$HvigorFileContainSigningConfigHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class SignHelpHandler
    implements CefQueryHandler {
        @Override
        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                SignHelpHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                SignHelpHandler.$$$reportNull$$$0(1);
            }
            LOGGER.info("SignHelpHandler url ");
            String url = HelpUrlPathServiceImpl.getInstance().getDevelopUrl("ohos.auto.sign.help.url");
            if (StringUtils.isEmpty((CharSequence)url)) {
                return;
            }
            try {
                URL nodejsUrl = new URL(url);
                BrowserUtil.browse((URL)nodejsUrl);
            }
            catch (MalformedURLException e) {
                LOGGER.warn(String.format(Locale.ROOT, "Failed to open the help link. %s", e.getMessage()));
            }
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2 = new Object[3];
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[0] = "data";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[0] = "callback";
                    break;
                }
            }
            objectArray[1] = "com/huawei/deveco/projectmgmt/ohos/signature/service/SignConfigCefHandler$SignHelpHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class ObtainCerFingerprintHandler
    implements CefQueryHandler {
        @Override
        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                ObtainCerFingerprintHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                ObtainCerFingerprintHandler.$$$reportNull$$$0(1);
            }
            LOGGER.info("ObtainCerFingerprintHandler");
            String fingerprint = SignConfigService.getCerFingerprint(data);
            if (StringUtils.isNotEmpty((CharSequence)fingerprint)) {
                callback.success(fingerprint);
            } else {
                callback.failure(-1, ProjectMgmtBundle.message("auto.sign.fingerprint.tips", new Object[0]));
            }
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2 = new Object[3];
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[0] = "data";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[0] = "callback";
                    break;
                }
            }
            objectArray[1] = "com/huawei/deveco/projectmgmt/ohos/signature/service/SignConfigCefHandler$ObtainCerFingerprintHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class LoadSignConfigDataHandler
    implements CefQueryHandler {
        private final ProjectModel projectModel;

        public LoadSignConfigDataHandler(ProjectModel projectModel) {
            this.projectModel = projectModel;
        }

        @Override
        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                LoadSignConfigDataHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                LoadSignConfigDataHandler.$$$reportNull$$$0(1);
            }
            LOGGER.info("LoadSignConfigDataHandler");
            LOAD_SIGN_CONFIG_EXECUTOR.execute(() -> {
                String errorMessage = "";
                long beginTime = System.currentTimeMillis();
                try {
                    callback.success(SignConfigService.getLoadSignConfigData(data));
                }
                catch (SignException exception) {
                    callback.failure(1, exception.getErrorMessage());
                    errorMessage = exception.getErrorMessage();
                }
                finally {
                    SignConfigManager.getInstance().setRepeatBundleName("");
                    SignTraceUtil.trace(errorMessage, System.currentTimeMillis() - beginTime, this.projectModel);
                }
            });
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2 = new Object[3];
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[0] = "data";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[0] = "callback";
                    break;
                }
            }
            objectArray[1] = "com/huawei/deveco/projectmgmt/ohos/signature/service/SignConfigCefHandler$LoadSignConfigDataHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }
}

