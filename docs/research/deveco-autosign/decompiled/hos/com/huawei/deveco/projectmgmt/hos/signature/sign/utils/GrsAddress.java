/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.country.setting.CountryRegionSetting
 *  com.huawei.deveco.common.grs.IdeaGrsFactory
 *  com.huawei.deveco.common.grs.api.GrsService
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import com.huawei.deveco.common.country.setting.CountryRegionSetting;
import com.huawei.deveco.common.grs.IdeaGrsFactory;
import com.huawei.deveco.common.grs.api.GrsService;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import java.io.File;
import java.util.Locale;
import org.apache.commons.lang3.StringUtils;

public enum GrsAddress {
    SPACE_CLOUD(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_AGC_SIGN, ""),
    KEY_SPACE_INTRODUCE(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_SPACE_INTRODUCE, ""),
    AGC_CLOUDGW(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_AGC_CLOUDGW, ""),
    AGC_DEVELOPER(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_AGC_DEVELOPER, ""),
    AGC_UPS(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_AGC_UPS, "");

    private static final Logger LOGGER;
    private final GrsServiceName grsServiceName;
    private final GrsServiceKey grsServiceKey;
    private final String description;

    private GrsAddress(GrsServiceName grsServiceName, GrsServiceKey grsServiceKey, String description) {
        this.grsServiceName = grsServiceName;
        this.grsServiceKey = grsServiceKey;
        this.description = description;
    }

    private String getGrsAddressByCountryCode(String countryCode) {
        GrsService grsService = IdeaGrsFactory.create((String)(PathManager.getSystemPath() + File.separator + "caches"), (boolean)false);
        LOGGER.info(String.format(Locale.ENGLISH, "request grsServiceName: %s", this.grsServiceName.getGrsServiceName()));
        String grsServiceUrl = grsService.getUrl(this.grsServiceName.getGrsServiceName(), this.grsServiceKey.getGrsServiceKey(), countryCode);
        if (!StringUtils.isEmpty((CharSequence)grsServiceUrl)) {
            LOGGER.info(String.format(Locale.ENGLISH, "post success, get grsURl: %s", grsServiceUrl));
            return grsServiceUrl;
        }
        return "";
    }

    public String getGrsAddress() {
        String userSettingCountryRegion = CountryRegionSetting.getInstance().getUserCountryRegion();
        return this.getGrsAddressByCountryCode(userSettingCountryRegion);
    }

    static {
        LOGGER = Logger.getInstance(GrsAddress.class);
    }

    private static enum GrsServiceName {
        DEVECOSTUDIO_REGION("com.huawei.devecostudio.region", "");

        private final String grsServiceName;
        private final String description;

        private GrsServiceName(String grsServiceName, String description) {
            this.grsServiceName = grsServiceName;
            this.description = description;
        }

        public String getGrsServiceName() {
            return this.grsServiceName;
        }

        public String getDescription() {
            return this.description;
        }
    }

    private static enum GrsServiceKey {
        KEY_AGC_SIGN("agcsign", ""),
        KEY_SPACE_INTRODUCE("spaceintroduce", ""),
        KEY_AGC_CLOUDGW("agccloudgw", ""),
        KEY_AGC_DEVELOPER("agcdeveloper", ""),
        KEY_AGC_UPS("agcups", "");

        private final String grsServiceKey;
        private final String description;

        private GrsServiceKey(String grsServiceKey, String description) {
            this.grsServiceKey = grsServiceKey;
            this.description = description;
        }

        public String getGrsServiceKey() {
            return this.grsServiceKey;
        }

        public String getDescription() {
            return this.description;
        }
    }
}

