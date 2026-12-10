/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

public class HarmonyCertInfo {
    private Integer certType;
    private Long expireTime;
    private Long createTime;
    private String certName;
    private String id;
    private String certObjectId;
    private String sha256;

    public Integer getCertType() {
        return this.certType;
    }

    public void setCertType(Integer certType) {
        this.certType = certType;
    }

    public Long getExpireTime() {
        return this.expireTime;
    }

    public void setExpireTime(Long expireTime) {
        this.expireTime = expireTime;
    }

    public Long getCreateTime() {
        return this.createTime;
    }

    public void setCreateTime(Long createTime) {
        this.createTime = createTime;
    }

    public String getCertName() {
        return this.certName;
    }

    public void setCertName(String certName) {
        this.certName = certName;
    }

    public String getId() {
        return this.id;
    }

    public void setId(String id) {
        this.id = id;
    }

    public String getCertObjectId() {
        return this.certObjectId;
    }

    public void setCertObjectId(String certObjectId) {
        this.certObjectId = certObjectId;
    }

    public void setSha256(String sha256) {
        this.sha256 = sha256;
    }

    public String getSha256() {
        return this.sha256;
    }
}

