/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.bean.LoginAccount
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hos.login;

import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.resource.IdePropertiesBase;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.util.GrsAddress;
import java.util.Locale;
import org.apache.commons.lang3.StringUtils;

public class IdeProperties
extends IdePropertiesBase {
    private static volatile IdeProperties instance;

    private IdeProperties() {
        super("IdeSystem");
    }

    public static String getProperty(String key) {
        if (instance == null) {
            instance = new IdeProperties();
        }
        if (instance.containsKey(key)) {
            return instance.getString(key);
        }
        return instance.getString(IdeProperties.getServerLocation(key));
    }

    public static String getTmsUrl(String key) {
        String grsUrl = GrsAddress.SPACE_TMS.getGrsAddress();
        return grsUrl + "/" + IdeProperties.getProperty(key);
    }

    public static String getLoginWebDeveco(String key) {
        String grsUrl = GrsAddress.SPACE_INTRODUCE.getGrsAddress();
        if (StringUtils.isBlank((CharSequence)grsUrl)) {
            grsUrl = IdeProperties.getProperty("login.url.back");
        }
        return grsUrl + "/" + IdeProperties.getProperty(key);
    }

    public static String getLoginWebDevecoASync(String key) {
        String grsUrl = GrsAddress.SPACE_INTRODUCE.getGrsAddressASync();
        if (StringUtils.isBlank((CharSequence)grsUrl)) {
            grsUrl = IdeProperties.getProperty("login.url.back");
        }
        return grsUrl + "/" + IdeProperties.getProperty(key);
    }

    public static String getDevelopUrl() {
        String developUrl = GrsAddress.ALLIANCE.getGrsAddress();
        if (developUrl.isEmpty()) {
            developUrl = IdeProperties.getProperty("login.faq.domain");
        }
        return developUrl;
    }

    public static String getLoginFaqUrl() {
        Object developUrl = IdeProperties.getDevelopUrl();
        String countryCode = CommonUtils.getCountryRegionAboutLogin().toLowerCase(Locale.ROOT);
        developUrl = countryCode.equals("cn") ? (String)developUrl + IdeProperties.getProperty("login.developer.consumer.cn") : (String)developUrl + IdeProperties.getProperty("login.developer.consumer.en");
        return (String)developUrl + IdeProperties.getProperty("login.faq.url");
    }

    public static String getDevelopConsumerUrl() {
        Object developUrl = IdeProperties.getDevelopUrl();
        String countryCode = CommonUtils.getCountryRegionAboutLogin().toLowerCase(Locale.ROOT);
        developUrl = countryCode.equals("cn") ? (String)developUrl + IdeProperties.getProperty("login.developer.consumer.cn") : (countryCode.equals("ru") ? (String)developUrl + IdeProperties.getProperty("login.developer.consumer.ru") : (String)developUrl + IdeProperties.getProperty("login.developer.consumer.en"));
        return developUrl;
    }

    public static String getAgcUrl(String countryCode) {
        String agcUrl = GrsAddress.AGC.getGrsAddress();
        if (countryCode == null || "".equals(countryCode)) {
            return agcUrl;
        }
        return agcUrl + "/" + IdeProperties.getProperty("agc.uri");
    }

    public static String getHagUrl(String countryCode) {
        String agcUrl = GrsAddress.ALLIANCE.getGrsAddress();
        if (countryCode == null || "".equals(countryCode)) {
            return agcUrl;
        }
        return agcUrl + "/" + IdeProperties.getProperty("hag.uri");
    }

    public static String getRealNameUrl(String countryCode) {
        String agcUrl = GrsAddress.AGC.getGrsAddress();
        if (countryCode == null || "".equals(countryCode)) {
            return agcUrl;
        }
        String uri = IdeProperties.getProperty("realname.uri");
        switch (LoginAccount.getInstance().getSiteId()) {
            case "5": 
            case "7": {
                uri = uri.replace("cn", "en");
                break;
            }
            case "8": {
                uri = uri.replace("cn", "ru");
                break;
            }
        }
        return agcUrl + "/" + uri;
    }

    public static String getLoginServiceDeveco(String key) {
        return IdeProperties.getLoginWebDeveco(key);
    }

    public static String getServerLocation(String key) {
        return key + "." + instance.getString("server.locatin");
    }
}

