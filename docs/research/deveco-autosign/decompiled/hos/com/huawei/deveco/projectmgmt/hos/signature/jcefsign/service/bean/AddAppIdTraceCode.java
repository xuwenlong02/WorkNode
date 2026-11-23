/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

public enum AddAppIdTraceCode {
    ADD_APP_ID_INTERNAL_ERROR(400),
    ADD_APP_ID_NETWORK_ERROR(401),
    ADD_APP_ID_PROJECT_EXCEED_LIMIT(402),
    ADD_APP_ID_SENSITIVE_BUNDLE_NAME(403),
    ADD_APP_ID_UNKNOWN_ERROR(404),
    LOAD_AGC_PROJECT_INTERNAL_ERROR(500),
    LOAD_AGC_PROJECT_NETWORK_ERROR(501),
    LOAD_AGC_PROJECT_USER_PERMISSION(502);

    private final int code;

    private AddAppIdTraceCode(int code) {
        this.code = code;
    }

    public int getCode() {
        return this.code;
    }
}

