/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

public class CloudManagedSignReq {
    private String appId;
    private String payload;
    private String localProvisionSha256;
    private String reqSource;

    public String getAppId() {
        return this.appId;
    }

    public void setAppId(String appId) {
        this.appId = appId;
    }

    public String getPayload() {
        return this.payload;
    }

    public void setPayload(String payload) {
        this.payload = payload;
    }

    public String getLocalProvisionSha256() {
        return this.localProvisionSha256;
    }

    public void setLocalProvisionSha256(String localProvisionSha256) {
        this.localProvisionSha256 = localProvisionSha256;
    }

    public String getReqSource() {
        return this.reqSource;
    }

    public void setReqSource(String reqSource) {
        this.reqSource = reqSource;
    }
}

