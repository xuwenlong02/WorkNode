/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs;

import com.huawei.deveco.common.country.setting.CountryRegionSetting;
import com.huawei.deveco.common.grs.AsyncGrs;
import com.huawei.deveco.common.grs.SyncGrs;
import com.huawei.deveco.common.grs.api.GrsService;
import com.huawei.deveco.common.grs.net.IdeaNetClient;

public final class IdeaGrsFactory {
    public static GrsService create(String cachePath, boolean isAsync) {
        if (isAsync) {
            return new WrapperGrs(new AsyncGrs(cachePath, new IdeaNetClient()));
        }
        return new WrapperGrs(new SyncGrs(cachePath, new IdeaNetClient()));
    }

    private static class WrapperGrs
    implements GrsService {
        private final GrsService grsService;

        WrapperGrs(GrsService grsService) {
            this.grsService = grsService;
        }

        @Override
        public String getUrl(String serviceName, String key) {
            return this.grsService.getUrl(serviceName, key, CountryRegionSetting.getInstance().getUserCountryRegion());
        }

        @Override
        public String getUrl(String serviceName, String key, String countryCode) {
            return this.grsService.getUrl(serviceName, key, CountryRegionSetting.getInstance().getUserCountryRegion());
        }
    }
}

