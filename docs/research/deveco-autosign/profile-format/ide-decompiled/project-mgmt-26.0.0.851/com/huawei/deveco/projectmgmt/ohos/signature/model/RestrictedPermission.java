/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.gson.annotations.SerializedName
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

import com.google.gson.annotations.SerializedName;
import java.util.Set;

public class RestrictedPermission {
    @SerializedName(value="restricted-permissions")
    private Set<String> restrictedPermissions;

    public Set<String> getRestrictedPermissions() {
        return this.restrictedPermissions;
    }

    public void setRestrictedPermissions(Set<String> restrictedPermissions) {
        this.restrictedPermissions = restrictedPermissions;
    }
}

