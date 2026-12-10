/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.service.RefreshTokenService
 *  com.huawei.deveco.hos.login.util.CommonUtils
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.extensions.ExtensionPointName
 *  com.intellij.openapi.progress.ProgressIndicator
 *  com.intellij.openapi.progress.Task$Backgroundable
 *  com.intellij.openapi.project.Project
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.smartprofiler.handler;

import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.service.RefreshTokenService;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.smartprofiler.handler.CustomInfoHandlerExt;
import com.huawei.smartprofiler.handler.TokenHandler;
import com.huawei.smartprofiler.handler.TokenHandlerExt;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.extensions.ExtensionPointName;
import com.intellij.openapi.progress.ProgressIndicator;
import com.intellij.openapi.progress.Task;
import com.intellij.openapi.project.Project;
import java.util.concurrent.locks.Lock;
import java.util.concurrent.locks.ReentrantLock;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;

public class SmartProfilerHandler
implements TokenHandlerExt,
CustomInfoHandlerExt {
    private static final ExtensionPointName<TokenHandlerExt> HANDLE_POINT_NAMES = new ExtensionPointName("com.huawei.deveco.insight.tokenHandlerExt");
    private static final ExtensionPointName<CustomInfoHandlerExt> CUSTOM_INFO_POINT_NAMES = new ExtensionPointName("com.huawei.deveco.insight.customInfoHandlerExt");
    private static final Lock LOGIN_LOCK = new ReentrantLock();

    private SmartProfilerHandler() {
    }

    public static SmartProfilerHandler getInstance() {
        return InstanceHolder.INSTANCE;
    }

    @Override
    public String getToken() {
        for (TokenHandlerExt handlerExt : (TokenHandlerExt[])HANDLE_POINT_NAMES.getExtensions()) {
            String token = handlerExt.getToken();
            if (token.isEmpty()) continue;
            return token;
        }
        return TokenHandler.getInstance().getToken();
    }

    @Override
    public Boolean hasLogin() {
        for (TokenHandlerExt handlerExt : (TokenHandlerExt[])HANDLE_POINT_NAMES.getExtensions()) {
            if (handlerExt.hasLogin() == null) continue;
            return handlerExt.hasLogin();
        }
        return StringUtils.isNotEmpty((CharSequence)SmartProfilerHandler.getAccessToken());
    }

    @Override
    public void login(Project project) {
        int n = 0;
        TokenHandlerExt[] tokenHandlerExtArray = (TokenHandlerExt[])HANDLE_POINT_NAMES.getExtensions();
        int n2 = tokenHandlerExtArray.length;
        if (n < n2) {
            TokenHandlerExt handlerExt = tokenHandlerExtArray[n];
            handlerExt.login(project);
            return;
        }
        ApplicationManager.getApplication().invokeLater(() -> {
            if (CommonUtils.judgmentLoginPanel((Project)project)) {
                return;
            }
            SmartProfilerHandler.createBackgroundTask(project).queue();
        });
    }

    @Override
    public Object getModelInfos() {
        int n = 0;
        CustomInfoHandlerExt[] customInfoHandlerExtArray = (CustomInfoHandlerExt[])CUSTOM_INFO_POINT_NAMES.getExtensions();
        int n2 = customInfoHandlerExtArray.length;
        if (n < n2) {
            CustomInfoHandlerExt handlerExt = customInfoHandlerExtArray[n];
            return handlerExt.getModelInfos();
        }
        return null;
    }

    @Override
    public Object getAgentInfos() {
        int n = 0;
        CustomInfoHandlerExt[] customInfoHandlerExtArray = (CustomInfoHandlerExt[])CUSTOM_INFO_POINT_NAMES.getExtensions();
        int n2 = customInfoHandlerExtArray.length;
        if (n < n2) {
            CustomInfoHandlerExt handlerExt = customInfoHandlerExtArray[n];
            return handlerExt.getAgentInfos();
        }
        return null;
    }

    @Override
    public Object modifyAgentInfo(String model, Integer modelId) {
        int n = 0;
        CustomInfoHandlerExt[] customInfoHandlerExtArray = (CustomInfoHandlerExt[])CUSTOM_INFO_POINT_NAMES.getExtensions();
        int n2 = customInfoHandlerExtArray.length;
        if (n < n2) {
            CustomInfoHandlerExt handleExt = customInfoHandlerExtArray[n];
            return handleExt.modifyAgentInfo(model, modelId);
        }
        return null;
    }

    private static String getAccessToken() {
        return LoginAccount.getInstance().getAccessToken();
    }

    private static Task.Backgroundable createBackgroundTask(final Project project) {
        return new Task.Backgroundable(project, "smartprofiler", false){

            public void run(@NotNull ProgressIndicator indicator) {
                if (indicator == null) {
                    1.$$$reportNull$$$0(0);
                }
                if (!LOGIN_LOCK.tryLock()) {
                    return;
                }
                try {
                    SmartProfilerHandler.refreshAccessToken(project);
                }
                finally {
                    LOGIN_LOCK.unlock();
                }
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "indicator", "com/huawei/smartprofiler/handler/SmartProfilerHandler$1", "run"));
            }
        };
    }

    private static void refreshAccessToken(@NotNull Project project) {
        if (project == null) {
            SmartProfilerHandler.$$$reportNull$$$0(0);
        }
        RefreshTokenService.getInstance().refresh(project, true);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "project", "com/huawei/smartprofiler/handler/SmartProfilerHandler", "refreshAccessToken"));
    }

    private static class InstanceHolder {
        public static final SmartProfilerHandler INSTANCE = new SmartProfilerHandler();

        private InstanceHolder() {
        }
    }
}

