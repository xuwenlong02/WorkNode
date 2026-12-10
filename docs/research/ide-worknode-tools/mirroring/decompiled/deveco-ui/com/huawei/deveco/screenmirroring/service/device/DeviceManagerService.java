/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.debugger.ohos.util.DeviceUtil
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector
 *  com.intellij.openapi.diagnostic.Logger
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.screenmirroring.service.device;

import com.huawei.deveco.debugger.ohos.util.DeviceUtil;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxItem;
import com.huawei.deveco.screenmirroring.common.model.DeviceInfo;
import com.intellij.openapi.diagnostic.Logger;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class DeviceManagerService {
    private static final Logger LOGGER = Logger.getInstance(DeviceManagerService.class);
    private static final int TIME_OUT = 30000;
    private final List<DeviceInfo> deviceList = new ArrayList<DeviceInfo>();
    private DeviceInfo currentDevice;

    private DeviceManagerService() {
    }

    public static DeviceManagerService getInstance() {
        return InstanceHolder.INSTANCE;
    }

    public CompletableFuture<List<DeviceInfo>> getDevicesAsync() {
        return CompletableFuture.supplyAsync(this::refreshDevices);
    }

    public synchronized List<DeviceInfo> refreshDevices() {
        Devices[] deviceIds = HarmonyDebugConnector.getHdcConnector().getDevices();
        ArrayList<DeviceInfo> newDevices = new ArrayList<DeviceInfo>();
        for (Devices device : deviceIds) {
            DeviceInfo deviceInfo = this.createDeviceInfo(device);
            newDevices.add(deviceInfo);
        }
        this.deviceList.clear();
        this.deviceList.addAll(newDevices);
        return this.deviceList;
    }

    public DeviceInfo createDeviceInfo(Devices device) {
        DeviceInfo deviceInfo = new DeviceInfo(device.getSerialNumber());
        deviceInfo.setDisplayName(device.getName());
        deviceInfo.setDevice(device);
        deviceInfo.setIcon(DeviceUtil.getIcon((Devices)device));
        return deviceInfo;
    }

    public void setCurrentDevice(@Nullable DeviceInfo device) {
        this.currentDevice = device;
    }

    @Nullable
    public DeviceInfo findDeviceById(@NotNull String deviceId) {
        if (deviceId == null) {
            DeviceManagerService.$$$reportNull$$$0(0);
        }
        return this.deviceList.stream().filter(device -> device.getDeviceId().equals(deviceId)).findFirst().orElse(null);
    }

    public boolean isHarmonyDevice(DeviceInfo deviceInfo) {
        if (deviceInfo == null) {
            return false;
        }
        Devices device = deviceInfo.getDevice();
        if (device == null) {
            return false;
        }
        return device.isHarmonyDevice();
    }

    public boolean isOnline(DeviceComboBoxItem curDevice) {
        if (!(curDevice instanceof DeviceInfo)) {
            return false;
        }
        DeviceInfo deviceInfo = (DeviceInfo)curDevice;
        Devices device = deviceInfo.getDevice();
        if (device == null) {
            return false;
        }
        return device.isOnline();
    }

    @Generated
    public DeviceInfo getCurrentDevice() {
        return this.currentDevice;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "deviceId", "com/huawei/deveco/screenmirroring/service/device/DeviceManagerService", "findDeviceById"));
    }

    private static final class InstanceHolder {
        private static final DeviceManagerService INSTANCE = new DeviceManagerService();

        private InstanceHolder() {
        }
    }
}

