/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import java.util.List;

public class PackageContent {
    private String appName;
    private String bundleName;
    private String certValidity;
    private String profileValidity;
    private boolean isIncludeSymbol;
    private List<String> aclPermissions;
    private List<String> capabilities;
    private String buildVersion;

    public String getAppName() {
        return this.appName;
    }

    public void setAppName(String appName) {
        this.appName = appName;
    }

    public String getBundleName() {
        return this.bundleName;
    }

    public void setBundleName(String bundleName) {
        this.bundleName = bundleName;
    }

    public String getCertValidity() {
        return this.certValidity;
    }

    public void setCertValidity(String certValidity) {
        this.certValidity = certValidity;
    }

    public String getProfileValidity() {
        return this.profileValidity;
    }

    public void setProfileValidity(String profileValidity) {
        this.profileValidity = profileValidity;
    }

    public boolean isIncludeSymbol() {
        return this.isIncludeSymbol;
    }

    public void setIncludeSymbol(boolean includeSymbol) {
        this.isIncludeSymbol = includeSymbol;
    }

    public List<String> getAclPermissions() {
        return this.aclPermissions;
    }

    public void setAclPermissions(List<String> aclPermissions) {
        this.aclPermissions = aclPermissions;
    }

    public List<String> getCapabilities() {
        return this.capabilities;
    }

    public void setCapabilities(List<String> capabilities) {
        this.capabilities = capabilities;
    }

    public String getBuildVersion() {
        return this.buildVersion;
    }

    public void setBuildVersion(String buildVersion) {
        this.buildVersion = buildVersion;
    }
}

