/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.sdkmanager.core.util.OsTypeUtil
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.projectmgmt.ohos.signature.common;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtBundle;
import com.huawei.deveco.sdkmanager.core.util.OsTypeUtil;
import com.intellij.openapi.diagnostic.Logger;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Optional;

public class SignException
extends Exception {
    private static final Logger LOG = Logger.getInstance(SignException.class);
    private static final String COMMON_JSON_FILE = "errorCode/SignErrorCode.json";
    private static final JSONObject JSON_OBJECT = SignException.jsonResource();
    private static final String DEFAULT_ERROR_MESSAGE = "service error";
    private static final long serialVersionUID = 2070951195972042753L;
    private Integer errorCode = 0;
    private final String errorMessage;

    public SignException(Integer errorCode, String addMessage) {
        this.errorCode = errorCode;
        if (errorCode == 1000) {
            String buildErrorMessage = SignException.buildErrorMessage(errorCode, ProjectMgmtBundle.message("settings.path.win", new Object[0]), addMessage);
            if (OsTypeUtil.isMac()) {
                buildErrorMessage = SignException.buildErrorMessage(errorCode, ProjectMgmtBundle.message("settings.path.mac", new Object[0]), addMessage);
            }
            this.errorMessage = buildErrorMessage;
        } else {
            this.errorMessage = SignException.buildErrorMessage(errorCode, new Object[0]);
        }
    }

    public SignException(String errorMessage) {
        this.errorMessage = errorMessage;
    }

    public Integer getErrorCode() {
        return this.errorCode;
    }

    public String getErrorMessage() {
        return this.errorMessage;
    }

    private static String buildErrorMessage(Integer errorCode, Object ... params) {
        Object messageKeyObj = Optional.ofNullable(JSON_OBJECT).map(json -> json.get(errorCode.toString())).orElse(DEFAULT_ERROR_MESSAGE);
        if (messageKeyObj instanceof String) {
            String messageKey = (String)messageKeyObj;
            return ProjectMgmtBundle.message(messageKey, params);
        }
        return "";
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private static JSONObject jsonResource() {
        JSONObject jsonObject = new JSONObject();
        try (InputStream is = SignException.class.getClassLoader().getResourceAsStream(COMMON_JSON_FILE);){
            if (is == null) {
                LOG.warn("get common.json failed.");
                JSONObject jSONObject = jsonObject;
                return jSONObject;
            }
            try (BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8));){
                String line;
                StringBuilder sb = new StringBuilder();
                while ((line = br.readLine()) != null) {
                    sb.append(line);
                }
                jsonObject = JSON.parseObject((String)sb.toString());
                is.close();
                return jsonObject;
            }
        }
        catch (IOException e) {
            LOG.warn("read common.json failed: " + e.getMessage());
            return jsonObject;
        }
        catch (JSONException e) {
            LOG.warn("read common.json failed: parse json failed");
        }
        return jsonObject;
    }
}

