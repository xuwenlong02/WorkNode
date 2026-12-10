/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs;

import com.huawei.deveco.common.grs.AsyncGrs;
import com.huawei.deveco.common.grs.SyncGrs;
import com.huawei.deveco.common.grs.api.GrsService;
import com.huawei.deveco.common.grs.api.config.GrsConfig;
import com.huawei.deveco.common.grs.api.proxy.CommonProxy;
import com.huawei.deveco.common.grs.api.proxy.SimpleProxy;
import com.huawei.deveco.common.grs.api.proxy.SimpleProxyInfo;
import com.huawei.deveco.common.grs.impl.config.EmptyGrsConfig;
import com.huawei.deveco.common.grs.net.CommonNetClient;
import java.net.Proxy;

public final class SimpleGrsFactory {
    public static GrsService create(String cachePath, CommonProxy commonProxy, boolean isAsync) {
        return SimpleGrsFactory.create(cachePath, commonProxy, isAsync, new EmptyGrsConfig());
    }

    public static GrsService create(String cachePath, CommonProxy commonProxy, boolean isAsync, GrsConfig grsConfig) {
        if (isAsync) {
            return new AsyncGrs(cachePath, SimpleGrsFactory.buildNetClient(commonProxy, grsConfig));
        }
        return new SyncGrs(cachePath, SimpleGrsFactory.buildNetClient(commonProxy, grsConfig));
    }

    private static CommonNetClient buildNetClient(CommonProxy commonProxy, GrsConfig grsConfig) {
        GrsConfig grsConfigCopy = new EmptyGrsConfig();
        if (grsConfig != null) {
            grsConfigCopy = grsConfig;
        }
        if (commonProxy != null) {
            return new CommonNetClient(commonProxy, grsConfigCopy.getTrustStrategy());
        }
        return new CommonNetClient(new SimpleProxy(new SimpleProxyInfo(Proxy.NO_PROXY)), grsConfigCopy.getTrustStrategy());
    }
}

