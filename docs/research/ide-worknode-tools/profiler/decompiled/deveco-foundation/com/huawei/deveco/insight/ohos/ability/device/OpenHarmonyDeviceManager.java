/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.gson.Gson
 *  com.intellij.ui.jcef.JBCefBrowserBase
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.insight.ohos.ability.device;

import com.google.gson.Gson;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDeviceListener;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceMonitor;
import com.huawei.deveco.insight.ohos.common.ProjectContext;
import com.huawei.deveco.insight.ohos.model.dto.Device;
import com.huawei.deveco.insight.ohos.service.common.AppProcessService;
import com.huawei.deveco.insight.ohos.service.frame.RsTreeReplayService;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import com.intellij.ui.jcef.JBCefBrowserBase;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.locks.Lock;
import java.util.concurrent.locks.ReentrantLock;
import org.jetbrains.annotations.NotNull;

public final class OpenHarmonyDeviceManager {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(OpenHarmonyDeviceManager.class);
    private static volatile OpenHarmonyDeviceManager openHarmonyDeviceManager = null;
    private static final Map<String, OpenHarmonyDevice> DEVICE_MAP = new ConcurrentHashMap<String, OpenHarmonyDevice>();
    private static final Map<String, IHarmonyDevice.Status> DEVICE_STATUS_MAP = new ConcurrentHashMap<String, IHarmonyDevice.Status>();
    private final Lock fairLock = new ReentrantLock(true);

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static OpenHarmonyDeviceManager getInstance() {
        if (openHarmonyDeviceManager != null) return openHarmonyDeviceManager;
        Class<OpenHarmonyDeviceManager> clazz = OpenHarmonyDeviceManager.class;
        synchronized (OpenHarmonyDeviceManager.class) {
            if (openHarmonyDeviceManager != null) return openHarmonyDeviceManager;
            openHarmonyDeviceManager = new OpenHarmonyDeviceManager();
            // ** MonitorExit[var0] (shouldn't be in output)
            return openHarmonyDeviceManager;
        }
    }

    public Optional<IHarmonyDevice> getDeviceByKey(@NotNull String deviceKey) {
        if (deviceKey == null) {
            OpenHarmonyDeviceManager.$$$reportNull$$$0(0);
        }
        OpenHarmonyDevice openHarmonyDevice = DEVICE_MAP.get(deviceKey);
        return Optional.ofNullable(openHarmonyDevice);
    }

    public Optional<OpenHarmonyDevice> getDevice(String deviceKey) {
        OpenHarmonyDevice openHarmonyDevice = DEVICE_MAP.get(deviceKey);
        if (openHarmonyDevice == null) {
            return Optional.empty();
        }
        return Optional.of(openHarmonyDevice);
    }

    public List<Device> getAllDeviceInfo() {
        ArrayList<Device> resDeviceList = new ArrayList<Device>();
        DEVICE_MAP.forEach((key, value) -> resDeviceList.add(value.getDeviceInfo()));
        return resDeviceList;
    }

    public void registerListener() {
        LOGGER.info("OpenHarmonyDeviceManager[{}] register device monitor listener", this);
        OpenHarmonyDeviceMonitor.getInstance().addDeviceChangeListener(new OpenHarmonyDeviceMonitorListener());
    }

    private void deviceConnected(IHarmonyDevice device) {
        if (!(device instanceof OpenHarmonyDevice)) {
            LOGGER.info("device[{}] is not openharmony device.", StringUtil.anonymousString(device.getSerialNumber()));
        }
        String jsonStr = new Gson().toJson((Object)device.getDeviceInfo());
        jsonStr = jsonStr.replace("'", "\\'");
        String command = String.format(Locale.ENGLISH, "window.deviceCallback(JSON.stringify(%s));", jsonStr);
        Optional.ofNullable(ProjectContext.getJbCefBrowser()).map(JBCefBrowserBase::getCefBrowser).ifPresent(cefBrowser -> cefBrowser.executeJavaScript(command, cefBrowser.getURL(), 0));
        LOGGER.info("device[{}] is connected.", StringUtil.anonymousString(device.getSerialNumber()));
    }

    private void deviceDisconnected(IHarmonyDevice device) {
        String deviceKey;
        Optional<OpenHarmonyDevice> optDevice;
        if (!(device instanceof OpenHarmonyDevice)) {
            LOGGER.info("device[{}] is not openharmony device.", StringUtil.anonymousString(device.getSerialNumber()));
        }
        if ((optDevice = this.getDevice(deviceKey = device.getSerialNumber())).isEmpty()) {
            LOGGER.warn("No device[{}] found in map, and it is disconnected.", StringUtil.anonymousString(deviceKey));
            return;
        }
        if (!device.stopSysEventRecord()) {
            LOGGER.warn("OpenHarmony device [{}] deviceDisconnected, stopSysEventRecord failed", StringUtil.anonymousString(deviceKey));
        }
        String jsonStr = new Gson().toJson((Object)Device.builder().deviceKey(device.getSerialNumber()).status(device.getStatus().getValue()).build());
        jsonStr = jsonStr.replace("'", "\\'");
        String command = String.format(Locale.ENGLISH, "window.deviceCallback(JSON.stringify(%s));", jsonStr);
        Optional.ofNullable(ProjectContext.getJbCefBrowser()).map(JBCefBrowserBase::getCefBrowser).ifPresent(cefBrowser -> cefBrowser.executeJavaScript(command, cefBrowser.getURL(), 0));
        LOGGER.info("device[{}] is disconnected.", StringUtil.anonymousString(device.getSerialNumber()));
        DEVICE_MAP.remove(device.getId());
        DEVICE_STATUS_MAP.remove(device.getId());
        if (Objects.equals(deviceKey, AppProcessService.getInstance().getSelectedDeviceKey())) {
            AppProcessService.getInstance().stopProcessMonitorAll();
        }
        AppProcessService.getInstance().stopApplicationMonitor(deviceKey, true);
        RsTreeReplayService.getInstance().clearRsTreeRecordDataWhenRecordDeviceOff(deviceKey);
    }

    private void deviceChanged(IHarmonyDevice newDevice) {
        if (!(newDevice instanceof OpenHarmonyDevice)) {
            LOGGER.info("device[{}] is not openharmony device.", StringUtil.anonymousString(newDevice.getSerialNumber()));
        }
        LOGGER.info("device[{}] status change to {}.", new Object[]{StringUtil.anonymousString(newDevice.getSerialNumber()), newDevice.getStatus()});
        String jsonStr = new Gson().toJson((Object)newDevice.getDeviceInfo());
        jsonStr = jsonStr.replace("'", "\\'");
        String command = String.format(Locale.ENGLISH, "window.deviceCallback(JSON.stringify(%s));", jsonStr);
        Optional.ofNullable(ProjectContext.getJbCefBrowser()).map(JBCefBrowserBase::getCefBrowser).ifPresent(cefBrowser -> cefBrowser.executeJavaScript(command, cefBrowser.getURL(), 0));
        LOGGER.info("device[{}] is changed. Status change to {}", new Object[]{StringUtil.anonymousString(newDevice.getSerialNumber()), newDevice.getStatus()});
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "deviceKey", "com/huawei/deveco/insight/ohos/ability/device/OpenHarmonyDeviceManager", "getDeviceByKey"));
    }

    private class OpenHarmonyDeviceMonitorListener
    implements IHarmonyDeviceListener {
        private OpenHarmonyDeviceMonitorListener() {
        }

        private void findAndUpdateDevices(List<IHarmonyDevice> deviceList, List<String> notFoundDevices) {
            for (IHarmonyDevice device : deviceList) {
                if (!(device instanceof OpenHarmonyDevice)) continue;
                OpenHarmonyDevice ohDevice = (OpenHarmonyDevice)device;
                Optional<IHarmonyDevice> optDeviceInMap = this.findDevice(ohDevice.getId());
                if (optDeviceInMap.isEmpty()) {
                    if (this.isSocketNotConnected(ohDevice)) continue;
                    DEVICE_MAP.put(ohDevice.getId(), ohDevice);
                    DEVICE_STATUS_MAP.put(ohDevice.getId(), ohDevice.getStatus());
                    if (ohDevice.getStatus() == IHarmonyDevice.Status.ONLINE) {
                        OpenHarmonyDeviceManager.this.deviceConnected(ohDevice);
                        continue;
                    }
                    OpenHarmonyDeviceManager.this.deviceDisconnected(ohDevice);
                    continue;
                }
                IHarmonyDevice deviceInMap = optDeviceInMap.get();
                IHarmonyDevice.Status deviceInStatusMap = DEVICE_STATUS_MAP.get(ohDevice.getId());
                if (deviceInStatusMap != ohDevice.getStatus()) {
                    boolean isOnline;
                    LOGGER.info("deviceInStatusMap is {}, device status is {}", deviceInStatusMap.toString(), ohDevice.getStatus().toString());
                    boolean bl = isOnline = ohDevice.getStatus() == IHarmonyDevice.Status.ONLINE;
                    if (isOnline && !this.isSocketNotConnected(ohDevice)) {
                        OpenHarmonyDeviceManager.this.deviceChanged(ohDevice);
                    } else {
                        if (isOnline) continue;
                        OpenHarmonyDeviceManager.this.deviceDisconnected(deviceInMap);
                    }
                    DEVICE_MAP.put(ohDevice.getId(), ohDevice);
                    DEVICE_STATUS_MAP.put(ohDevice.getId(), ohDevice.getStatus());
                }
                notFoundDevices.remove(ohDevice.getId());
            }
        }

        private void updateNotFoundDevicesStatus(List<String> notFoundDevices) {
            for (String name : notFoundDevices) {
                IHarmonyDevice device = DEVICE_MAP.get(name);
                IHarmonyDevice.Status status = DEVICE_STATUS_MAP.get(name);
                if (status != IHarmonyDevice.Status.ONLINE) continue;
                DEVICE_STATUS_MAP.put(name, IHarmonyDevice.Status.OFFLINE);
                device.setStatus(IHarmonyDevice.Status.OFFLINE);
                OpenHarmonyDeviceManager.this.deviceDisconnected(device);
            }
        }

        /*
         * WARNING - Removed try catching itself - possible behaviour change.
         */
        @Override
        public void updateDeviceMap(@NotNull List<IHarmonyDevice> deviceList) {
            if (deviceList == null) {
                OpenHarmonyDeviceMonitorListener.$$$reportNull$$$0(0);
            }
            OpenHarmonyDeviceManager.this.fairLock.lock();
            try {
                ArrayList<String> notFoundDevices = new ArrayList<String>();
                for (Map.Entry<String, OpenHarmonyDevice> device : DEVICE_MAP.entrySet()) {
                    notFoundDevices.add(device.getKey());
                }
                this.findAndUpdateDevices(deviceList, notFoundDevices);
                this.updateNotFoundDevicesStatus(notFoundDevices);
            }
            finally {
                OpenHarmonyDeviceManager.this.fairLock.unlock();
            }
        }

        @Override
        public void clearDeviceMap() {
            DEVICE_MAP.clear();
            DEVICE_STATUS_MAP.clear();
        }

        @Override
        public void resetDevicesToOffline() {
            for (Map.Entry<String, OpenHarmonyDevice> entry : DEVICE_MAP.entrySet()) {
                IHarmonyDevice device = entry.getValue();
                String name = entry.getKey();
                device.setStatus(IHarmonyDevice.Status.OFFLINE);
                DEVICE_STATUS_MAP.put(name, IHarmonyDevice.Status.OFFLINE);
                OpenHarmonyDeviceManager.this.deviceDisconnected(device);
            }
        }

        private Optional<IHarmonyDevice> findDevice(String deviceKey) {
            Optional<IHarmonyDevice> result = Optional.empty();
            for (Map.Entry<String, OpenHarmonyDevice> entry : DEVICE_MAP.entrySet()) {
                IHarmonyDevice device = entry.getValue();
                if (!device.getId().equals(deviceKey)) continue;
                result = Optional.of(device);
                break;
            }
            return result;
        }

        private boolean isSocketNotConnected(OpenHarmonyDevice device) {
            return !device.isSocketConnected();
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "deviceList", "com/huawei/deveco/insight/ohos/ability/device/OpenHarmonyDeviceManager$OpenHarmonyDeviceMonitorListener", "updateDeviceMap"));
        }
    }
}

