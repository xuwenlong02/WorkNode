/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

import com.alibaba.fastjson2.JSONObject;

public class VerificationResult {
    private boolean verifiedPassed;
    private String message;
    private JSONObject content;

    public boolean isVerifiedPassed() {
        return this.verifiedPassed;
    }

    public void setVerifiedPassed(boolean verifiedPassed) {
        this.verifiedPassed = verifiedPassed;
    }

    public String getMessage() {
        return this.message;
    }

    public void setMessage(String message) {
        this.message = message;
    }

    public JSONObject getContent() {
        return this.content;
    }

    public void setContent(JSONObject provision) {
        this.content = provision;
    }
}

