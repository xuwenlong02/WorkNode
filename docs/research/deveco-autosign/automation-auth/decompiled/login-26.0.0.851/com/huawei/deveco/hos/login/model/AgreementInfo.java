/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login.model;

public class AgreementInfo {
    private Short agrType;
    private String country;
    private Integer branchId;

    public Short getAgrType() {
        return this.agrType;
    }

    public void setAgrType(Short agrType) {
        this.agrType = agrType;
    }

    public String getCountry() {
        return this.country;
    }

    public void setCountry(String country) {
        this.country = country;
    }

    public Integer getBranchId() {
        return this.branchId;
    }

    public void setBranchId(Integer branchId) {
        this.branchId = branchId;
    }

    public String toString() {
        return "AgreementInfo{agrType=" + this.agrType + ", country='" + this.country + "', branchId=" + this.branchId + "}";
    }
}

