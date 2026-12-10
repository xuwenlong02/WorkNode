/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DeviceInfo;
import java.util.List;

public class ProvisionInfo {
    private Long expireTime;
    private String provisionObjectId;
    private String provisionName;
    private Integer provisionType;
    private List<DeviceInfo> deviceList;
    private String id;
    private String certName;
    private Integer aclAuditState;

    public Integer getProvisionType() {
        return this.provisionType;
    }

    public void setProvisionType(Integer provisionType) {
        this.provisionType = provisionType;
    }

    public Long getExpireTime() {
        return this.expireTime;
    }

    public void setExpireTime(Long expireTime) {
        this.expireTime = expireTime;
    }

    public String getProvisionObjectId() {
        return this.provisionObjectId;
    }

    public void setProvisionObjectId(String provisionObjectId) {
        this.provisionObjectId = provisionObjectId;
    }

    public String getProvisionName() {
        return this.provisionName;
    }

    public void setProvisionName(String provisionName) {
        this.provisionName = provisionName;
    }

    public String getId() {
        return this.id;
    }

    public void setId(String id) {
        this.id = id;
    }

    public String getCertName() {
        return this.certName;
    }

    public void setCertName(String certName) {
        this.certName = certName;
    }

    public List<DeviceInfo> getDeviceList() {
        return this.deviceList;
    }

    public void setDeviceList(List<DeviceInfo> deviceList) {
        this.deviceList = deviceList;
    }

    public void setAclAuditState(Integer aclAuditState) {
        this.aclAuditState = aclAuditState;
    }

    public Integer getAclAuditState() {
        return this.aclAuditState;
    }
}

