/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.gson.annotations.SerializedName
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

import com.google.gson.annotations.SerializedName;

public class Validity {
    @SerializedName(value="not-before")
    private int notBefore;
    @SerializedName(value="not-after")
    private int notAfter;

    public int getNotBefore() {
        return this.notBefore;
    }

    public void setNotBefore(int notBefore) {
        this.notBefore = notBefore;
    }

    public int getNotAfter() {
        return this.notAfter;
    }

    public void setNotAfter(int notAfter) {
        this.notAfter = notAfter;
    }
}

