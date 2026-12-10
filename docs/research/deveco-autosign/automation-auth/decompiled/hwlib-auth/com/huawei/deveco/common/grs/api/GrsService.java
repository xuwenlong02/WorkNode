/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.api;

import com.huawei.deveco.common.grs.util.CountryUtil;

public interface GrsService {
    default public String getUrl(String serviceName, String key) {
        return this.getUrl(serviceName, key, CountryUtil.getCountry());
    }

    public String getUrl(String var1, String var2, String var3);
}

