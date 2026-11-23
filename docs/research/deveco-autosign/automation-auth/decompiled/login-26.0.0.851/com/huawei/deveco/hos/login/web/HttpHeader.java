/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login.web;

import java.util.HashMap;
import java.util.Map;

public class HttpHeader {
    private static HttpHeader instance = null;
    private static Map<String, String> headers = new HashMap<String, String>();

    private HttpHeader() {
        headers.put("source", "ide");
        headers.put("lang", "EN_GB");
    }

    public static synchronized HttpHeader getInstance() {
        if (instance == null) {
            instance = new HttpHeader();
        }
        return instance;
    }

    public Map<String, String> getHeaders() {
        return headers;
    }
}

