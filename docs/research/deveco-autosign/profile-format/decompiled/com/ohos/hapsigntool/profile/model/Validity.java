/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.profile.model;

import com.google.gson.annotations.SerializedName;

public class Validity {
    @SerializedName(value="not-before")
    private Long notBefore;
    @SerializedName(value="not-after")
    private Long notAfter;

    public Long getNotBefore() {
        return this.notBefore;
    }

    public void setNotBefore(Long notBefore) {
        this.notBefore = notBefore;
    }

    public Long getNotAfter() {
        return this.notAfter;
    }

    public void setNotAfter(Long notAfter) {
        this.notAfter = notAfter;
    }
}

