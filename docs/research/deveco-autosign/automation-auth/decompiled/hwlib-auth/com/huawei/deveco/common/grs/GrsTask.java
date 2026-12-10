/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.common.grs;

import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.grs.GrsBean;
import com.huawei.deveco.common.grs.net.HttpResult;
import com.huawei.deveco.common.grs.net.NetClient;
import com.huawei.deveco.common.grs.util.StringUtil;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.function.Consumer;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class GrsTask
implements Runnable {
    private static final Logger LOGGER = LoggerFactory.getLogger(GrsTask.class);
    private static final int DEFAULT_EXPIRE_AGE = 86400000;
    private static final long MAX_EXPIRE_AGE = 172800000L;
    private static final String MAX_AGE_TAG = "max-age=";
    private static final String SUCCESS = "0";
    private static final String APP_NAME = "devecostudio";
    private static final Pattern COUNTRY_CODE_PATTERN = Pattern.compile("^(?:[A-Za-z]{2,3}|\\d{3})$");
    private final String countryCode;
    private final String[] grsUrls;
    private final NetClient netClient;
    private final Consumer<GrsBean> grsBeanConsumer;

    GrsTask(String countryCode, String[] grsUrls, NetClient netClient, Consumer<GrsBean> grsBeanConsumer) {
        this.countryCode = countryCode;
        this.grsUrls = grsUrls;
        this.netClient = netClient;
        this.grsBeanConsumer = grsBeanConsumer;
    }

    @Override
    public void run() {
        GrsBean grsBean = null;
        try {
            grsBean = this.getGrsBean();
        }
        finally {
            if (this.grsBeanConsumer != null) {
                this.grsBeanConsumer.accept(grsBean);
            }
        }
    }

    private GrsBean getGrsBean() {
        long requestTime = System.currentTimeMillis();
        GrsBean grsBean = this.createGrsBean(requestTime);
        if (!GrsTask.isValidCountryCode(this.countryCode)) {
            LOGGER.warn("invalid country code, skip grs request");
            return grsBean;
        }
        if (this.grsUrls == null || this.grsUrls.length == 0) {
            return grsBean;
        }
        GrsBean requestedBean = this.requestGrsBean(requestTime);
        if (requestedBean != null) {
            grsBean = requestedBean;
        }
        return grsBean;
    }

    private static boolean isValidCountryCode(String countryCode) {
        if (StringUtil.isEmpty(countryCode)) {
            return false;
        }
        return COUNTRY_CODE_PATTERN.matcher(countryCode).matches();
    }

    private GrsBean requestGrsBean(long requestTime) {
        for (String grsUrl : this.grsUrls) {
            GrsBean grsBean;
            if ("".equals(grsUrl) || (grsBean = this.requestGrsBeanHelper(grsUrl, requestTime)) == null) continue;
            return grsBean;
        }
        return null;
    }

    private GrsBean requestGrsBeanHelper(String grsUrl, long requestTime) {
        String url = String.format(Locale.ENGLISH, "%s?issue_country=%s&app_name=%s", grsUrl, this.countryCode, APP_NAME);
        HashMap<String, String> headers = new HashMap<String, String>();
        headers.put("User-Agent", "com.huawei.deveco.common-grs/0.1 (Windows;Linux;Mac) Deveco-grs/-1");
        HttpResult httpResult = this.netClient.post(url, headers);
        try {
            if (httpResult != null && httpResult.getStatusCode() == 200 && !StringUtil.isEmpty(httpResult.getResult())) {
                GrsBean grsBean = this.createGrsBean(requestTime);
                grsBean.setExpireAge(this.getExpireAge(httpResult.getHeaders()));
                JSONObject jsonObject = JSONObject.parseObject((String)httpResult.getResult());
                String isSuccess = jsonObject.getString("resultCode");
                if (!SUCCESS.equals(isSuccess)) {
                    LOGGER.warn("query grs failed, status code is " + isSuccess);
                }
                this.parseServices(jsonObject.getJSONObject("services"), grsBean);
                return grsBean;
            }
            LOGGER.warn("query grs failed, network error");
        }
        catch (JSONException | ArrayIndexOutOfBoundsException | NullPointerException e) {
            LOGGER.warn("failed to get grs", e);
        }
        return null;
    }

    private GrsBean createGrsBean(long requestTime) {
        return new GrsBean(this.countryCode, requestTime);
    }

    private void parseServices(JSONObject servicesJson, GrsBean grsBean) {
        if (servicesJson == null) {
            return;
        }
        for (String serviceName : servicesJson.keySet()) {
            JSONObject subService = servicesJson.getJSONObject(serviceName);
            if (subService == null) continue;
            for (String key : subService.keySet()) {
                grsBean.addUrl(serviceName, key, subService.getString(key));
            }
        }
    }

    private long getExpireAge(Map<String, String> headers) {
        long expireAge = 0L;
        for (Map.Entry<String, String> entry : headers.entrySet()) {
            String[] controlValues;
            if (!"cache-control".equalsIgnoreCase(entry.getKey())) continue;
            String controlValue = entry.getValue().toLowerCase(Locale.ROOT);
            for (String value : controlValues = controlValue.split(",")) {
                if (!value.contains(MAX_AGE_TAG)) continue;
                String[] maxAgeKeyValue = value.split("=");
                expireAge = (long)this.parseInt(maxAgeKeyValue[1]) * 1000L;
            }
        }
        expireAge = this.correctMaxAge(expireAge);
        return expireAge;
    }

    private long correctMaxAge(long expireAge) {
        if (expireAge <= 0L || expireAge > 172800000L) {
            return 86400000L;
        }
        return expireAge;
    }

    private int parseInt(String value) {
        try {
            return Integer.parseInt(value);
        }
        catch (NumberFormatException e) {
            LOGGER.warn("Failed to parse max-age value");
            return 0;
        }
    }
}

