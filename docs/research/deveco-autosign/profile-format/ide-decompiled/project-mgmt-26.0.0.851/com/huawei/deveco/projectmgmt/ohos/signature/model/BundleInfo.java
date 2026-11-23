/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.gson.annotations.SerializedName
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

import com.google.gson.annotations.SerializedName;

public class BundleInfo {
    @SerializedName(value="developer-id")
    private String developerId;
    @SerializedName(value="distribution-certificate")
    private String distributionCertificate;
    @SerializedName(value="bundle-name")
    private String bundleName;
    @SerializedName(value="apl")
    private String apl;
    @SerializedName(value="app-feature")
    private String appFeature;

    public BundleInfo(String developCertificate, String bundleName, BundleInfo bundleInfo) {
        this.developerId = bundleInfo.getDeveloperId();
        this.distributionCertificate = developCertificate;
        this.bundleName = bundleName;
        this.apl = bundleInfo.getApl();
        this.appFeature = bundleInfo.getAppFeature();
    }

    public String getDeveloperId() {
        return this.developerId;
    }

    public void setDeveloperId(String developerId) {
        this.developerId = developerId;
    }

    public String getDistributionCertificate() {
        return this.distributionCertificate;
    }

    public void setDistributionCertificate(String distributionCertificate) {
        this.distributionCertificate = distributionCertificate;
    }

    public String getBundleName() {
        return this.bundleName;
    }

    public void setBundleName(String bundleName) {
        this.bundleName = bundleName;
    }

    public String getApl() {
        return this.apl;
    }

    public void setApl(String apl) {
        this.apl = apl;
    }

    public String getAppFeature() {
        return this.appFeature;
    }

    public void setAppFeature(String appFeature) {
        this.appFeature = appFeature;
    }
}

