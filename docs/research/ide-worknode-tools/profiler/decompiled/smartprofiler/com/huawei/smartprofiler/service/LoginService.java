/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.IdeProperties
 *  com.huawei.deveco.hos.login.http.HttpClient
 *  com.huawei.deveco.hos.login.service.HiAiLoginService
 *  com.huawei.deveco.hos.login.service.RefreshTokenService
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.HttpResponse
 *  org.apache.http.client.config.RequestConfig
 *  org.apache.http.client.methods.CloseableHttpResponse
 */
package com.huawei.smartprofiler.service;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.service.RefreshTokenService;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.diagnostic.Logger;
import java.io.IOException;
import java.util.Collection;
import java.util.Locale;
import java.util.Map;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.HttpResponse;
import org.apache.http.client.config.RequestConfig;
import org.apache.http.client.methods.CloseableHttpResponse;

@Service(value={Service.Level.APP})
public final class LoginService {
    private static final Logger logger = Logger.getInstance(LoginService.class);
    private static final String PRIVACY_VALUE = "codegenie.privacyAgreementMap";
    private static final int TIMEOUT = 300;
    private static final String KEY_ERROR = "error";
    private static final String ERROR_CODE = "errorCode";
    private static final String SESSION_TIMEOUT = "session timeout";
    private static final String PRIVACY_ID = "10069";
    private static final String TERMS_ID = "30000092";
    private boolean isAgreeDisclaim = false;

    public static LoginService getInstance() {
        return (LoginService)ApplicationManager.getApplication().getService(LoginService.class);
    }

    public boolean isAgreeDisclaim() {
        if (this.isAgreeDisclaim) {
            return true;
        }
        String userId = LoginAccount.getInstance().getUserId();
        if (StringUtils.isEmpty((CharSequence)userId)) {
            return false;
        }
        boolean isAgreed = this.getLocalPrivacyAgreementByUserId(userId);
        if (isAgreed) {
            this.isAgreeDisclaim = true;
            return true;
        }
        boolean privacySign = this.queryAgreement(PRIVACY_ID);
        if (!privacySign) {
            this.isAgreeDisclaim = false;
            return false;
        }
        return this.queryAgreement(TERMS_ID);
    }

    public void setIsAgreeDisclaim(boolean isAgreeDisclaim) {
        this.isAgreeDisclaim = isAgreeDisclaim;
    }

    private boolean getLocalPrivacyAgreementByUserId(String userId) {
        try {
            String agreeMapStr = PropertiesComponent.getInstance().getValue(PRIVACY_VALUE);
            if (StringUtils.isEmpty((CharSequence)agreeMapStr)) {
                logger.debug("privacy agreement str is empty");
                return false;
            }
            JSONObject agreeMap = JSONObject.parseObject((String)agreeMapStr);
            if (agreeMap == null) {
                logger.debug("privacy agreement map is null");
                return false;
            }
            return agreeMap.containsKey(userId);
        }
        catch (JSONException e) {
            return false;
        }
    }

    private boolean queryAgreement(String privacyId) {
        String url = IdeProperties.getTmsUrl((String)"user.url");
        try {
            JSONObject param = this.buildQueryParam(privacyId);
            HttpClient client = HttpClient.getInstance();
            CloseableHttpResponse response = client.doPost(url, null, (Map)param, this.getRequestConfig());
            String result = client.getString((HttpResponse)response);
            logger.debug(String.format(Locale.ROOT, "query agreement version result:%s", result));
            JSONObject resJson = JSONObject.parseObject((String)result);
            if (resJson.containsKey(KEY_ERROR) && SESSION_TIMEOUT.equals(resJson.getString(KEY_ERROR))) {
                logger.info("query agreement session timeout, refresh token first");
                RefreshTokenService.getInstance().refresh(null, false);
                if (!HiAiLoginService.getLoginFlag().booleanValue()) {
                    logger.warn("refresh login token failed, retry login first");
                    return false;
                }
                CloseableHttpResponse retryResp = client.doPost(url, null, (Map)param, this.getRequestConfig());
                String retryResult = client.getString((HttpResponse)retryResp);
                logger.debug(String.format(Locale.ROOT, "retry query agreement result:%s", retryResult));
                resJson = JSONObject.parseObject((String)retryResult);
            }
            if (resJson.getIntValue(ERROR_CODE) == 0) {
                JSONArray signArr = resJson.getJSONArray("signInfo");
                if (CollectionUtils.isEmpty((Collection)signArr)) {
                    return false;
                }
                if (!signArr.getJSONObject(0).getBooleanValue("isAgree")) {
                    return false;
                }
                JSONArray versionArr = resJson.getJSONArray("versionInfo");
                Integer newestVersion = versionArr.getJSONObject(0).getInteger("newestVersion");
                Integer signedVersion = signArr.getJSONObject(0).getInteger("version");
                return this.compareAgreementVersion(newestVersion, signedVersion);
            }
        }
        catch (JSONException | IOException e) {
            logger.warn("query agreement version exception: " + e.getMessage());
        }
        return false;
    }

    private RequestConfig getRequestConfig() {
        return RequestConfig.custom().setConnectTimeout(300).setConnectionRequestTimeout(300).setSocketTimeout(300).setRedirectsEnabled(false).build();
    }

    private boolean compareAgreementVersion(Integer newestVersion, Integer signedVersion) {
        if (newestVersion == null) {
            return true;
        }
        if (signedVersion == null) {
            return false;
        }
        return signedVersion >= newestVersion;
    }

    private JSONObject buildQueryParam(String privacyId) {
        JSONObject agrInfo = new JSONObject().fluentPut("agrType", (Object)privacyId).fluentPut("country", (Object)"CN").fluentPut("signType", (Object)0).fluentPut("branchId", (Object)0);
        JSONObject reqJson = new JSONObject().fluentPut("obtainVersion", (Object)true).fluentPut("agrInfo", (Object)new JSONArray().fluentAdd((Object)agrInfo));
        return new JSONObject().fluentPut("nsp_svc", (Object)"as.user.query").fluentPut("access_token", (Object)LoginAccount.getInstance().getAccessToken()).fluentPut("request", (Object)reqJson);
    }
}

