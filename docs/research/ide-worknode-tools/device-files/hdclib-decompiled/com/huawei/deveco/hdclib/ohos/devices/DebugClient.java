/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.hdclib.ohos.devices;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.hdclib.ohos.devices.DebugClientData;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.utils.HdcUtil;
import com.intellij.openapi.diagnostic.Logger;
import java.util.Optional;

public class DebugClient {
    private static final Logger LOG = Logger.getInstance(DebugClient.class);
    private static final int DUMP_JSON_TIMEOUT = 10000;
    private final Devices mDevice;
    private final DebugClientData mDebugClientData;
    private int mPort;
    private boolean isVMConnect;

    public DebugClient(Devices device, String pid, String packageName, String processName) {
        this(device, pid, packageName, processName, "");
    }

    public DebugClient(Devices device, String pid, String packageName, String processName, String appType) {
        this.mDevice = device;
        this.mDebugClientData = new DebugClientData(pid, packageName, processName, appType);
        this.isVMConnect = false;
    }

    public Devices getDevice() {
        return this.mDevice;
    }

    public DebugClientData getClientData() {
        return this.mDebugClientData;
    }

    public boolean isVMConnect() {
        return this.isVMConnect;
    }

    public int getDebugPort() {
        return this.mPort;
    }

    public void setDebugPort(int port) {
        this.mPort = port;
    }

    public void setVMConnect(Boolean isConnect) {
        this.isVMConnect = isConnect;
    }

    public void close() {
        this.mDevice.removeClient(this);
    }

    public void setAppProvisionDebug() {
        Optional<JSONObject> dumpJsonResult = HdcUtil.getDumpJsonResult(this.mDevice, this.mDebugClientData.getPackageName(), 10000);
        if (dumpJsonResult.isPresent()) {
            JSONObject jsonObject = dumpJsonResult.get();
            boolean allowPermission = HdcUtil.isAllowPermission("ohos.permission.kernel.ALLOW_DEBUG", jsonObject);
            this.mDebugClientData.setReqPermissionGranted(allowPermission);
            boolean isAppProvisionDebug = HdcUtil.isAppProvisionDebug(jsonObject);
            this.mDebugClientData.setAppProvisionDebug(isAppProvisionDebug);
        } else {
            LOG.warn("get dump json fail.");
        }
    }
}

