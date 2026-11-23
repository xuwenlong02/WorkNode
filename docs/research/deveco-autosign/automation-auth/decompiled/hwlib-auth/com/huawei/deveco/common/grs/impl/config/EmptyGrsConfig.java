/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.impl.config;

import com.huawei.deveco.common.grs.api.config.GrsConfig;
import com.huawei.deveco.common.grs.api.config.SslTrustStrategy;
import com.huawei.deveco.common.grs.impl.config.EmptySslTrustStrategy;

public class EmptyGrsConfig
implements GrsConfig {
    @Override
    public SslTrustStrategy getTrustStrategy() {
        return new EmptySslTrustStrategy();
    }
}

