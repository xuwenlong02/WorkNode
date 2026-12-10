/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  lombok.Generated
 */
package com.huawei.deveco.screenmirroring.service.device;

import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxItem;
import com.huawei.deveco.screenmirroring.common.model.DeviceInfo;
import com.huawei.deveco.screenmirroring.service.device.DeviceManagerService;
import com.huawei.deveco.screenmirroring.ui.component.DeviceComboBoxModel;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.TimerTask;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import javax.swing.ComboBoxModel;
import javax.swing.JComboBox;
import lombok.Generated;

public class DeviceMonitor {
    private static final Logger LOGGER = Logger.getInstance(DeviceMonitor.class);
    private static DeviceMonitor instance = null;
    private static final long INTERVAL_TIME = 1000L;
    private static HarmonyDebugConnector connector;
    private static int port;
    private ScheduledExecutorService executor;
    private final List<JComboBox<DeviceComboBoxItem>> deviceListener = new CopyOnWriteArrayList<JComboBox<DeviceComboBoxItem>>();

    private DeviceMonitor() {
        connector = HarmonyDebugConnector.getHdcConnector();
        LOGGER.info("DeviceMonitor initialized");
    }

    public static DeviceMonitor getInstance() {
        DeviceMonitor.startDeviceListener();
        return instance;
    }

    private static void startDeviceListener() {
        if (instance != null) {
            return;
        }
        instance = new DeviceMonitor();
        DeviceMonitor.instance.executor = AppExecutorUtil.getAppScheduledExecutorService();
        DeviceMonitor.instance.executor.scheduleWithFixedDelay(new TimerTask(){

            @Override
            public void run() {
                instance.updateDevice();
            }
        }, 1000L, 1000L, TimeUnit.MILLISECONDS);
    }

    private void updateDevice() {
        if (connector == null) {
            connector = HarmonyDebugConnector.getHdcConnector();
            if (connector == null) {
                return;
            }
            port = connector.getSocketAddress().getPort();
            LOGGER.info(String.format(Locale.ENGLISH, "Connector initialized, port: %s", port));
        }
        ArrayList<Devices> currentDeviceList = new ArrayList<Devices>(List.of(connector.getDevices()));
        currentDeviceList.iterator().forEachRemaining(this::updateDeviceComboBox);
    }

    public void addDeviceListener(JComboBox<DeviceComboBoxItem> deviceComboBox) {
        this.deviceListener.add(deviceComboBox);
    }

    public void removeDeviceListener(JComboBox<DeviceComboBoxItem> deviceComboBox) {
        this.deviceListener.remove(deviceComboBox);
    }

    private void updateDeviceComboBox(Devices device) {
        if (device == null || device.isOnline() && !device.isHarmonyDevice()) {
            return;
        }
        String version = device.getSoftwareVersion();
        if (version != null && version.startsWith("emulator")) {
            return;
        }
        String deviceType = device.getDeviceType();
        if (deviceType != null && deviceType.contains("wearable")) {
            return;
        }
        block0: for (JComboBox<DeviceComboBoxItem> deviceComboBox : this.deviceListener) {
            ComboBoxModel<DeviceComboBoxItem> comboBoxModel = deviceComboBox.getModel();
            if (!(comboBoxModel instanceof DeviceComboBoxModel)) continue;
            DeviceComboBoxModel model = (DeviceComboBoxModel)comboBoxModel;
            for (int i = 0; i < model.getSize(); ++i) {
                if (this.updateOldDevice(i, device, model, deviceComboBox)) continue block0;
            }
            this.insertDevice(device, deviceComboBox, model);
        }
    }

    private boolean updateOldDevice(int index, Devices newDevice, DeviceComboBoxModel model, JComboBox<DeviceComboBoxItem> deviceComboBox) {
        Object e = model.getElementAt(index);
        if (!(e instanceof DeviceInfo)) {
            return false;
        }
        DeviceInfo oldDevice = (DeviceInfo)e;
        if (!oldDevice.getDeviceId().equals(newDevice.getSerialNumber())) {
            return false;
        }
        if (!newDevice.isOnline()) {
            LOGGER.info(String.format(Locale.ENGLISH, "Device offline, removing: %s", oldDevice.getDeviceId()));
            ApplicationManager.getApplication().invokeAndWait(() -> {
                deviceComboBox.hidePopup();
                model.removeItemAt(index);
            });
            this.notifyDeviceDisconnected();
        }
        return true;
    }

    private void insertDevice(Devices device, JComboBox<DeviceComboBoxItem> deviceComboBox, DeviceComboBoxModel model) {
        if (device.isOnline()) {
            String name = device.getName();
            if (name == null || name.isEmpty() || name.startsWith("null")) {
                LOGGER.info(String.format(Locale.ENGLISH, "Device name is null, skipping: %s", device.getName()));
                return;
            }
            DeviceInfo deviceInfo = DeviceManagerService.getInstance().createDeviceInfo(device);
            ApplicationManager.getApplication().invokeAndWait(() -> {
                deviceComboBox.hidePopup();
                model.addItem(deviceInfo);
            });
        }
    }

    private void notifyDeviceDisconnected() {
    }

    @Generated
    public static HarmonyDebugConnector getConnector() {
        return connector;
    }

    @Generated
    public static int getPort() {
        return port;
    }

    static {
        port = -1;
    }
}

