/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice
 *  com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager
 *  com.huawei.deveco.insight.ohos.utils.ExecutableUtils
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  com.huawei.deveco.insight.ohos.utils.StringUtil
 */
package com.huawei.deveco.insight.ohos.ability.grpc;

import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.utils.ExecutableUtils;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import java.util.Locale;
import java.util.Optional;

public class HiProfilerManager {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(HiProfilerManager.class);
    private static volatile HiProfilerManager instance;
    private static final int FORWARD_PORT_RETRY_COUNT = 10;
    private final Integer devicePort = 50051;
    private Integer localPort = 10001;
    private Integer connectPort = 0;

    private HiProfilerManager() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static HiProfilerManager getInstance() {
        if (instance != null) return instance;
        Class<HiProfilerManager> clazz = HiProfilerManager.class;
        synchronized (HiProfilerManager.class) {
            if (instance != null) return instance;
            instance = new HiProfilerManager();
            // ** MonitorExit[var0] (shouldn't be in output)
            return instance;
        }
    }

    public boolean initHiprofiler(String deviceKey) {
        Optional device;
        LOGGER.info("Init hiprofiler. device: {}", new Object[]{StringUtil.anonymousString((String)deviceKey)});
        if (this.connectPort > 0) {
            this.shutDownHiProfiler(deviceKey);
        }
        if ((device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey)).isEmpty()) {
            LOGGER.warn("Init hiprofiler fail. Failed to get device.");
            return false;
        }
        if (!((IHarmonyDevice)device.get()).startHiProfiler().booleanValue()) {
            LOGGER.warn("Init hiprofiler fail. Failed to start hiprofiler.");
            return false;
        }
        if (!this.addForwardPort((IHarmonyDevice)device.get())) {
            LOGGER.warn("Init hiprofiler fail. Failed to add forward port.");
            return false;
        }
        return true;
    }

    public Integer getConnectPort() {
        return this.connectPort;
    }

    public void shutDownHiProfiler(String deviceKey) {
        LOGGER.info("Shut down hiprofiler. device: {}", new Object[]{StringUtil.anonymousString((String)deviceKey)});
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("Shut down hiprofiler fail. Failed to get device.");
            return;
        }
        if (!((IHarmonyDevice)device.get()).stopHiProfiler().booleanValue()) {
            LOGGER.warn("Failed to shut down hiprofiler.");
        }
        this.removeForwardPort((IHarmonyDevice)device.get());
    }

    private String creatAddFportString(Integer localPort, Integer devicePort) {
        String local = String.format(Locale.ENGLISH, "tcp:%s", localPort);
        String remote = String.format(Locale.ENGLISH, "tcp:%s", devicePort);
        return String.format(Locale.ENGLISH, "fport %s %s", local, remote);
    }

    private boolean addForwardPort(IHarmonyDevice device) {
        int retryCount = 10;
        while (retryCount > 0) {
            Integer port = this.getAvailablePort();
            if (ExecutableUtils.isPortOccupied((Integer)port).booleanValue()) {
                LOGGER.warn("the port {} is used, need assert next port.", new Object[]{port});
                continue;
            }
            LOGGER.info("add profiler forward port is {}", new Object[]{port});
            if (device.addForwardPort(this.creatAddFportString(port, this.devicePort)).booleanValue()) {
                this.connectPort = port;
                return true;
            }
            --retryCount;
        }
        return false;
    }

    private String creatRemoveFportString(Integer localPort, Integer devicePort) {
        String local = String.format(Locale.ENGLISH, "tcp:%s", localPort);
        String remote = String.format(Locale.ENGLISH, "tcp:%s", devicePort);
        return String.format(Locale.ENGLISH, "fport rm %s %s", local, remote);
    }

    private void removeForwardPort(IHarmonyDevice device) {
        if (this.connectPort > 0) {
            device.removeForwardPort(this.creatRemoveFportString(this.connectPort, this.devicePort));
            this.connectPort = 0;
        }
    }

    private Integer getAvailablePort() {
        Integer n = this.localPort;
        this.localPort = this.localPort + 1;
        if (this.localPort == 11001) {
            this.localPort = 10001;
        }
        if (ExecutableUtils.isPortOccupied((Integer)this.localPort).booleanValue()) {
            LOGGER.warn("the port {} is used, need assert next port.", new Object[]{this.localPort});
            return this.getAvailablePort();
        }
        return this.localPort;
    }
}

