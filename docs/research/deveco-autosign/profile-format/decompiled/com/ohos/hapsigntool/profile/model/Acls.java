/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.profile.model;

import com.google.gson.annotations.SerializedName;
import java.util.List;

public class Acls {
    @SerializedName(value="allowed-acls")
    private List<String> allowedAcls;

    public List<String> getAllowedAcls() {
        return this.allowedAcls;
    }

    public void setAllowedAcls(List<String> allowedAcls) {
        this.allowedAcls = allowedAcls;
    }
}

