/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.net;

import java.util.Map;

public class HttpResult {
    private int statusCode;
    private String result;
    private Map<String, String> headers;

    public int getStatusCode() {
        return this.statusCode;
    }

    public void setStatusCode(int statusCode) {
        this.statusCode = statusCode;
    }

    public String getResult() {
        return this.result;
    }

    public void setResult(String result) {
        this.result = result;
    }

    public Map<String, String> getHeaders() {
        return this.headers;
    }

    public void setHeaders(Map<String, String> headers) {
        this.headers = headers;
    }
}

