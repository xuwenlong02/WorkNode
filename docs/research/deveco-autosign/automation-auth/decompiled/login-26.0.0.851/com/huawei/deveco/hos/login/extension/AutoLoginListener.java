/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.AppLifecycleListener
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hos.login.extension;

import com.huawei.deveco.hos.login.extension.LoginActivity;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.util.TokenStorageUtil;
import com.intellij.ide.AppLifecycleListener;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import org.apache.commons.lang3.StringUtils;

public class AutoLoginListener
implements AppLifecycleListener {
    private static final Logger LOG = Logger.getInstance(AutoLoginListener.class);

    public void appStarted() {
        if (HiAiLoginService.getLoginFlag().booleanValue()) {
            return;
        }
        String jwtToken = TokenStorageUtil.loadToken();
        if (StringUtils.isEmpty((CharSequence)jwtToken)) {
            LOG.info("[Auto Login] JWT token is empty");
            return;
        }
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            HiAiLoginService.LoginResult loginResult = HiAiLoginService.loginSuccess(jwtToken);
            if (loginResult.success()) {
                LOG.info("[Auto Login] Login successful");
                LoginActivity.EP.forEachExtensionSafe(LoginActivity::postLoginSuccess);
            } else {
                TokenStorageUtil.clearToken();
            }
        });
    }
}

