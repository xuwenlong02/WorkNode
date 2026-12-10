/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.debugger.ohos.util.DeviceUtil
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector
 *  com.huawei.deveco.hdclib.ohos.utils.HdcUtil$VersionException
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.NewOhosDeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.OhosDeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.SandboxUtil;
import com.huawei.deveco.debugger.explorer.ui.DeviceComboBox;
import com.huawei.deveco.debugger.ohos.util.DeviceUtil;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.hdclib.ohos.utils.HdcUtil;
import com.intellij.openapi.diagnostic.Logger;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

public class DeviceMonitor {
    private static final Logger LOGGER = Logger.getInstance(DeviceMonitor.class);
    private static final long INTERVAL_TIME = 1000L;
    private static final List<DeviceComboBox> comboBoxList = new CopyOnWriteArrayList<DeviceComboBox>();
    private static List<DeviceEntry> deviceList = new CopyOnWriteArrayList<DeviceEntry>();
    private static ScheduledExecutorService executor;

    public static synchronized void startDeviceMonitor(DeviceComboBox deviceComboBox) {
        comboBoxList.add(deviceComboBox);
        if (executor != null) {
            return;
        }
        executor = Executors.newSingleThreadScheduledExecutor();
        executor.scheduleWithFixedDelay(() -> {
            try {
                DeviceMonitor.updateDeviceEntry();
            }
            catch (HdcUtil.VersionException e) {
                LOGGER.warn((Throwable)e);
            }
        }, 1000L, 1000L, TimeUnit.MILLISECONDS);
    }

    public static void stopDeviceMonitor(DeviceComboBox deviceComboBox) {
        comboBoxList.remove(deviceComboBox);
        if (comboBoxList.isEmpty() && executor != null) {
            executor.shutdown();
            executor = null;
        }
    }

    private static void updateDeviceEntry() {
        HarmonyDebugConnector connector = HarmonyDebugConnector.getHdcConnector();
        if (connector == null) {
            return;
        }
        Devices[] devices = connector.getDevices();
        if (devices == null || devices.length == 0) {
            for (DeviceComboBox deviceComboBox : comboBoxList) {
                deviceComboBox.updateDevices(List.of());
            }
            deviceList = List.of();
            return;
        }
        ArrayList<DeviceEntry> newDevices = new ArrayList<DeviceEntry>();
        for (Devices device : devices) {
            if (!device.isOnline()) continue;
            boolean isExist = false;
            for (DeviceEntry deviceEntry : deviceList) {
                if (!deviceEntry.getDevice().equals(device)) continue;
                isExist = true;
                deviceEntry.setName(device.getName());
                newDevices.add(deviceEntry);
                break;
            }
            if (isExist) continue;
            OhosDeviceEntry deviceEntry = SandboxUtil.isUseNewOhosDeviceEntry(device) ? new NewOhosDeviceEntry(device) : new OhosDeviceEntry(device);
            deviceEntry.setIcon(DeviceUtil.getIcon((Devices)device));
            newDevices.add(deviceEntry);
        }
        deviceList = newDevices;
        for (DeviceComboBox deviceComboBox : comboBoxList) {
            deviceComboBox.updateDevices(newDevices);
        }
    }
}

