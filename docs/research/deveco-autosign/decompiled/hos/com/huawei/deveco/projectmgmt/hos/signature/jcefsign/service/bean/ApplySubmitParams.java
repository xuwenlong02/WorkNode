/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

public class ApplySubmitParams {
    private final String capabilityKey;
    private final String applyReason;
    private final String uid;
    private final String teamId;
    private final String projectId;
    private final String appId;
    private final String attachmentObjectId;
    private final String bundleName;
    private final String serviceName;
    private final String capabilityName;

    public ApplySubmitParams(String capabilityKey, String applyReason, String uid, String teamId, String projectId, String appId, String attachmentObjectId, String bundleName, String serviceName, String capabilityName) {
        this.capabilityKey = capabilityKey;
        this.applyReason = applyReason;
        this.uid = uid;
        this.teamId = teamId;
        this.projectId = projectId;
        this.appId = appId;
        this.attachmentObjectId = attachmentObjectId;
        this.bundleName = bundleName;
        this.serviceName = serviceName;
        this.capabilityName = capabilityName;
    }

    public String getCapabilityKey() {
        return this.capabilityKey;
    }

    public String getApplyReason() {
        return this.applyReason;
    }

    public String getUid() {
        return this.uid;
    }

    public String getTeamId() {
        return this.teamId;
    }

    public String getProjectId() {
        return this.projectId;
    }

    public String getAppId() {
        return this.appId;
    }

    public String getAttachmentObjectId() {
        return this.attachmentObjectId;
    }

    public String getBundleName() {
        return this.bundleName;
    }

    public String getServiceName() {
        return this.serviceName;
    }

    public String getCapabilityName() {
        return this.capabilityName;
    }
}

