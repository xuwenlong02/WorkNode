/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

public class ApplyParams {
    private final String bundleName;
    private final String teamId;
    private final String capabilityKey;
    private final String serviceName;
    private final String capabilityName;
    private final String applyReason;
    private final String attachmentFilePath;
    private final int needUpload;

    public ApplyParams(String bundleName, String teamId, String capabilityKey, String serviceName, String capabilityName, String applyReason, String attachmentFilePath, int needUpload) {
        this.bundleName = bundleName;
        this.teamId = teamId;
        this.capabilityKey = capabilityKey;
        this.serviceName = serviceName;
        this.capabilityName = capabilityName;
        this.applyReason = applyReason;
        this.attachmentFilePath = attachmentFilePath;
        this.needUpload = needUpload;
    }

    public String getBundleName() {
        return this.bundleName;
    }

    public String getTeamId() {
        return this.teamId;
    }

    public String getCapabilityKey() {
        return this.capabilityKey;
    }

    public String getServiceName() {
        return this.serviceName;
    }

    public String getCapabilityName() {
        return this.capabilityName;
    }

    public String getApplyReason() {
        return this.applyReason;
    }

    public String getAttachmentFilePath() {
        return this.attachmentFilePath;
    }

    public int getNeedUpload() {
        return this.needUpload;
    }
}

