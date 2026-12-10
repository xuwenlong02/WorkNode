/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.gson.annotations.SerializedName
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

import com.google.gson.annotations.SerializedName;
import java.util.List;

public class AclList {
    @SerializedName(value="allowed-acls")
    private List<String> allowedAcls;

    public List<String> getAllowedAcls() {
        return this.allowedAcls;
    }

    public void setAllowedAcls(List<String> allowedAcls) {
        this.allowedAcls = allowedAcls;
    }
}

