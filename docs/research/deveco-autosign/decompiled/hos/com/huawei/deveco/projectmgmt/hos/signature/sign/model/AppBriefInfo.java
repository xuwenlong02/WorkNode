/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DeviceInfo;
import java.util.List;

public class AppBriefInfo {
    private String appId;
    private String appName;
    private String projectId;
    private String appType;
    private int parentType;
    private String packageName;
    private String teamId;
    private int packageType;
    private List<DeviceInfo> deviceTypes;
    private String outerId;
    private int businessTag;
    private int pureFlag = -1;
    private int appDevelopStatus = -1;

    public String getAppId() {
        return this.appId;
    }

    public void setAppId(String appId) {
        this.appId = appId;
    }

    public String getAppName() {
        return this.appName;
    }

    public void setAppName(String appName) {
        this.appName = appName;
    }

    public String getProjectId() {
        return this.projectId;
    }

    public void setProjectId(String projectId) {
        this.projectId = projectId;
    }

    public String getAppType() {
        return this.appType;
    }

    public void setAppType(String appType) {
        this.appType = appType;
    }

    public int getParentType() {
        return this.parentType;
    }

    public void setParentType(int parentType) {
        this.parentType = parentType;
    }

    public String getPackageName() {
        return this.packageName;
    }

    public void setPackageName(String packageName) {
        this.packageName = packageName;
    }

    public String getTeamId() {
        return this.teamId;
    }

    public void setTeamId(String teamId) {
        this.teamId = teamId;
    }

    public int getPackageType() {
        return this.packageType;
    }

    public void setPackageType(int packageType) {
        this.packageType = packageType;
    }

    public List<DeviceInfo> getDeviceTypes() {
        return this.deviceTypes;
    }

    public void setDeviceTypes(List<DeviceInfo> deviceTypes) {
        this.deviceTypes = deviceTypes;
    }

    public String getOuterId() {
        return this.outerId;
    }

    public void setOuterId(String outerId) {
        this.outerId = outerId;
    }

    public int getBusinessTag() {
        return this.businessTag;
    }

    public void setBusinessTag(int businessTag) {
        this.businessTag = businessTag;
    }

    public int getPureFlag() {
        return this.pureFlag;
    }

    public void setPureFlag(int pureFlag) {
        this.pureFlag = pureFlag;
    }

    public int getAppDevelopStatus() {
        return this.appDevelopStatus;
    }

    public void setAppDevelopStatus(int appDevelopStatus) {
        this.appDevelopStatus = appDevelopStatus;
    }
}

