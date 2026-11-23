/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs;

import com.huawei.deveco.common.country.setting.CountryRegionSetting;
import com.huawei.deveco.common.grs.IdeaGrsFactory;
import com.huawei.deveco.common.grs.api.GrsService;

public class SyncGrsServiceImpl
implements GrsService {
    private final GrsService grsService;

    private SyncGrsServiceImpl(GrsService grsService) {
        this.grsService = grsService;
    }

    public static GrsService getInstance() {
        return GrsServiceImplHolder.GRS_SERVICE;
    }

    @Override
    public String getUrl(String serviceName, String key) {
        return this.getUrl(serviceName, key, CountryRegionSetting.getInstance().getUserCountryRegion());
    }

    @Override
    public String getUrl(String serviceName, String key, String countryCode) {
        return this.grsService.getUrl(serviceName, key, CountryRegionSetting.getInstance().getUserCountryRegion());
    }

    private static class GrsServiceImplHolder {
        static final GrsService GRS_SERVICE = new SyncGrsServiceImpl(IdeaGrsFactory.create(null, false));

        private GrsServiceImplHolder() {
        }
    }
}

