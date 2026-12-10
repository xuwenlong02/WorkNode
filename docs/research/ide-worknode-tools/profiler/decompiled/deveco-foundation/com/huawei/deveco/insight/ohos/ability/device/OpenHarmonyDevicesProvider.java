/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.debugger.ohos.util.PathUtil
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector
 *  com.huawei.deveco.sdkmanager.core.domain.Component
 *  lombok.Generated
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.insight.ohos.ability.device;

import com.huawei.deveco.debugger.ohos.util.PathUtil;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.sdkmanager.core.domain.Component;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import lombok.Generated;
import org.jetbrains.annotations.Nullable;

public class OpenHarmonyDevicesProvider {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(OpenHarmonyDeviceManager.class);
    private static final Map<String, IHarmonyDevice> harmonyDeviceMap = new ConcurrentHashMap<String, IHarmonyDevice>();
    private static volatile Component startSdkToolChains;
    private static volatile String softwareVersion;

    public static void setStartSdkToolChains(@Nullable Component startSdkToolChains) {
        OpenHarmonyDevicesProvider.startSdkToolChains = startSdkToolChains;
    }

    public static void scanHarmonyDevice() {
        startSdkToolChains = PathUtil.getLatestSdkToolChains();
        HarmonyDebugConnector connector = HarmonyDebugConnector.getHdcConnector();
        if (connector == null) {
            LOGGER.warn("Failed to get hdc connector, connector is empty.");
            return;
        }
        Devices[] devices = connector.getDevices();
        if (devices == null) {
            LOGGER.warn("Failed to get devices, devices is null.");
            return;
        }
        ArrayList<IHarmonyDevice> harmonyDevices = new ArrayList<IHarmonyDevice>();
        for (Devices device : devices) {
            if (!device.isOnline() || device.getSoftwareVersion() == null || device.getSoftwareVersion().contains("emulator")) continue;
            softwareVersion = device.getSoftwareVersion();
            IHarmonyDevice oldHarmonyDevice = harmonyDeviceMap.get(device.getSerialNumber());
            OpenHarmonyDevicesProvider.refreshDevice(oldHarmonyDevice, device, harmonyDevices);
        }
        HashMap newMap = new HashMap();
        harmonyDevices.forEach(harmonyDevice -> newMap.put(harmonyDevice.getSerialNumber(), harmonyDevice));
        harmonyDeviceMap.clear();
        harmonyDeviceMap.putAll(newMap);
    }

    public static Map<String, IHarmonyDevice> getHarmonyDeviceMap() {
        return Collections.unmodifiableMap(harmonyDeviceMap);
    }

    private static void refreshDevice(IHarmonyDevice oldHarmonyDevice, Devices device, List<IHarmonyDevice> harmonyDevices) {
        if (oldHarmonyDevice != null && oldHarmonyDevice.getStatus() == IHarmonyDevice.Status.ONLINE) {
            if (oldHarmonyDevice.getHarmonyDevice() != device) {
                LOGGER.info("refresh harmonyDevice instance");
                oldHarmonyDevice.setHarmonyDevice(device);
            }
            harmonyDevices.add(oldHarmonyDevice);
        } else {
            OpenHarmonyDevice harmonyDevice = new OpenHarmonyDevice(device);
            harmonyDevices.add(harmonyDevice);
        }
    }

    @Generated
    public static Component getStartSdkToolChains() {
        return startSdkToolChains;
    }

    @Generated
    public static String getSoftwareVersion() {
        return softwareVersion;
    }
}

