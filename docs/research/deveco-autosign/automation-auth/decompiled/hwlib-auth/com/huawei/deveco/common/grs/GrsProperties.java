/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.common.grs;

import com.huawei.deveco.common.grs.util.StringUtil;
import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

class GrsProperties {
    private static final Logger LOGGER = LoggerFactory.getLogger(GrsProperties.class);
    private static final String GRS_URL = "grs_url";
    private String[] grsUrls;

    public GrsProperties() {
        this.loadUrls();
    }

    private void loadUrls() {
        String urls = this.getGrsUrl();
        if (!StringUtil.isEmpty(urls)) {
            this.grsUrls = urls.split(",");
        } else {
            this.grsUrls = new String[0];
            LOGGER.warn("load grs urls failed");
        }
    }

    private String getGrsUrl() {
        String url = this.getGrsUrlFromStartParam();
        if (!StringUtil.isEmpty(url)) {
            return url;
        }
        return this.getGrsUrlsFromProperties();
    }

    private String getGrsUrlFromStartParam() {
        return System.getProperty(GRS_URL);
    }

    private String getGrsUrlsFromProperties() {
        String string;
        block9: {
            InputStream inputStream = GrsProperties.class.getClassLoader().getResourceAsStream("grs.properties");
            try {
                Properties properties = new Properties();
                properties.load(inputStream);
                String urlString = properties.getProperty("GRS_URL");
                if (StringUtil.isEmpty(urlString)) {
                    LOGGER.warn("url string in properties is empty");
                }
                properties.clear();
                string = urlString;
                if (inputStream == null) break block9;
            }
            catch (Throwable throwable) {
                try {
                    if (inputStream != null) {
                        try {
                            inputStream.close();
                        }
                        catch (Throwable throwable2) {
                            throwable.addSuppressed(throwable2);
                        }
                    }
                    throw throwable;
                }
                catch (IOException e) {
                    LOGGER.error("load grs urls failed", (Throwable)e);
                    return "";
                }
            }
            inputStream.close();
        }
        return string;
    }

    String[] getGrsUrls() {
        return this.grsUrls;
    }
}

