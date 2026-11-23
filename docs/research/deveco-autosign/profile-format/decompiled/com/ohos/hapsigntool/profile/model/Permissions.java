/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.profile.model;

import com.google.gson.annotations.SerializedName;
import java.util.List;

public class Permissions {
    @SerializedName(value="restricted-permissions")
    private List<String> restrictedPermissions;
    @SerializedName(value="restricted-capabilities")
    private List<String> restrictedCapabilities;

    public List<String> getRestrictedPermissions() {
        return this.restrictedPermissions;
    }

    public void setRestrictedPermissions(List<String> restrictedPermissions) {
        this.restrictedPermissions = restrictedPermissions;
    }

    public List<String> getRestrictedCapabilities() {
        return this.restrictedCapabilities;
    }

    public void setRestrictedCapabilities(List<String> restrictedCapabilities) {
        this.restrictedCapabilities = restrictedCapabilities;
    }
}

