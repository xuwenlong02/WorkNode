/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

public class AclPermissionInfo {
    private String permissionName;
    private String permissionDisplayName;
    private String permissionHelpUrl;
    private String permissionInsteadName;
    private String permissionHelpUrlKey;
    private String minSupportApiLevel;

    public String getPermissionHelpUrlKey() {
        return this.permissionHelpUrlKey;
    }

    public void setPermissionHelpUrlKey(String permissionHelpUrlKey) {
        this.permissionHelpUrlKey = permissionHelpUrlKey;
    }

    public String getPermissionInsteadName() {
        return this.permissionInsteadName;
    }

    public void setPermissionInsteadName(String permissionInsteadName) {
        this.permissionInsteadName = permissionInsteadName;
    }

    public String getPermissionName() {
        return this.permissionName;
    }

    public void setPermissionName(String permissionName) {
        this.permissionName = permissionName;
    }

    public String getPermissionDisplayName() {
        return this.permissionDisplayName;
    }

    public void setPermissionDisplayName(String permissionDisplayName) {
        this.permissionDisplayName = permissionDisplayName;
    }

    public String getPermissionHelpUrl() {
        return this.permissionHelpUrl;
    }

    public void setPermissionHelpUrl(String permissionHelpUrl) {
        this.permissionHelpUrl = permissionHelpUrl;
    }

    public String getMinSupportApiLevel() {
        return this.minSupportApiLevel;
    }

    public void setMinSupportApiLevel(String minSupportApiLevel) {
        this.minSupportApiLevel = minSupportApiLevel;
    }
}

