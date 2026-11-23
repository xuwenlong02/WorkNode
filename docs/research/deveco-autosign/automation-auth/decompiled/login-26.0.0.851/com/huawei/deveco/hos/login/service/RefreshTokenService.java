/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hos.login.service;

import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.LogSubject;
import com.huawei.deveco.hos.login.http.HttpHelpDeveco;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.util.TokenUtils;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import java.util.HashMap;
import org.apache.commons.lang3.StringUtils;

public class RefreshTokenService {
    private static final Logger LOG = Logger.getInstance((String)RefreshTokenService.class.getName());
    private static final RefreshTokenService REFRESH_TOKEN_SERVICE = new RefreshTokenService();

    public static RefreshTokenService getInstance() {
        return REFRESH_TOKEN_SERVICE;
    }

    public void refresh(Project project) {
        this.refresh(project, true);
    }

    public void refresh(Project project, boolean showInvalidDialog) {
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            try {
                JSONObject userInfo;
                String at;
                LOG.info("start refresh accessToken ...");
                HttpHelpDeveco httpHelpDeveco = CommonUtils.getHttpHelp();
                HashMap<String, String> header = new HashMap<String, String>();
                header.put("jwtToken", LoginAccount.getInstance().getToken());
                header.put("refresh", "true");
                JSONObject tokenInfo = httpHelpDeveco.checkNewToken(header).orElse(null);
                if (tokenInfo == null) {
                    LOG.warn("getTokenInfo fail");
                    return;
                }
                if (Boolean.valueOf(tokenInfo.get("status").toString()).booleanValue() && !StringUtils.isEmpty((CharSequence)(at = (userInfo = tokenInfo.getJSONObject("userInfo")).getString("accessToken")))) {
                    LoginAccount.getInstance().setAccessToken(at);
                    HttpHeader.getInstance().getHeaders().put("accessToken", at);
                    return;
                }
                HiAiLoginService.setLoginFlag(false);
                ApplicationManager.getApplication().invokeLater(() -> {
                    if (showInvalidDialog) {
                        TokenUtils.showTokenInvalidDialog(project);
                    } else {
                        LogSubject.signOut();
                    }
                });
            }
            catch (JSONException e) {
                LOG.error("refresh accessToken failed , {}", new String[]{e.getMessage()});
            }
        });
    }
}

