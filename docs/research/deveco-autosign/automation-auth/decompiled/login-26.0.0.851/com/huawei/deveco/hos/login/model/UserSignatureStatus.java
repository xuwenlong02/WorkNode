/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login.model;

public class UserSignatureStatus {
    private String country;
    private String language;
    private Long version;
    private Integer branchId;
    private Long signTime;
    private Boolean isAgree;
    private Long latestVersion;
    private Boolean hasSign;

    public String getCountry() {
        return this.country;
    }

    public void setCountry(String country) {
        this.country = country;
    }

    public String getLanguage() {
        return this.language;
    }

    public void setLanguage(String language) {
        this.language = language;
    }

    public Long getVersion() {
        return this.version;
    }

    public void setVersion(Long version) {
        this.version = version;
    }

    public Integer getBranchId() {
        return this.branchId;
    }

    public void setBranchId(Integer branchId) {
        this.branchId = branchId;
    }

    public Long getSignTime() {
        return this.signTime;
    }

    public void setSignTime(Long signTime) {
        this.signTime = signTime;
    }

    public Boolean getIsAgree() {
        return this.isAgree;
    }

    public void setIsAgree(Boolean isAgree) {
        this.isAgree = isAgree;
    }

    public Long getLatestVersion() {
        return this.latestVersion;
    }

    public void setLatestVersion(Long latestVersion) {
        this.latestVersion = latestVersion;
    }

    public Boolean getHasSign() {
        return this.hasSign;
    }

    public void setHasSign(Boolean hasSign) {
        this.hasSign = hasSign;
    }
}

