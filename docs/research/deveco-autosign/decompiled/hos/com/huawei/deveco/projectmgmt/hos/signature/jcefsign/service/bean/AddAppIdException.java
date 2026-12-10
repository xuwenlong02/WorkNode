/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.NewAppIdErrorResponse;

public class AddAppIdException
extends RuntimeException {
    private final int errorCode;
    private final int traceCode;
    private final NewAppIdErrorResponse errorResponse;

    public AddAppIdException(String message, int errorCode, int traceCode, NewAppIdErrorResponse errorResponse) {
        super(message);
        this.errorCode = errorCode;
        this.traceCode = traceCode;
        this.errorResponse = errorResponse;
    }

    public int getErrorCode() {
        return this.errorCode;
    }

    public NewAppIdErrorResponse getErrorResponse() {
        return this.errorResponse;
    }

    public int getTraceCode() {
        return this.traceCode;
    }
}

