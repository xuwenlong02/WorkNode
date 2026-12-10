/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs;

import java.util.HashMap;
import java.util.Map;

class GrsBean {
    private static final String EMPTY_STR = "";
    private String countryCode = "";
    private long lastRequestTime = 0L;
    private long expireAge;
    private Map<String, Map<String, String>> services = new HashMap<String, Map<String, String>>();

    public GrsBean() {
        this(EMPTY_STR, 0L);
    }

    public GrsBean(String countryCode, long lastRequestTime) {
        this.countryCode = countryCode;
        this.lastRequestTime = lastRequestTime;
    }

    public long getLastRequestTime() {
        return this.lastRequestTime;
    }

    public void addUrl(String serviceName, String key, String url) {
        this.services.computeIfAbsent(serviceName, mapKey -> new HashMap()).put(key, url);
    }

    public String getUrl(String serviceName, String key) {
        Map<String, String> service = this.services.get(serviceName);
        if (service == null) {
            return EMPTY_STR;
        }
        return service.getOrDefault(key, EMPTY_STR);
    }

    public String getCountryCode() {
        return this.countryCode;
    }

    public void setCountryCode(String countryCode) {
        this.countryCode = countryCode;
    }

    public Map<String, Map<String, String>> getServices() {
        return this.services;
    }

    public void setLastRequestTime(long lastRequestTime) {
        this.lastRequestTime = lastRequestTime;
    }

    public void setServices(Map<String, Map<String, String>> services) {
        this.services = services;
    }

    public long getExpireAge() {
        return this.expireAge;
    }

    public void setExpireAge(long expireAge) {
        this.expireAge = expireAge;
    }
}

