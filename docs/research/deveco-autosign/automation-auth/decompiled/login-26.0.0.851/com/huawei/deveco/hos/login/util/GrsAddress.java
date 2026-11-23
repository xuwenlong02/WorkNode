/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.grs.IdeaGrsFactory
 *  com.huawei.deveco.common.grs.api.GrsService
 *  com.intellij.openapi.application.PathManager
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.hos.login.util;

import com.huawei.deveco.common.grs.IdeaGrsFactory;
import com.huawei.deveco.common.grs.api.GrsService;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.intellij.openapi.application.PathManager;
import java.io.File;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public enum GrsAddress {
    CDN(GrsServiceName.DEVECOSTUDIO_GLOBAL, GrsServiceKey.KEY_CDN, ""),
    ALLIANCE(GrsServiceName.DEVECOSTUDIO_GLOBAL, GrsServiceKey.KEY_ALLIANCE, ""),
    MIRROR_HUAWEICLOUD(GrsServiceName.DEVECOSTUDIO_GLOBAL, GrsServiceKey.KEY_MIRROR_HUAWEI_CLOUD, ""),
    HUAWEI_OFFICE(GrsServiceName.DEVECOSTUDIO_GLOBAL, GrsServiceKey.KEY_HUAWEI_OFFICE, ""),
    DEVECO_IDE(GrsServiceName.DEVECOSTUDIO_GLOBAL, GrsServiceKey.KEY_IDE_DEVECO, ""),
    DEVELOP(GrsServiceName.DEVECOSTUDIO_GLOBAL, GrsServiceKey.DEVELOP, ""),
    AGC(GrsServiceName.DEVECOSTUDIO_GLOBAL, GrsServiceKey.AGC, ""),
    SPACE_CONSLOE(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_SPACE_CONSOLE, ""),
    SPACE_INTRODUCE(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_SPACE_INTRODUCE, ""),
    SPACE_CLOUD(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_IDE_CLOUD, ""),
    SPACE_TMS(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_IDE_TMS, ""),
    DEVECO_OFFICE(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_DEVECO_OFFICE, ""),
    CONSUMER(GrsServiceName.DEVECOSTUDIO_GLOBAL, GrsServiceKey.KEY_CONSUMER, ""),
    AGC_UPS(GrsServiceName.DEVECOSTUDIO_REGION, GrsServiceKey.KEY_AGC_UPS, "");

    private static final Logger LOG;
    private final GrsServiceName grsServiceName;
    private final GrsServiceKey grsServiceKey;
    private final String description;

    private GrsAddress(GrsServiceName grsServiceName, GrsServiceKey grsServiceKey, String description) {
        this.grsServiceName = grsServiceName;
        this.grsServiceKey = grsServiceKey;
        this.description = description;
    }

    private String getGrsAddressByCountryCode(String countryCode, boolean isAsync) {
        String cachePath = PathManager.getSystemPath() + File.separator + "caches";
        GrsService grsService = IdeaGrsFactory.create((String)cachePath, (boolean)isAsync);
        LOG.info("request grsServiceName:{} ", (Object)this.grsServiceName.getGrsServiceName());
        LOG.info("request grsServiceKey:{} ", (Object)this.grsServiceKey.getGrsServiceKey());
        LOG.info("request region:{} ", (Object)countryCode);
        String grsServiceUrl = grsService.getUrl(this.grsServiceName.getGrsServiceName(), this.grsServiceKey.getGrsServiceKey(), countryCode);
        if (!StringUtils.isBlank((CharSequence)grsServiceUrl)) {
            LOG.info("post success, get grsURl:{} ", (Object)grsServiceUrl);
            return grsServiceUrl;
        }
        LOG.info("request grs failed, need to use back url");
        return "";
    }

    public String getGrsAddress() {
        return this.getGrsAddressByCountryCode(CommonUtils.getCountryRegionAboutLogin(), false);
    }

    public String getGrsAddressASync() {
        return this.getGrsAddressByCountryCode(CommonUtils.getCountryRegionAboutLogin(), true);
    }

    static {
        LOG = LoggerFactory.getLogger(GrsAddress.class);
    }

    private static enum GrsServiceName {
        DEVECOSTUDIO_GLOBAL("com.huawei.devecostudio.global", ""),
        DEVECOSTUDIO_REGION("com.huawei.devecostudio.region", ""),
        DEVECOSTUDIO_KIT("com.huawei.devecostudio.kitmanager", "");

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
        KEY_CDN("cdndevecoide", ""),
        KEY_DEVECO_OFFICE("devecostudio", ""),
        KEY_IDE_DEVECO("devecoide", ""),
        KEY_IDE_CLOUD("deveco", ""),
        KEY_IDE_TMS("agreementservice", ""),
        KEY_CONSUMER("consumer", ""),
        KEY_SPACE_CONSOLE("spaceconsole", ""),
        KEY_SPACE_INTRODUCE("spaceintroduce", ""),
        KEY_MIRROR_HUAWEI_CLOUD("mirrorcloud", ""),
        KEY_ALLIANCE("alliance", ""),
        KEY_HUAWEI_OFFICE("huawei", ""),
        DEVELOP("develop", ""),
        AGC("alliance", ""),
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

