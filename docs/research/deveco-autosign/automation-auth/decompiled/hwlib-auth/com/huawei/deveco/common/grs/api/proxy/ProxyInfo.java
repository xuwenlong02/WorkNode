/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.api.proxy;

import com.huawei.deveco.common.grs.api.proxy.AccountCredentials;
import java.net.Proxy;

public interface ProxyInfo {
    public Proxy.Type type();

    public AccountCredentials getCredentials();

    default public Proxy getProxy() {
        return Proxy.NO_PROXY;
    }
}

