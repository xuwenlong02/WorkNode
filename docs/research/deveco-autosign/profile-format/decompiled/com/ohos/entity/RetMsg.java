/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

import com.ohos.hapsigntool.error.ERROR;

public class RetMsg {
    private ERROR errCode;
    private String errMessage;

    public RetMsg(ERROR errCode, String errMessage) {
        this.errCode = errCode;
        this.errMessage = errMessage;
    }

    public ERROR getErrCode() {
        return this.errCode;
    }

    public void setErrCode(ERROR errCode) {
        this.errCode = errCode;
    }

    public String getErrMessage() {
        return this.errMessage;
    }

    public void setErrMessage(String errMessage) {
        this.errMessage = errMessage;
    }
}

