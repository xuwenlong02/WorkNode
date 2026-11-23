/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.api.proxy;

import com.huawei.deveco.common.grs.api.proxy.CommonProxy;
import com.huawei.deveco.common.grs.api.proxy.ProxyInfo;
import java.util.Collections;
import java.util.List;

public class SimpleProxy
implements CommonProxy {
    private final List<ProxyInfo> proxy;

    public SimpleProxy(ProxyInfo proxyInfo) {
        this.proxy = Collections.singletonList(proxyInfo);
    }

    @Override
    public List<ProxyInfo> getProxies(String url) {
        return this.proxy;
    }
}

