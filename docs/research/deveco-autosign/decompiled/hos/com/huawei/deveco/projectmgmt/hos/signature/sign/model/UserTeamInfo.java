/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

public class UserTeamInfo {
    private String countryCode;
    private String name;
    private String siteId;
    private String id;
    private String userType;
    private String upSiteId;

    public String getName() {
        return this.name;
    }

    public String getCountryCode() {
        return this.countryCode;
    }

    public void setCountryCode(String countryCode) {
        this.countryCode = countryCode;
    }

    public String getSiteId() {
        return this.siteId;
    }

    public void setSiteId(String siteId) {
        this.siteId = siteId;
    }

    public String getUserType() {
        return this.userType;
    }

    public void setUserType(String userType) {
        this.userType = userType;
    }

    public String getUpSiteId() {
        return this.upSiteId;
    }

    public void setUpSiteId(String upSiteId) {
        this.upSiteId = upSiteId;
    }

    public void setName(String name) {
        this.name = name;
    }

    public String getId() {
        return this.id;
    }

    public void setId(String id) {
        this.id = id;
    }
}

