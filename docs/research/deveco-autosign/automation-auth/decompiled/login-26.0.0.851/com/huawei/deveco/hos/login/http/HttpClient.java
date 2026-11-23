/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONObject
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.util.net.HttpConfigurable
 *  com.intellij.util.net.ssl.CertificateManager
 *  org.apache.commons.io.IOUtils
 *  org.apache.http.HttpEntity
 *  org.apache.http.HttpHost
 *  org.apache.http.HttpResponse
 *  org.apache.http.auth.AuthScope
 *  org.apache.http.auth.Credentials
 *  org.apache.http.auth.UsernamePasswordCredentials
 *  org.apache.http.client.CredentialsProvider
 *  org.apache.http.client.config.RequestConfig
 *  org.apache.http.client.config.RequestConfig$Builder
 *  org.apache.http.client.entity.UrlEncodedFormEntity
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.apache.http.client.methods.HttpEntityEnclosingRequestBase
 *  org.apache.http.client.methods.HttpPost
 *  org.apache.http.client.methods.HttpPut
 *  org.apache.http.client.methods.HttpUriRequest
 *  org.apache.http.client.methods.RequestBuilder
 *  org.apache.http.conn.socket.LayeredConnectionSocketFactory
 *  org.apache.http.conn.ssl.SSLConnectionSocketFactory
 *  org.apache.http.entity.ContentType
 *  org.apache.http.entity.StringEntity
 *  org.apache.http.impl.client.BasicCredentialsProvider
 *  org.apache.http.impl.client.CloseableHttpClient
 *  org.apache.http.impl.client.HttpClientBuilder
 *  org.apache.http.impl.client.HttpClients
 *  org.apache.http.message.BasicNameValuePair
 *  org.apache.http.util.EntityUtils
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.hos.login.http;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.http.DefaultX509HostnameVerifier;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.util.net.HttpConfigurable;
import com.intellij.util.net.ssl.CertificateManager;
import java.io.IOException;
import java.io.InputStream;
import java.io.UnsupportedEncodingException;
import java.util.ArrayList;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.Timer;
import java.util.TimerTask;
import javax.net.ssl.HostnameVerifier;
import javax.net.ssl.SSLContext;
import org.apache.commons.io.IOUtils;
import org.apache.http.HttpEntity;
import org.apache.http.HttpHost;
import org.apache.http.HttpResponse;
import org.apache.http.auth.AuthScope;
import org.apache.http.auth.Credentials;
import org.apache.http.auth.UsernamePasswordCredentials;
import org.apache.http.client.CredentialsProvider;
import org.apache.http.client.config.RequestConfig;
import org.apache.http.client.entity.UrlEncodedFormEntity;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.apache.http.client.methods.HttpEntityEnclosingRequestBase;
import org.apache.http.client.methods.HttpPost;
import org.apache.http.client.methods.HttpPut;
import org.apache.http.client.methods.HttpUriRequest;
import org.apache.http.client.methods.RequestBuilder;
import org.apache.http.conn.socket.LayeredConnectionSocketFactory;
import org.apache.http.conn.ssl.SSLConnectionSocketFactory;
import org.apache.http.entity.ContentType;
import org.apache.http.entity.StringEntity;
import org.apache.http.impl.client.BasicCredentialsProvider;
import org.apache.http.impl.client.CloseableHttpClient;
import org.apache.http.impl.client.HttpClientBuilder;
import org.apache.http.impl.client.HttpClients;
import org.apache.http.message.BasicNameValuePair;
import org.apache.http.util.EntityUtils;
import org.jetbrains.annotations.Nullable;

public class HttpClient {
    private static final Logger LOG = Logger.getInstance(HttpClient.class);
    private static final int DEFAULT_TIMEOUT = 20000;
    private static final int HARD_TIMEOUT = 3000;
    private static final String STRING_USER_AGENT = "User-Agent";
    private static final String STRING_CHROME = "Chrome/49.0.2623.75";
    private static final String STRING_ACCEPT = "accept-language";
    private static final String STRING_X_CSRF_TOKEN = "X-CSRF-Token";
    private static final String STRING_ZHCN = "zh-CN";
    private static final String STRING_UTF_8 = "UTF-8";
    private static final boolean HAS_CERTIFICATION_FLAG = true;
    private String csrfToken;
    private CloseableHttpClient httpClient;
    private HttpClientBuilder custom;
    private HttpHost proxy;

    public HttpClient(String proxyHost, int proxyPort, String proxyUsername, String proxyPassword) {
        this.buildHttpClient(proxyHost, proxyPort, proxyUsername, proxyPassword);
    }

    public static synchronized HttpClient getInstance() {
        HttpConfigurable httpConfigurable = HttpConfigurable.getInstance();
        if (httpConfigurable.USE_HTTP_PROXY) {
            return new HttpClient(httpConfigurable.PROXY_HOST, httpConfigurable.PROXY_PORT, httpConfigurable.getProxyLogin(), httpConfigurable.getPlainProxyPassword());
        }
        return new HttpClient(null, 0, null, null);
    }

    public String getCsrfToken() {
        return this.csrfToken;
    }

    public void setCsrfToken(String csrfToken) {
        this.csrfToken = csrfToken;
    }

    private void buildHttpClient(String proxyHost, int proxyPort, String proxyUsername, String proxyPassword) {
        this.custom = HttpClients.custom();
        this.custom.setSSLSocketFactory((LayeredConnectionSocketFactory)this.getSslConnectionSocketFactory());
        if (proxyHost != null) {
            this.proxy = new HttpHost(proxyHost, proxyPort);
        }
        if (this.proxy != null && proxyUsername != null && proxyPassword != null) {
            UsernamePasswordCredentials usernamePasswordCredentials = new UsernamePasswordCredentials(proxyUsername, proxyPassword);
            BasicCredentialsProvider credentialsProvider = new BasicCredentialsProvider();
            credentialsProvider.setCredentials(new AuthScope(this.proxy.getHostName(), this.proxy.getPort()), (Credentials)usernamePasswordCredentials);
            this.custom.setDefaultCredentialsProvider((CredentialsProvider)credentialsProvider);
        }
        this.custom.setSSLSocketFactory((LayeredConnectionSocketFactory)this.getSslConnectionSocketFactory());
        this.custom.setSSLHostnameVerifier((HostnameVerifier)new DefaultX509HostnameVerifier());
        this.httpClient = this.custom.build();
    }

    @Nullable
    public SSLConnectionSocketFactory getSslConnectionSocketFactory() {
        SSLContext sslContext = CertificateManager.getInstance().getSslContext();
        String[] supportedProtocols = IdeProperties.getProperty("ssl.protocals").split(",");
        String[] supportedCipherSuites = IdeProperties.getProperty("https.keyExchangeAlgorithm").split(",");
        return new SSLConnectionSocketFactory(sslContext, supportedProtocols, supportedCipherSuites, SSLConnectionSocketFactory.getDefaultHostnameVerifier());
    }

    public CloseableHttpClient getHttpClient() {
        return this.httpClient;
    }

    public RequestConfig getRequestConfig(boolean shouldRedirect) {
        HttpConfigurable httpConfigurable = HttpConfigurable.getInstance();
        RequestConfig.Builder builder = RequestConfig.custom();
        if (httpConfigurable.USE_HTTP_PROXY) {
            this.proxy = new HttpHost(httpConfigurable.PROXY_HOST, httpConfigurable.PROXY_PORT);
            builder.setProxy(this.proxy);
        }
        return builder.setSocketTimeout(20000).setConnectionRequestTimeout(20000).setConnectTimeout(20000).setCircularRedirectsAllowed(true).setRedirectsEnabled(shouldRedirect).build();
    }

    public RequestConfig getRequestConfig(boolean shouldRedirect, boolean hasProxyFlag) {
        RequestConfig.Builder builder = RequestConfig.custom();
        if (hasProxyFlag) {
            builder.setProxy(this.proxy);
        }
        return builder.setSocketTimeout(20000).setConnectionRequestTimeout(20000).setConnectTimeout(20000).setCircularRedirectsAllowed(true).setRedirectsEnabled(shouldRedirect).build();
    }

    public RequestConfig getRequestConfig(boolean shouldRedirect, String requestUrl) {
        HttpConfigurable httpConfigurable = HttpConfigurable.getInstance();
        RequestConfig.Builder builder = RequestConfig.custom();
        boolean isMatchFlag = httpConfigurable.isHttpProxyEnabledForUrl(requestUrl);
        if (isMatchFlag) {
            this.proxy = new HttpHost(httpConfigurable.PROXY_HOST, httpConfigurable.PROXY_PORT);
            builder.setProxy(this.proxy);
        }
        return builder.setSocketTimeout(20000).setConnectionRequestTimeout(20000).setConnectTimeout(20000).setCircularRedirectsAllowed(true).setRedirectsEnabled(shouldRedirect).build();
    }

    public Optional<CloseableHttpResponse> doGet(String url, Map<String, String> header, Map<String, String> param, RequestConfig requestConfig) {
        Set<Map.Entry<String, String>> entries;
        RequestBuilder requestBuilder = this.getRequestBuilder(url, requestConfig);
        if (header != null) {
            entries = header.entrySet();
            for (Map.Entry<String, String> entry : entries) {
                requestBuilder.setHeader(entry.getKey(), entry.getValue());
            }
        }
        if (param != null) {
            entries = param.entrySet();
            for (Map.Entry<String, String> entry : entries) {
                requestBuilder.addParameter(entry.getKey(), entry.getValue());
            }
        }
        try {
            return Optional.ofNullable(this.httpClient.execute(requestBuilder.build()));
        }
        catch (IOException e) {
            LOG.info("do get request error.");
            return Optional.empty();
        }
    }

    public CloseableHttpResponse doGetEntity(String url, Map<String, String> header, RequestConfig requestConfig, HttpEntity httpEntity) throws IOException {
        RequestBuilder requestBuilder = RequestBuilder.get().setConfig(requestConfig).addHeader(STRING_USER_AGENT, STRING_CHROME).addHeader(STRING_ACCEPT, STRING_ZHCN).addHeader("Accept-Encoding", "gzip, deflate").setUri(url);
        if (header != null) {
            for (Map.Entry<String, String> entry : header.entrySet()) {
                requestBuilder.setHeader(entry.getKey(), entry.getValue());
            }
        }
        if (httpEntity != null) {
            requestBuilder.setEntity(httpEntity);
        }
        return this.httpClient.execute(requestBuilder.build());
    }

    private RequestBuilder getRequestBuilder(String url, RequestConfig requestConfig) {
        return RequestBuilder.get().setConfig(requestConfig).addHeader(STRING_USER_AGENT, STRING_CHROME).addHeader(STRING_ACCEPT, STRING_ZHCN).addHeader("Accept-Encoding", "identity").setUri(url);
    }

    public CloseableHttpResponse doPost(String url, Map<String, String> header, JSONObject params, RequestConfig requestConfig, String contentType) throws IOException {
        String paramsStr = params.toString();
        StringEntity entity = new StringEntity(paramsStr, STRING_UTF_8);
        if (contentType != null) {
            entity.setContentType(contentType);
        }
        return this.doPostEntity(url, header, requestConfig, (HttpEntity)entity);
    }

    public CloseableHttpResponse doPost(String url, Map<String, String> header, JSONArray params, RequestConfig requestConfig, String contentType) throws IOException {
        String paramsStr = params.toString();
        StringEntity entity = new StringEntity(paramsStr, STRING_UTF_8);
        if (contentType != null) {
            entity.setContentType(contentType);
        }
        return this.doPostEntity(url, header, requestConfig, (HttpEntity)entity);
    }

    public CloseableHttpResponse doPost(String url, Map<String, String> header, Map<String, Object> param, RequestConfig requestConfig) throws IOException {
        HttpPost httpPost = new HttpPost(url);
        httpPost.setConfig(requestConfig);
        this.setMethodParams(param, (HttpEntityEnclosingRequestBase)httpPost);
        this.setHpptHeader(header, httpPost);
        httpPost.setHeader(STRING_USER_AGENT, STRING_CHROME);
        httpPost.setHeader(STRING_ACCEPT, STRING_ZHCN);
        HardTimeOutTask task = new HardTimeOutTask(httpPost);
        new Timer(true).schedule((TimerTask)task, 3000L);
        return this.httpClient.execute((HttpUriRequest)httpPost);
    }

    private void setMethodParams(Map<String, Object> param, HttpEntityEnclosingRequestBase httpEntityEnclosingRequestBase) throws UnsupportedEncodingException {
        if (param != null) {
            ArrayList<BasicNameValuePair> nameValuePairs = new ArrayList<BasicNameValuePair>();
            for (Map.Entry<String, Object> entry : param.entrySet()) {
                nameValuePairs.add(new BasicNameValuePair(entry.getKey(), String.valueOf(entry.getValue())));
            }
            httpEntityEnclosingRequestBase.setEntity((HttpEntity)new UrlEncodedFormEntity(nameValuePairs, STRING_UTF_8));
        }
    }

    public CloseableHttpResponse doPostEntity(String url, Map<String, String> header, RequestConfig requestConfig, HttpEntity httpEntity) throws IOException {
        HttpPost httpPost = new HttpPost(url);
        httpPost.setConfig(requestConfig);
        httpPost.setEntity(httpEntity);
        this.setHpptHeader(header, httpPost);
        httpPost.setHeader(STRING_USER_AGENT, STRING_CHROME);
        httpPost.setHeader(STRING_ACCEPT, STRING_ZHCN);
        return this.httpClient.execute((HttpUriRequest)httpPost);
    }

    public String getString(HttpResponse response) {
        HttpEntity entity = response.getEntity();
        String context = "";
        try (InputStream in = entity.getContent();){
            context = IOUtils.toString((InputStream)in, (String)STRING_UTF_8);
            EntityUtils.consume((HttpEntity)entity);
        }
        catch (IOException e) {
            LOG.error("get response content error");
        }
        return context;
    }

    public CloseableHttpResponse doPut(String url, Map<String, String> header, String json, RequestConfig requestConfig) throws IOException {
        HttpPut httpPut = new HttpPut(url);
        httpPut.setConfig(requestConfig);
        httpPut.addHeader("Content-Type", "application/json; charset=utf-8");
        StringEntity stringEntity = new StringEntity(json, ContentType.APPLICATION_JSON);
        stringEntity.setContentEncoding(STRING_UTF_8);
        httpPut.setEntity((HttpEntity)stringEntity);
        if (header != null) {
            for (Map.Entry<String, String> entry : header.entrySet()) {
                httpPut.setHeader(entry.getKey(), entry.getValue());
            }
        }
        if (this.csrfToken != null) {
            httpPut.setHeader(STRING_X_CSRF_TOKEN, this.csrfToken);
        }
        httpPut.setHeader(STRING_USER_AGENT, STRING_CHROME);
        httpPut.setHeader(STRING_ACCEPT, STRING_ZHCN);
        return this.httpClient.execute((HttpUriRequest)httpPut);
    }

    private void setHpptHeader(Map<String, String> header, HttpPost httpPost) {
        if (header != null) {
            for (Map.Entry<String, String> entry : header.entrySet()) {
                httpPost.setHeader(entry.getKey(), entry.getValue());
            }
        }
        if (this.csrfToken != null) {
            httpPost.setHeader(STRING_X_CSRF_TOKEN, this.csrfToken);
        }
    }

    private static class HardTimeOutTask
    extends TimerTask {
        private final HttpPost httpPost;

        public HardTimeOutTask(HttpPost httpPost) {
            this.httpPost = httpPost;
        }

        @Override
        public void run() {
            if (this.httpPost != null) {
                this.httpPost.abort();
            }
        }
    }
}

