/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.profile.model;

import com.google.gson.JsonObject;

public class VerificationResult {
    private boolean verifiedPassed;
    private String message;
    private JsonObject content;

    public boolean isVerifiedPassed() {
        return this.verifiedPassed;
    }

    public void setVerifiedPassed(boolean verifiedPassed) {
        this.verifiedPassed = verifiedPassed;
    }

    public String getMessage() {
        return this.message;
    }

    public void setMessage(String string) {
        this.message = string;
    }

    public JsonObject getContent() {
        return this.content;
    }

    public void setContent(JsonObject provision) {
        this.content = provision;
    }
}

