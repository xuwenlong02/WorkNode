/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.devices;

public class DebugClientData {
    private final String mPid;
    private DebuggerStatus mDebuggerStatus;
    private boolean isAppProvisionDebug;
    private String mClientDescription;
    private final String mPackageName;
    private final String mProcessName;
    private String mAppType;
    private boolean isReqPermissionGranted;

    public DebugClientData(String pid, String packageName, String processName) {
        this(pid, packageName, processName, "");
    }

    public DebugClientData(String pid, String packageName, String processName, String appType) {
        this.mPid = pid;
        this.mDebuggerStatus = DebuggerStatus.DEFAULT;
        this.mPackageName = packageName;
        this.mProcessName = processName;
        this.mClientDescription = pid + packageName;
        this.mAppType = appType;
    }

    public String getPid() {
        return this.mPid;
    }

    public String getPackageName() {
        return this.mPackageName;
    }

    public String getProcessName() {
        return this.mProcessName;
    }

    public String getClientDescription() {
        return this.mClientDescription;
    }

    public DebuggerStatus getDebuggerConnectionStatus() {
        return this.mDebuggerStatus;
    }

    public String getAppType() {
        if (this.mAppType == null) {
            return "";
        }
        return this.mAppType;
    }

    public void setmAppType(String mAppType) {
        this.mAppType = mAppType;
    }

    public void setDebuggerConnectionStatus(DebuggerStatus status) {
        this.mDebuggerStatus = status;
    }

    public void setClientDescription(String description) {
        if (description != null && !description.isEmpty()) {
            this.mClientDescription = description;
        }
    }

    public boolean isAppProvisionDebug() {
        return this.isAppProvisionDebug;
    }

    public void setAppProvisionDebug(boolean appProvisionDebug) {
        this.isAppProvisionDebug = appProvisionDebug;
    }

    public boolean isReqPermissionGranted() {
        return this.isReqPermissionGranted;
    }

    public void setReqPermissionGranted(boolean reqPermissionGranted) {
        this.isReqPermissionGranted = reqPermissionGranted;
    }

    public static enum DebuggerStatus {
        DEFAULT,
        ERROR;

    }
}

