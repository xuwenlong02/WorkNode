/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.util.IOUtils
 *  org.apache.hc.client5.http.auth.AuthScope
 *  org.apache.hc.client5.http.auth.Credentials
 *  org.apache.hc.client5.http.auth.CredentialsProvider
 *  org.apache.hc.client5.http.auth.NTCredentials
 *  org.apache.hc.client5.http.auth.UsernamePasswordCredentials
 *  org.apache.hc.client5.http.classic.methods.HttpGet
 *  org.apache.hc.client5.http.classic.methods.HttpPost
 *  org.apache.hc.client5.http.classic.methods.HttpUriRequest
 *  org.apache.hc.client5.http.classic.methods.HttpUriRequestBase
 *  org.apache.hc.client5.http.config.RequestConfig
 *  org.apache.hc.client5.http.impl.auth.BasicCredentialsProvider
 *  org.apache.hc.client5.http.impl.classic.CloseableHttpClient
 *  org.apache.hc.client5.http.impl.classic.CloseableHttpResponse
 *  org.apache.hc.client5.http.protocol.HttpClientContext
 *  org.apache.hc.core5.http.ClassicHttpRequest
 *  org.apache.hc.core5.http.Header
 *  org.apache.hc.core5.http.HttpEntity
 *  org.apache.hc.core5.http.HttpHost
 *  org.apache.hc.core5.http.io.entity.EntityUtils
 *  org.apache.hc.core5.http.protocol.HttpContext
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.common.grs.net;

import com.alibaba.fastjson2.util.IOUtils;
import com.huawei.deveco.common.grs.api.config.SslTrustStrategy;
import com.huawei.deveco.common.grs.api.proxy.AccountCredentials;
import com.huawei.deveco.common.grs.api.proxy.CommonProxy;
import com.huawei.deveco.common.grs.api.proxy.ProxyInfo;
import com.huawei.deveco.common.grs.impl.config.EmptySslTrustStrategy;
import com.huawei.deveco.common.grs.net.GrsHttpClient;
import com.huawei.deveco.common.grs.net.HttpResult;
import com.huawei.deveco.common.grs.net.NetClient;
import java.io.Closeable;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.Proxy;
import java.net.SocketAddress;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import org.apache.hc.client5.http.auth.AuthScope;
import org.apache.hc.client5.http.auth.Credentials;
import org.apache.hc.client5.http.auth.CredentialsProvider;
import org.apache.hc.client5.http.auth.NTCredentials;
import org.apache.hc.client5.http.auth.UsernamePasswordCredentials;
import org.apache.hc.client5.http.classic.methods.HttpGet;
import org.apache.hc.client5.http.classic.methods.HttpPost;
import org.apache.hc.client5.http.classic.methods.HttpUriRequest;
import org.apache.hc.client5.http.classic.methods.HttpUriRequestBase;
import org.apache.hc.client5.http.config.RequestConfig;
import org.apache.hc.client5.http.impl.auth.BasicCredentialsProvider;
import org.apache.hc.client5.http.impl.classic.CloseableHttpClient;
import org.apache.hc.client5.http.impl.classic.CloseableHttpResponse;
import org.apache.hc.client5.http.protocol.HttpClientContext;
import org.apache.hc.core5.http.ClassicHttpRequest;
import org.apache.hc.core5.http.Header;
import org.apache.hc.core5.http.HttpEntity;
import org.apache.hc.core5.http.HttpHost;
import org.apache.hc.core5.http.io.entity.EntityUtils;
import org.apache.hc.core5.http.protocol.HttpContext;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class CommonNetClient
implements NetClient {
    private static final Logger LOGGER = LoggerFactory.getLogger(CommonNetClient.class);
    private final CommonProxy commonProxy;
    private final SslTrustStrategy trustStrategy;

    public CommonNetClient(CommonProxy commonProxy) {
        this(commonProxy, new EmptySslTrustStrategy());
    }

    public CommonNetClient(CommonProxy commonProxy, SslTrustStrategy trustStrategy) {
        this.commonProxy = commonProxy;
        this.trustStrategy = trustStrategy;
    }

    @Override
    public HttpResult get(String url, Map<String, String> headers) {
        HttpGet httpGet = new HttpGet(url);
        this.configHeader((HttpUriRequestBase)httpGet, headers);
        return this.request(url, (HttpUriRequestBase)httpGet);
    }

    @Override
    public HttpResult post(String url, Map<String, String> headers) {
        HttpPost httpPost = new HttpPost(url);
        this.configHeader((HttpUriRequestBase)httpPost, headers);
        return this.request(url, (HttpUriRequestBase)httpPost);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Could not resolve type clashes
     * Loose catch block
     */
    private HttpResult request(String url, HttpUriRequestBase requestBase) {
        Object object;
        CloseableHttpResponse closeableHttpResponse;
        HttpEntity entity;
        block19: {
            entity = null;
            closeableHttpResponse = this.requestHelper(url, requestBase);
            HttpResult httpResult2 = new HttpResult();
            httpResult2.setStatusCode(closeableHttpResponse.getCode());
            entity = closeableHttpResponse.getEntity();
            if (entity == null) {
                httpResult2.setResult("");
            } else {
                httpResult2.setResult(EntityUtils.toString((HttpEntity)entity));
            }
            Header[] responseHeaders = closeableHttpResponse.getHeaders();
            HashMap<String, String> resultHeaders = new HashMap<String, String>();
            for (Header header : responseHeaders) {
                resultHeaders.put(header.getName(), header.getValue());
            }
            httpResult2.setHeaders(resultHeaders);
            object = httpResult2;
            if (closeableHttpResponse == null) break block19;
            closeableHttpResponse.close();
        }
        try {
            EntityUtils.consume((HttpEntity)entity);
        }
        catch (IOException e) {
            LOGGER.warn("Consume entity failed, error is ", (Throwable)e);
        }
        return object;
        {
            catch (Throwable throwable) {
                try {
                    try {
                        if (closeableHttpResponse != null) {
                            try {
                                closeableHttpResponse.close();
                            }
                            catch (Throwable throwable2) {
                                throwable.addSuppressed(throwable2);
                            }
                        }
                        throw throwable;
                    }
                    catch (Exception e) {
                        LOGGER.warn(String.format(Locale.ROOT, "Failed to get grs result, error is %s", e.getMessage()));
                        try {
                            EntityUtils.consume((HttpEntity)entity);
                        }
                        catch (IOException e2) {
                            LOGGER.warn("Consume entity failed, error is ", (Throwable)e2);
                        }
                    }
                }
                catch (Throwable throwable3) {
                    try {
                        EntityUtils.consume(entity);
                    }
                    catch (IOException e) {
                        LOGGER.warn("Consume entity failed, error is ", (Throwable)e);
                    }
                    throw throwable3;
                }
            }
        }
        return null;
    }

    private CloseableHttpResponse requestHelper(String url, HttpUriRequestBase requestBase) throws Exception {
        List<ProxyInfo> proxyInfoList;
        if (this.commonProxy != null && (proxyInfoList = this.commonProxy.getProxies(url)) != null && !proxyInfoList.isEmpty()) {
            return this.requestViaProxy(url, requestBase, proxyInfoList);
        }
        CloseableHttpResponse closeableHttpResponse = this.directExecute(requestBase);
        int statusCode = closeableHttpResponse.getCode();
        if (statusCode >= 400) {
            IOUtils.close((Closeable)closeableHttpResponse);
            throw new IllegalStateException(String.format(Locale.ENGLISH, "Failed to request url %s, status is %d", url, statusCode));
        }
        return closeableHttpResponse;
    }

    private CloseableHttpResponse requestViaProxy(String url, HttpUriRequestBase requestBase, List<ProxyInfo> proxyInfoList) throws Exception {
        CloseableHttpResponse closeableHttpResponse = null;
        Exception exception = null;
        for (ProxyInfo proxyInfo : proxyInfoList) {
            try {
                closeableHttpResponse = this.execute(requestBase, proxyInfo);
                int statusCode = closeableHttpResponse.getCode();
                if (statusCode >= 400) {
                    throw new IllegalStateException(String.format(Locale.ENGLISH, "Failed to request url %s, status is %d", url, statusCode));
                }
                break;
            }
            catch (IOException | IllegalStateException except) {
                if (closeableHttpResponse != null) {
                    IOUtils.close((Closeable)closeableHttpResponse);
                    closeableHttpResponse = null;
                }
                exception = except;
            }
        }
        if (closeableHttpResponse == null && exception != null) {
            throw exception;
        }
        return closeableHttpResponse;
    }

    private CloseableHttpResponse execute(HttpUriRequestBase requestBase, ProxyInfo proxyInfo) throws IOException {
        if (proxyInfo.type() == Proxy.Type.DIRECT) {
            return this.directExecute(requestBase);
        }
        if (proxyInfo.type() == Proxy.Type.HTTP) {
            return this.executeViaHttpProxy(requestBase, proxyInfo);
        }
        return this.executeViaSocksProxy(requestBase, proxyInfo);
    }

    private CloseableHttpResponse directExecute(HttpUriRequestBase requestBase) throws IOException {
        return this.executeHelper((HttpUriRequest)requestBase, null);
    }

    private CloseableHttpResponse executeViaHttpProxy(HttpUriRequestBase requestBase, ProxyInfo proxyInfo) throws IOException {
        SocketAddress socketAddress = proxyInfo.getProxy().address();
        if (!(socketAddress instanceof InetSocketAddress)) {
            throw new IOException("socketAddress is invalid:" + socketAddress.getClass().getName());
        }
        InetSocketAddress inetSocketAddress = (InetSocketAddress)socketAddress;
        HttpHost httpProxy = new HttpHost(inetSocketAddress.getHostString(), inetSocketAddress.getPort());
        RequestConfig config = RequestConfig.custom().setProxy(httpProxy).build();
        requestBase.setConfig(config);
        HttpClientContext clientContext = HttpClientContext.create();
        CommonNetClient.installCredentialsProvider(clientContext, proxyInfo);
        return this.executeHelper((HttpUriRequest)requestBase, clientContext);
    }

    private CloseableHttpResponse executeViaSocksProxy(HttpUriRequestBase requestBase, ProxyInfo proxyInfo) throws IOException {
        HttpClientContext clientContext = HttpClientContext.create();
        clientContext.setAttribute("socks.address", (Object)proxyInfo.getProxy().address());
        CommonNetClient.installCredentialsProvider(clientContext, proxyInfo);
        return this.executeHelper((HttpUriRequest)requestBase, clientContext);
    }

    private static void installCredentialsProvider(HttpClientContext context, ProxyInfo proxyInfo) {
        AccountCredentials credentials = proxyInfo.getCredentials();
        if (credentials == null || credentials.getUsername() == null) {
            return;
        }
        if (!(proxyInfo.getProxy().address() instanceof InetSocketAddress)) {
            return;
        }
        InetSocketAddress inetSocketAddress = (InetSocketAddress)proxyInfo.getProxy().address();
        BasicCredentialsProvider provider = new BasicCredentialsProvider();
        provider.setCredentials(new AuthScope(null, inetSocketAddress.getHostString(), inetSocketAddress.getPort(), null, "NTLM"), (Credentials)new NTCredentials(credentials.getUsername(), credentials.getPassword(), null, null));
        provider.setCredentials(new AuthScope(inetSocketAddress.getHostString(), inetSocketAddress.getPort()), (Credentials)new UsernamePasswordCredentials(credentials.getUsername(), credentials.getPassword()));
        context.setCredentialsProvider((CredentialsProvider)provider);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private CloseableHttpResponse executeHelper(HttpUriRequest request, HttpClientContext context) throws IOException {
        try {
            GrsHttpClient.getInstance().setTrustStrategy(this.trustStrategy);
            CloseableHttpClient httpClient = GrsHttpClient.getInstance().getClient();
            if (context == null) {
                CloseableHttpResponse closeableHttpResponse = httpClient.execute((ClassicHttpRequest)request);
                return closeableHttpResponse;
            }
            CloseableHttpResponse closeableHttpResponse = httpClient.execute((ClassicHttpRequest)request, (HttpContext)context);
            return closeableHttpResponse;
        }
        finally {
            GrsHttpClient.getInstance().removeTrustStrategy();
        }
    }

    private void configHeader(HttpUriRequestBase httpRequestBase, Map<String, String> headers) {
        if (headers != null) {
            for (Map.Entry<String, String> entry : headers.entrySet()) {
                httpRequestBase.setHeader(entry.getKey(), (Object)entry.getValue());
            }
        }
    }
}

