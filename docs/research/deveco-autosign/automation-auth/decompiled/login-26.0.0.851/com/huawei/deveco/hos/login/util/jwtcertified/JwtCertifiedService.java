/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.hos.login.util.jwtcertified;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.intellij.openapi.diagnostic.Logger;
import java.util.HashMap;

public class JwtCertifiedService {
    public static final String JWT_TOKEN = "jwtToken";
    private static final String FLAG_TRUE = "true";
    private static final Logger LOGGER = Logger.getInstance(JwtCertifiedService.class);
    private static final JwtCertifiedService INSTANCE = new JwtCertifiedService();

    private JwtCertifiedService() {
    }

    public static JwtCertifiedService getInstance() {
        return INSTANCE;
    }

    public boolean authentication(String jwtToken) {
        if (jwtToken == null) {
            return false;
        }
        if (jwtToken.isEmpty()) {
            return false;
        }
        HashMap<String, String> header = new HashMap<String, String>();
        header.put(JWT_TOKEN, jwtToken);
        JSONObject tokenInfo = CommonUtils.getHttpHelp().checkNewToken(header).orElse(null);
        if (tokenInfo == null) {
            return false;
        }
        return tokenInfo.getBoolean("status") == null ? false : tokenInfo.getBoolean("status");
    }
}

