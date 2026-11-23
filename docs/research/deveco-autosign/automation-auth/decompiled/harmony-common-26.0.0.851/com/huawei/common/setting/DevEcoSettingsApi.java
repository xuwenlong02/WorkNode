/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.country.setting.CountryRegionSetting
 *  com.intellij.openapi.application.ApplicationManager
 */
package com.huawei.common.setting;

import com.huawei.common.HarmonyCommonBundle;
import com.huawei.deveco.common.country.setting.CountryRegionSetting;
import com.intellij.openapi.application.ApplicationManager;

public class DevEcoSettingsApi {
    public static DevEcoSettingsApi getInstance() {
        return (DevEcoSettingsApi)ApplicationManager.getApplication().getService(DevEcoSettingsApi.class);
    }

    public Boolean isEnableLocalEmulator() {
        return HarmonyCommonBundle.message("china.country.code", new Object[0]).equals(CountryRegionSetting.getInstance().getUserCountryRegion());
    }
}

