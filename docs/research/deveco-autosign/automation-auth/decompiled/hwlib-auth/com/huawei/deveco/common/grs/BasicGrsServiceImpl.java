/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs;

import com.huawei.deveco.common.grs.AsyncGrs;
import com.huawei.deveco.common.grs.api.GrsService;
import com.huawei.deveco.common.grs.api.proxy.SimpleProxy;
import com.huawei.deveco.common.grs.api.proxy.SimpleProxyInfo;
import com.huawei.deveco.common.grs.net.CommonNetClient;
import java.net.Proxy;

public class BasicGrsServiceImpl
extends AsyncGrs {
    private BasicGrsServiceImpl() {
        super(null, new CommonNetClient(new SimpleProxy(new SimpleProxyInfo(Proxy.NO_PROXY))));
    }

    public static GrsService getInstance() {
        return BasicGrsServiceImplHolder.GRS_SERVICE;
    }

    private static class BasicGrsServiceImplHolder {
        static final BasicGrsServiceImpl GRS_SERVICE = new BasicGrsServiceImpl();

        private BasicGrsServiceImplHolder() {
        }
    }
}

