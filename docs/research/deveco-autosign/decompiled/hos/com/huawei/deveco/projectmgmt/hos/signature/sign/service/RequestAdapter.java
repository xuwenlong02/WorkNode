/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.hos.login.http.HttpClient
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.http.HttpEntity
 *  org.apache.http.client.config.RequestConfig
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.apache.http.client.methods.HttpPut
 *  org.apache.http.client.methods.HttpUriRequest
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.service;

import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.HttpClientHelp;
import com.intellij.openapi.diagnostic.Logger;
import java.io.IOException;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import org.apache.http.HttpEntity;
import org.apache.http.client.config.RequestConfig;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.apache.http.client.methods.HttpPut;
import org.apache.http.client.methods.HttpUriRequest;

public final class RequestAdapter {
    private static final Logger LOG = Logger.getInstance(RequestAdapter.class);
    private static final int LOGIN_TIME_OUT_CODE = 4000;

    private RequestAdapter() {
    }

    public static RequestAdapter getInstance() {
        return RequestAdapterHolder.INSTANCE;
    }

    public Optional<CloseableHttpResponse> get(String url, Map<String, String> header, Map<String, String> params) {
        RequestConfig requestConfig = HttpClient.getInstance().getRequestConfig(false, url);
        return HttpClient.getInstance().doGet(url, header, params, requestConfig);
    }

    public CloseableHttpResponse doPostEntity(String url, HttpEntity entity, Map<String, String> headMap) {
        CloseableHttpResponse response = null;
        try {
            RequestConfig requestConfig = HttpClient.getInstance().getRequestConfig(false, url);
            headMap.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
            response = HttpClient.getInstance().doPostEntity(url, headMap, requestConfig, entity);
        }
        catch (IOException e) {
            LOG.info(String.format(Locale.ENGLISH, "RequestAdapter post entry IO info, url: %s", url));
        }
        return response;
    }

    public CloseableHttpResponse doPutEntity(String url, HttpEntity entity, Map<String, String> header) {
        HttpPut httpPut = new HttpPut(url);
        RequestConfig requestConfig = HttpClient.getInstance().getRequestConfig(false, url);
        httpPut.setConfig(requestConfig);
        httpPut.setEntity(entity);
        if (header != null) {
            for (Map.Entry<String, String> entry : header.entrySet()) {
                httpPut.setHeader(entry.getKey(), entry.getValue());
            }
        }
        if (HttpClient.getInstance().getCsrfToken() != null) {
            httpPut.setHeader("X-CSRF-Token", HttpClient.getInstance().getCsrfToken());
        }
        httpPut.setHeader("User-Agent", "Chrome/49.0.2623.75");
        httpPut.setHeader("accept-language", "zh-CN");
        try {
            return HttpClient.getInstance().getHttpClient().execute((HttpUriRequest)httpPut);
        }
        catch (IOException e) {
            return null;
        }
    }

    public CloseableHttpResponse doDelete(String url, Map<String, String> header, HttpEntity httpEntity) {
        CloseableHttpResponse response = null;
        try {
            RequestConfig requestConfig = HttpClient.getInstance().getRequestConfig(false, url);
            header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
            response = HttpClientHelp.getInstance().doDeleteEntity(url, header, requestConfig, httpEntity);
        }
        catch (IOException e) {
            LOG.info(String.format(Locale.ENGLISH, "RequestAdapter post entry IO info, url: %s", url));
        }
        return response;
    }

    public CloseableHttpResponse doGet(String url, Map<String, String> header, Map<String, String> params) {
        CloseableHttpResponse response = null;
        RequestConfig requestConfig = HttpClient.getInstance().getRequestConfig(false, url);
        response = HttpClient.getInstance().doGet(url, header, params, requestConfig).orElse(null);
        return response;
    }

    public CloseableHttpResponse doPost(String url, Map<String, String> header, JSONObject params) {
        CloseableHttpResponse response = null;
        try {
            String contentType = "application/json";
            RequestConfig requestConfig = HttpClient.getInstance().getRequestConfig(false, url);
            response = HttpClient.getInstance().doPost(url, header, params, requestConfig, contentType);
        }
        catch (IOException e) {
            LOG.info(String.format(Locale.ENGLISH, "RequestAdapter post IO error, url: %s, message: %s", url, e.getMessage()));
        }
        return response;
    }

    public CloseableHttpResponse doPost(String url, Map<String, String> header, Map<String, Object> params) {
        CloseableHttpResponse response = null;
        try {
            RequestConfig requestConfig = HttpClient.getInstance().getRequestConfig(false, url);
            response = HttpClient.getInstance().doPost(url, header, params, requestConfig);
        }
        catch (IOException e) {
            LOG.info(String.format(Locale.ENGLISH, "RequestAdapter post IO error, url: %s, message: %s", url, e.getMessage()));
        }
        return response;
    }

    public boolean checkWhetherRetry(CloseableHttpResponse response, String responseContent) {
        if (response.getStatusLine().getStatusCode() == 401 && (response.getStatusLine().getReasonPhrase().contains("accessToken invalid") || response.getStatusLine().getReasonPhrase().contains("getTokenInfo return null"))) {
            LOG.info(String.format(Locale.ENGLISH, "checkWhetherRetry: %s %s", response.getStatusLine().getStatusCode(), response.getStatusLine().getReasonPhrase()));
            return true;
        }
        if (response.getStatusLine().getStatusCode() == 200 && responseContent != null) {
            try {
                JSONObject result2 = JSONObject.parseObject((String)responseContent);
                if (result2.containsKey("code") && result2.get("code") instanceof Integer && result2.getIntValue("code") == 4000) {
                    LOG.info(String.format(Locale.ENGLISH, "checkWhetherRetry: %s %s", response.getStatusLine().getStatusCode(), responseContent));
                    return true;
                }
            }
            catch (JSONException e) {
                LOG.warn("Failed to parse responseContent json");
            }
        }
        LOG.info(String.format(Locale.ENGLISH, "checkWhetherRetry failed: %s %s", response.getStatusLine().getStatusCode(), response.getStatusLine().getReasonPhrase()));
        return false;
    }

    public boolean checkResponse(CloseableHttpResponse response, String operation) {
        if (response == null) {
            LOG.info(String.format(Locale.ENGLISH, "response is null,operation: %s", operation));
            return true;
        }
        if (response.getStatusLine().getStatusCode() == 401 && (response.getStatusLine().getReasonPhrase().contains("accessToken invalid") || response.getStatusLine().getReasonPhrase().contains("getTokenInfo return null")) || response.getStatusLine().getStatusCode() == 200) {
            LOG.info(String.format(Locale.ENGLISH, "checkResponse is error. operation: %s %s", response.getStatusLine().getStatusCode(), response.getStatusLine().getReasonPhrase()));
            return false;
        }
        LOG.info(String.format(Locale.ENGLISH, "server response is finish. operation: %s %s", response.getStatusLine().getStatusCode(), response.getStatusLine().getReasonPhrase()));
        return true;
    }

    private static class RequestAdapterHolder {
        private static final RequestAdapter INSTANCE = new RequestAdapter();

        private RequestAdapterHolder() {
        }
    }
}

