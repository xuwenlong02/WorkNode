/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.PathManager
 */
package com.huawei.deveco.common.grs;

import com.huawei.deveco.common.country.setting.CountryRegionSetting;
import com.huawei.deveco.common.grs.AsyncGrs;
import com.huawei.deveco.common.grs.net.IdeaNetClient;
import com.intellij.openapi.application.PathManager;
import java.io.File;

public class GrsServiceImpl
extends AsyncGrs {
    protected GrsServiceImpl(String cachePath) {
        super(cachePath, new IdeaNetClient());
    }

    public static GrsServiceImpl getInstance() {
        return GrsServiceImplHolder.GRS_SERVICE;
    }

    @Override
    public String getUrl(String serviceName, String key) {
        return super.getUrl(serviceName, key, CountryRegionSetting.getInstance().getUserCountryRegion());
    }

    @Override
    public String getUrl(String serviceName, String key, String countryCode) {
        return super.getUrl(serviceName, key, CountryRegionSetting.getInstance().getUserCountryRegion());
    }

    private static class GrsServiceImplHolder {
        static final GrsServiceImpl GRS_SERVICE = new GrsServiceImpl(PathManager.getSystemPath() + File.separator + "caches");

        private GrsServiceImplHolder() {
        }
    }
}

