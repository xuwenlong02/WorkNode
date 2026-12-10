/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.message.sdkmanager.v2.Context
 *  com.huawei.deveco.common.message.sdkmanager.v2.SdkInformation
 *  com.huawei.deveco.common.message.sdkmanager.v2.SdkPath
 *  com.huawei.deveco.common.message.sdkmanager.v2.SdkType
 *  com.huawei.deveco.common.message.sdkmanager.v2.TaskState
 *  com.huawei.deveco.common.message.sdkmanager.v2.ohos.OhSdkInstallListener
 *  com.huawei.deveco.common.message.sdkmanager.v2.ohos.OhSdkLocationChangeListener
 *  com.huawei.deveco.common.message.sdkmanager.v2.ohos.OhSdkUninstallListener
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.util.messages.MessageBusConnection
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.insight.ohos.ability.device;

import com.huawei.deveco.common.message.sdkmanager.v2.Context;
import com.huawei.deveco.common.message.sdkmanager.v2.SdkInformation;
import com.huawei.deveco.common.message.sdkmanager.v2.SdkPath;
import com.huawei.deveco.common.message.sdkmanager.v2.SdkType;
import com.huawei.deveco.common.message.sdkmanager.v2.TaskState;
import com.huawei.deveco.common.message.sdkmanager.v2.ohos.OhSdkInstallListener;
import com.huawei.deveco.common.message.sdkmanager.v2.ohos.OhSdkLocationChangeListener;
import com.huawei.deveco.common.message.sdkmanager.v2.ohos.OhSdkUninstallListener;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDeviceListener;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDevicesProvider;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.ThreadUtil;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.util.messages.MessageBusConnection;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Timer;
import java.util.TimerTask;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import org.jetbrains.annotations.NotNull;

public class OpenHarmonyDeviceMonitor {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(OpenHarmonyDeviceMonitor.class);
    private static final Timer TIMER = new Timer();
    private static volatile OpenHarmonyDeviceMonitor openHarmonyDeviceMonitor = null;
    private static final long DELAY_MILLIS = 1000L;
    private static final int DEVICE_SCAN_INTERVAL = 3000;
    private List<IHarmonyDeviceListener> deviceListeners = new CopyOnWriteArrayList<IHarmonyDeviceListener>();
    private Map<String, IHarmonyDevice> deviceMap = new ConcurrentHashMap<String, IHarmonyDevice>();
    private final ThreadPoolExecutor threadPoolExecutor = ThreadUtil.ThreadPool.getSingleThreadExecutor("OpenHarmony-Monitor");
    private MessageBusConnection messageBusConnection = ApplicationManager.getApplication().getMessageBus().connect();
    private TimerTask timerTask;

    private OpenHarmonyDeviceMonitor() {
        this.addSdkToolchainsInstallListener(this.messageBusConnection);
        this.addSdkChangeListener(this.messageBusConnection);
        this.addSdkToolchainsUninstallListener(this.messageBusConnection);
        this.addShutdownHook();
        this.start();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static OpenHarmonyDeviceMonitor getInstance() {
        if (openHarmonyDeviceMonitor != null) return openHarmonyDeviceMonitor;
        Class<OpenHarmonyDeviceMonitor> clazz = OpenHarmonyDeviceMonitor.class;
        synchronized (OpenHarmonyDeviceMonitor.class) {
            if (openHarmonyDeviceMonitor != null) return openHarmonyDeviceMonitor;
            openHarmonyDeviceMonitor = new OpenHarmonyDeviceMonitor();
            // ** MonitorExit[var0] (shouldn't be in output)
            return openHarmonyDeviceMonitor;
        }
    }

    private void addShutdownHook() {
        Runtime.getRuntime().addShutdownHook(new WindowShutdownHook("HookThread OpenHarmonyDeviceMonitor", this));
    }

    public void addDeviceChangeListener(IHarmonyDeviceListener listener) {
        this.deviceListeners.add(listener);
    }

    public void removeAllDeviceChangeListeners() {
        this.deviceListeners.clear();
    }

    public final void start() {
        LOGGER.info("OpenHarmony device monitor is start.");
        this.timerTask = new TimerTask(){

            @Override
            public void run() {
                OpenHarmonyDevicesProvider.scanHarmonyDevice();
                ArrayList<IHarmonyDevice> deviceList = new ArrayList<IHarmonyDevice>(OpenHarmonyDevicesProvider.getHarmonyDeviceMap().values());
                OpenHarmonyDeviceMonitor.this.deviceListeners.forEach(listener -> listener.updateDeviceMap(deviceList));
            }
        };
        TIMER.scheduleAtFixedRate(this.timerTask, 1000L, 3000L);
    }

    public void stop() {
        LOGGER.info("OpenHarmony device monitor is stop.");
        if (this.timerTask != null) {
            this.timerTask.cancel();
            this.timerTask = null;
        }
        if (this.messageBusConnection != null) {
            this.messageBusConnection.disconnect();
            this.messageBusConnection = null;
        }
        this.waitForExecutorOver();
        LOGGER.info("stop OpenHarmony device monitoring.");
        this.deviceListeners.forEach(IHarmonyDeviceListener::clearDeviceMap);
    }

    private void waitForExecutorOver() {
        CountDownLatch latch = new CountDownLatch(1);
        try {
            this.threadPoolExecutor.execute(latch::countDown);
        }
        catch (RejectedExecutionException e) {
            return;
        }
        try {
            if (!latch.await(500L, TimeUnit.MILLISECONDS)) {
                LOGGER.warn("wait for executor over timeout.");
            }
        }
        catch (InterruptedException e) {
            LOGGER.warn("wait for executor over interrupted.");
        }
    }

    private void addSdkToolchainsInstallListener(MessageBusConnection messageBusConnection) {
        messageBusConnection.subscribe(OhSdkInstallListener.TOPIC, context -> this.handleSdkInstall(context, "ohos"));
    }

    private void addSdkChangeListener(MessageBusConnection messageBusConnection) {
        messageBusConnection.subscribe(OhSdkLocationChangeListener.TOPIC, s -> this.handleSdkChangePath());
    }

    private void addSdkToolchainsUninstallListener(MessageBusConnection messageBusConnection) {
        messageBusConnection.subscribe(OhSdkUninstallListener.TOPIC, context -> {
            if (this.findMatchedSdk(TaskState.BEFORE_START, context)) {
                this.handleSdkUninstall(context);
            }
            if (this.findMatchedSdk(TaskState.COMPLETE, context) && OpenHarmonyDevicesProvider.getStartSdkToolChains() == null) {
                this.resetDevicesOffline();
            }
        });
    }

    private void handleSdkInstall(Context context, String providerId) {
        List sdkInfos = context.getSdkInfos(SdkPath.TOOLCHAINS);
        if (OpenHarmonyDevicesProvider.getStartSdkToolChains() == null) {
            this.resetDevicesOffline();
            return;
        }
        if (!providerId.equals(OpenHarmonyDevicesProvider.getStartSdkToolChains().getProviderId())) {
            return;
        }
        int apiVersion = 0;
        for (SdkInformation sdkInfo : sdkInfos) {
            apiVersion = sdkInfo.getApiVersion();
        }
        if (apiVersion >= OpenHarmonyDevicesProvider.getStartSdkToolChains().getApiVersion()) {
            LOGGER.info("Toolchains installed. log devices will be set to be offline.");
            this.resetDevicesOffline();
        }
    }

    private void handleSdkChangePath() {
        if (OpenHarmonyDevicesProvider.getStartSdkToolChains() != null && "ohos".equals(OpenHarmonyDevicesProvider.getStartSdkToolChains().getProviderId())) {
            LOGGER.info("SDK changed. devices will be set to be offline.");
            this.resetDevicesOffline();
        }
    }

    private void handleSdkUninstall(Context context) {
        if (OpenHarmonyDevicesProvider.getStartSdkToolChains() == null || !"ohos".equals(OpenHarmonyDevicesProvider.getStartSdkToolChains().getProviderId())) {
            return;
        }
        List sdkInfos = context.getSdkInfos(SdkPath.TOOLCHAINS);
        int apiVersion = 0;
        for (SdkInformation sdkInfo : sdkInfos) {
            apiVersion = sdkInfo.getApiVersion();
        }
        if (apiVersion == OpenHarmonyDevicesProvider.getStartSdkToolChains().getApiVersion()) {
            OpenHarmonyDevicesProvider.setStartSdkToolChains(null);
        }
    }

    private void resetDevicesOffline() {
        this.deviceListeners.forEach(IHarmonyDeviceListener::resetDevicesToOffline);
    }

    private boolean findMatchedSdk(TaskState taskState, Context context) {
        if (context.getTaskState() != taskState) {
            return false;
        }
        List sdkInfos = context.getSdkInfos(SdkPath.TOOLCHAINS);
        if (sdkInfos.isEmpty()) {
            return false;
        }
        for (SdkInformation sdkInfo : sdkInfos) {
            if (sdkInfo.getSdkType() != SdkType.OHOS) continue;
            return true;
        }
        return false;
    }

    private static class WindowShutdownHook
    extends Thread {
        private final OpenHarmonyDeviceMonitor deviceMonitor;

        public WindowShutdownHook(@NotNull String name, OpenHarmonyDeviceMonitor deviceMonitor) {
            if (name == null) {
                WindowShutdownHook.$$$reportNull$$$0(0);
            }
            super(name);
            this.deviceMonitor = deviceMonitor;
        }

        @Override
        public void run() {
            if (this.deviceMonitor != null) {
                this.deviceMonitor.stop();
            }
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "name", "com/huawei/deveco/insight/ohos/ability/device/OpenHarmonyDeviceMonitor$WindowShutdownHook", "<init>"));
        }
    }
}

