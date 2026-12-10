/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.util.io.HttpRequests
 *  com.intellij.util.io.RequestBuilder
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.common.grs.net;

import com.huawei.deveco.common.grs.net.HttpResult;
import com.huawei.deveco.common.grs.net.NetClient;
import com.huawei.deveco.common.grs.util.StringUtil;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.util.io.HttpRequests;
import com.intellij.util.io.RequestBuilder;
import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.URLConnection;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import org.jetbrains.annotations.Nullable;

public class IdeaNetClient
implements NetClient {
    private static final Logger LOGGER = Logger.getInstance(IdeaNetClient.class);
    private static final int CONNECT_TIMEOUT = 5000;
    private static final int READ_TIMEOUT = 20000;
    private static final long MAX_RESPONSE_BYTES = 0xA00000L;

    @Override
    public HttpResult get(String url, Map<String, String> headers) {
        RequestBuilder requestBuilder = HttpRequests.request((String)url).tuner(connection -> this.configHeader(connection, headers));
        requestBuilder = this.setTimeOut(requestBuilder);
        return this.getData(requestBuilder, url);
    }

    private RequestBuilder setTimeOut(RequestBuilder requestBuilder) {
        return requestBuilder.connectTimeout(5000).readTimeout(20000);
    }

    private HttpResult getData(RequestBuilder requestBuilder, String url) {
        return this.getData(requestBuilder, url, null);
    }

    private HttpResult getData(RequestBuilder requestBuilder, String url, String parameterJson) {
        try {
            return this.getHttpResult(requestBuilder, url, parameterJson);
        }
        catch (IOException | IllegalStateException e) {
            LOGGER.warn("Failed to fetch grs. " + e.getMessage());
            return null;
        }
    }

    private HttpResult getHttpResult(RequestBuilder requestBuilder, String url, @Nullable String parameterJson) throws IOException {
        return (HttpResult)requestBuilder.connect(requestPost -> {
            HttpURLConnection httpConnection;
            int statusCode;
            URLConnection connection = requestPost.getConnection();
            if (!(connection instanceof HttpURLConnection)) {
                return null;
            }
            if (!StringUtil.isEmpty(parameterJson)) {
                connection.setDoOutput(true);
                requestPost.write(parameterJson);
            }
            if ((statusCode = (httpConnection = (HttpURLConnection)connection).getResponseCode()) >= 400) {
                throw new IllegalStateException(String.format(Locale.ENGLISH, "Failed to request url %s, status is %d", url, statusCode));
            }
            long contentLength = httpConnection.getContentLengthLong();
            if (contentLength > 0xA00000L) {
                throw new IllegalStateException(String.format(Locale.ENGLISH, "Response too large for url %s, content-length: %d", url, contentLength));
            }
            HttpResult httpResult = new HttpResult();
            httpResult.setStatusCode(statusCode);
            httpResult.setResult(requestPost.readString());
            HashMap<String, String> postResultHeaders = new HashMap<String, String>();
            for (Map.Entry<String, List<String>> entry : httpConnection.getHeaderFields().entrySet()) {
                postResultHeaders.put(entry.getKey(), httpConnection.getHeaderField(entry.getKey()));
            }
            httpResult.setHeaders(postResultHeaders);
            return httpResult;
        });
    }

    @Override
    public HttpResult post(String url, Map<String, String> headers) {
        return this.post(url, headers, null);
    }

    public HttpResult post(String url, Map<String, String> headers, String parameterJson) {
        RequestBuilder requestBuilder = HttpRequests.post((String)url, (String)"application/json; charset=utf-8").productNameAsUserAgent().tuner(connection -> this.configHeader(connection, headers));
        requestBuilder = this.setTimeOut(requestBuilder);
        return this.getData(requestBuilder, url, parameterJson);
    }

    private void configHeader(URLConnection connection, Map<String, String> headers) {
        if (headers != null) {
            for (Map.Entry<String, String> entry : headers.entrySet()) {
                connection.setRequestProperty(entry.getKey(), entry.getValue());
            }
        }
    }
}

