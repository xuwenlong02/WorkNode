/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.hc.client5.http.config.RequestConfig
 *  org.apache.hc.client5.http.impl.classic.CloseableHttpClient
 *  org.apache.hc.client5.http.impl.classic.HttpClients
 *  org.apache.hc.client5.http.impl.io.PoolingHttpClientConnectionManager
 *  org.apache.hc.client5.http.impl.io.PoolingHttpClientConnectionManagerBuilder
 *  org.apache.hc.client5.http.impl.routing.SystemDefaultRoutePlanner
 *  org.apache.hc.client5.http.io.HttpClientConnectionManager
 *  org.apache.hc.client5.http.routing.HttpRoutePlanner
 *  org.apache.hc.client5.http.socket.LayeredConnectionSocketFactory
 *  org.apache.hc.client5.http.ssl.SSLConnectionSocketFactoryBuilder
 *  org.apache.hc.core5.http.io.SocketConfig
 *  org.apache.hc.core5.http.ssl.TLS
 *  org.apache.hc.core5.pool.PoolConcurrencyPolicy
 *  org.apache.hc.core5.pool.PoolReusePolicy
 *  org.apache.hc.core5.ssl.SSLContexts
 *  org.apache.hc.core5.util.TimeValue
 *  org.apache.hc.core5.util.Timeout
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.common.grs.net;

import com.huawei.deveco.common.grs.api.config.SslTrustStrategy;
import com.huawei.deveco.common.grs.net.TrustStoreMaterial;
import java.io.IOException;
import java.io.InputStream;
import java.net.ProxySelector;
import java.security.KeyManagementException;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.security.NoSuchAlgorithmException;
import java.security.cert.CertificateException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import javax.net.ssl.SSLContext;
import org.apache.hc.client5.http.config.RequestConfig;
import org.apache.hc.client5.http.impl.classic.CloseableHttpClient;
import org.apache.hc.client5.http.impl.classic.HttpClients;
import org.apache.hc.client5.http.impl.io.PoolingHttpClientConnectionManager;
import org.apache.hc.client5.http.impl.io.PoolingHttpClientConnectionManagerBuilder;
import org.apache.hc.client5.http.impl.routing.SystemDefaultRoutePlanner;
import org.apache.hc.client5.http.io.HttpClientConnectionManager;
import org.apache.hc.client5.http.routing.HttpRoutePlanner;
import org.apache.hc.client5.http.socket.LayeredConnectionSocketFactory;
import org.apache.hc.client5.http.ssl.SSLConnectionSocketFactoryBuilder;
import org.apache.hc.core5.http.io.SocketConfig;
import org.apache.hc.core5.http.ssl.TLS;
import org.apache.hc.core5.pool.PoolConcurrencyPolicy;
import org.apache.hc.core5.pool.PoolReusePolicy;
import org.apache.hc.core5.ssl.SSLContexts;
import org.apache.hc.core5.util.TimeValue;
import org.apache.hc.core5.util.Timeout;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

class GrsHttpClient {
    private static final Logger LOGGER = LoggerFactory.getLogger(GrsHttpClient.class);
    private static final int MAX_TOTAL_CONNECTIONS = 20;
    private static final Timeout TIME_OUT = Timeout.ofSeconds((long)10L);
    private static final TLS[] TLS_VERSIONS = new TLS[]{TLS.V_1_3, TLS.V_1_2};
    private static final List<String> SECURITY_SUITS = Arrays.asList("TLS_DHE_RSA_WITH_AES_128_GCM_SHA256", "TLS_DHE_RSA_WITH_AES_256_GCM_SHA384", "TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256", "TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384", "TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256", "TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384", "TLS_ECDHE_RSA_WITH_CHACHA20_POLY1305_SHA256", "TLS_ECDHE_ECDSA_WITH_CHACHA20_POLY1305_SHA256", "TLS_AES_128_GCM_SHA256", "TLS_AES_256_GCM_SHA384", "TLS_CHACHA20_POLY1305_SHA256");
    private CloseableHttpClient httpclient;
    private final ThreadLocal<SslTrustStrategy> trustStrategyThreadLocal = new ThreadLocal();

    private GrsHttpClient() {
        this.initHttpClient();
    }

    public static GrsHttpClient getInstance() {
        return GrsHttpClientHolder.INSTANCE;
    }

    public CloseableHttpClient getClient() {
        return this.httpclient;
    }

    private void initHttpClient() {
        PoolingHttpClientConnectionManager connectionManager = PoolingHttpClientConnectionManagerBuilder.create().setSSLSocketFactory((LayeredConnectionSocketFactory)SSLConnectionSocketFactoryBuilder.create().setSslContext(this.loadContext()).setTlsVersions(TLS_VERSIONS).setCiphers(this.getSupportedSecuritySuits()).build()).setDefaultSocketConfig(SocketConfig.custom().setSoTimeout(TIME_OUT).build()).setPoolConcurrencyPolicy(PoolConcurrencyPolicy.STRICT).setConnPoolPolicy(PoolReusePolicy.LIFO).setConnectionTimeToLive(TimeValue.ofMinutes((long)1L)).build();
        RequestConfig requestConfig = RequestConfig.custom().setConnectTimeout(TIME_OUT).setResponseTimeout(TIME_OUT).build();
        connectionManager.setMaxTotal(20);
        connectionManager.setDefaultMaxPerRoute(20);
        this.httpclient = HttpClients.custom().setConnectionManager((HttpClientConnectionManager)connectionManager).setDefaultRequestConfig(requestConfig).setRoutePlanner((HttpRoutePlanner)new SystemDefaultRoutePlanner(ProxySelector.getDefault())).build();
    }

    private String[] getSupportedSecuritySuits() {
        ArrayList<String> supportedSecuritySuits = new ArrayList<String>();
        try {
            String[] supportedCipherSuites;
            for (String suit : supportedCipherSuites = SSLContext.getDefault().getSupportedSSLParameters().getCipherSuites()) {
                if (!SECURITY_SUITS.contains(suit)) continue;
                supportedSecuritySuits.add(suit);
            }
        }
        catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
        return supportedSecuritySuits.toArray(new String[0]);
    }

    private SSLContext loadContext() {
        SSLContext sSLContext;
        block8: {
            InputStream keyStoreInputStream = this.getClass().getClassLoader().getResourceAsStream("x.store");
            try {
                KeyStore trustStore = KeyStore.getInstance(KeyStore.getDefaultType());
                trustStore.load(keyStoreInputStream, new TrustStoreMaterial().loadKey());
                sSLContext = SSLContexts.custom().loadTrustMaterial(trustStore, (chains, authType) -> {
                    SslTrustStrategy trustStrategy = this.getCurrentTrustStrategy();
                    if (trustStrategy != null) {
                        return trustStrategy.isTrusted(chains, authType);
                    }
                    return false;
                }).build();
                if (keyStoreInputStream == null) break block8;
            }
            catch (Throwable throwable) {
                try {
                    if (keyStoreInputStream != null) {
                        try {
                            keyStoreInputStream.close();
                        }
                        catch (Throwable throwable2) {
                            throwable.addSuppressed(throwable2);
                        }
                    }
                    throw throwable;
                }
                catch (IOException | IllegalStateException | KeyManagementException | KeyStoreException | NoSuchAlgorithmException | CertificateException e) {
                    LOGGER.error("Load sslContext error:{}", (Object)e.getMessage());
                    throw new IllegalStateException(e);
                }
            }
            keyStoreInputStream.close();
        }
        return sSLContext;
    }

    public void setTrustStrategy(SslTrustStrategy strategy) {
        this.trustStrategyThreadLocal.set(strategy);
    }

    public void removeTrustStrategy() {
        this.trustStrategyThreadLocal.remove();
    }

    SslTrustStrategy getCurrentTrustStrategy() {
        return this.trustStrategyThreadLocal.get();
    }

    private static class GrsHttpClientHolder {
        public static final GrsHttpClient INSTANCE = new GrsHttpClient();

        private GrsHttpClientHolder() {
        }
    }
}

