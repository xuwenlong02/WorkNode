/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.api.proxy;

import com.huawei.deveco.common.grs.api.proxy.AccountCredentials;
import com.huawei.deveco.common.grs.api.proxy.ProxyInfo;
import java.net.Proxy;
import java.util.Objects;

public class SimpleProxyInfo
implements ProxyInfo {
    private final Proxy proxy;
    private final AccountCredentials credentials;

    public SimpleProxyInfo(Proxy proxy) {
        this(proxy, null);
    }

    public SimpleProxyInfo(Proxy proxy, AccountCredentials credentials) {
        this.proxy = Objects.requireNonNull(proxy, "proxy cannot be null");
        this.credentials = credentials;
    }

    @Override
    public Proxy.Type type() {
        return this.proxy.type();
    }

    @Override
    public AccountCredentials getCredentials() {
        return this.credentials;
    }

    @Override
    public Proxy getProxy() {
        return this.proxy;
    }
}

