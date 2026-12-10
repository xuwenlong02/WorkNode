/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.hos.login.http.HttpClient
 *  com.intellij.util.net.HttpConfigurable
 *  org.apache.http.HttpEntity
 *  org.apache.http.client.config.RequestConfig
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.apache.http.client.methods.HttpUriRequest
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.service;

import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.HttpDeleteEntity;
import com.intellij.util.net.HttpConfigurable;
import java.io.IOException;
import java.util.Map;
import org.apache.http.HttpEntity;
import org.apache.http.client.config.RequestConfig;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.apache.http.client.methods.HttpUriRequest;

public class HttpClientHelp
extends HttpClient {
    private static final String STRING_USER_AGENT = "User-Agent";
    private static final String STRING_CHROME = "Chrome/49.0.2623.75";
    private static final String STRING_ACCEPT = "accept-language";
    private static final String STRING_X_CSRF_TOKEN = "X-CSRF-Token";
    private static final String STRING_ZHCN = "zh-CN";

    public HttpClientHelp(String proxyHost, int proxyPort, String proxyUsername, String proxyPassword) {
        super(proxyHost, proxyPort, proxyUsername, proxyPassword);
    }

    public static synchronized HttpClientHelp getInstance() {
        HttpConfigurable httpConfigurable = HttpConfigurable.getInstance();
        if (httpConfigurable.USE_HTTP_PROXY) {
            return new HttpClientHelp(httpConfigurable.PROXY_HOST, httpConfigurable.PROXY_PORT, httpConfigurable.getProxyLogin(), httpConfigurable.getPlainProxyPassword());
        }
        return new HttpClientHelp(null, 0, null, null);
    }

    public CloseableHttpResponse doDeleteEntity(String url, Map<String, String> header, RequestConfig requestConfig, HttpEntity httpEntity) throws IOException {
        HttpDeleteEntity httpDelete = new HttpDeleteEntity(url);
        httpDelete.setConfig(requestConfig);
        httpDelete.setEntity(httpEntity);
        if (header != null) {
            for (Map.Entry<String, String> entry : header.entrySet()) {
                httpDelete.setHeader(entry.getKey(), entry.getValue());
            }
        }
        if (this.getCsrfToken() != null) {
            httpDelete.setHeader(STRING_X_CSRF_TOKEN, this.getCsrfToken());
        }
        httpDelete.setHeader(STRING_USER_AGENT, STRING_CHROME);
        httpDelete.setHeader(STRING_ACCEPT, STRING_ZHCN);
        return this.getHttpClient().execute((HttpUriRequest)httpDelete);
    }
}

