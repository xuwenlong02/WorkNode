/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.service.HiAiLoginService
 *  com.huawei.deveco.hos.login.service.RefreshTokenService
 *  com.huawei.deveco.insight.ohos.common.ProjectContext
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.smartprofiler.handler;

import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.service.RefreshTokenService;
import com.huawei.deveco.insight.ohos.common.ProjectContext;
import org.apache.commons.lang3.StringUtils;

public class TokenHandler {
    private static final int TOKEN_VALIDITY_TIME = 2400000;
    private long loginTime = 0L;

    public static TokenHandler getInstance() {
        return InstanceHolder.INSTANCE;
    }

    public boolean isExpired() {
        return System.currentTimeMillis() > this.loginTime + 2400000L;
    }

    public void setLoginTime(long loginTime) {
        this.loginTime = loginTime;
    }

    public String getToken() {
        String newToken = LoginAccount.getInstance().getAccessToken();
        if (!StringUtils.isNotEmpty((CharSequence)newToken) || TokenHandler.getInstance().isExpired()) {
            RefreshTokenService.getInstance().refresh(ProjectContext.getProject(), false);
            boolean isLogin = HiAiLoginService.getLoginFlag();
            if (isLogin) {
                TokenHandler.getInstance().setLoginTime(System.currentTimeMillis());
            }
            return isLogin ? LoginAccount.getInstance().getAccessToken() : "";
        }
        return newToken;
    }

    private static class InstanceHolder {
        public static final TokenHandler INSTANCE = new TokenHandler();

        private InstanceHolder() {
        }
    }
}

