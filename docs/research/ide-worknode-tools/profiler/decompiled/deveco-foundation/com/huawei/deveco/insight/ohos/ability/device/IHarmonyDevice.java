/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.hdclib.ohos.devices.DebugClient
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 */
package com.huawei.deveco.insight.ohos.ability.device;

import com.huawei.deveco.hdclib.ohos.devices.DebugClient;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.insight.ohos.model.bo.DeviceProcess;
import com.huawei.deveco.insight.ohos.model.dto.Device;
import com.huawei.deveco.insight.ohos.model.dto.HiPerfPath;
import com.huawei.deveco.insight.ohos.model.dto.HiTracePath;
import com.huawei.deveco.insight.ohos.model.dto.RedundantETSFilePath;
import com.huawei.deveco.insight.ohos.model.dto.request.LifeCycleEventQueryDto;
import com.huawei.deveco.insight.ohos.model.dto.request.sysevent.KeyEventQueryRequest;
import com.huawei.deveco.insight.ohos.model.vo.AbnormalData;
import com.huawei.deveco.insight.ohos.model.vo.KeyEventVo;
import com.huawei.deveco.insight.ohos.model.vo.LifeCycleEventVo;
import java.util.List;
import java.util.Optional;

public interface IHarmonyDevice
extends Comparable<IHarmonyDevice> {
    public Devices getHarmonyDevice();

    public void setHarmonyDevice(Devices var1);

    public Category getCategory();

    public Type getDeviceType();

    public boolean isHarmonyDevice();

    public String getName();

    public String getId();

    public String getSerialNumber();

    public ConnectType getConnectType();

    public Status getStatus();

    public void setStatus(Status var1);

    public Device getDeviceInfo();

    public boolean isSocketConnected();

    public String getCpuAbi();

    public String getHiTraceTimeMsg();

    public String getApiVersion();

    public String getProductBrand();

    public void setProductBrand();

    public void setProductModel();

    public void setProductName();

    public void setCpuAbi(String var1);

    public void setApiVersion(String var1);

    public void setName(String var1);

    public void setCategory(Category var1);

    public List<DeviceProcess> getProcessList();

    public Boolean addForwardPort(String var1);

    public Boolean removeForwardPort(String var1);

    public Boolean wakeUpProcess(long var1);

    public boolean attachProcess(String var1);

    public boolean detachProcess(String var1);

    public Optional<DebugClient> getDebugClient(String var1);

    public Optional<DebugClient> getAppClient(String var1);

    public boolean isSockListening(long var1, String var3);

    public String getRomImageVersion();

    public Boolean startHiProfiler();

    public Boolean stopHiProfiler();

    public Boolean stopHiPerfProcess();

    public Boolean startHiPerfRecord(Integer var1, int var2);

    public Boolean startHiPerfLaunchRecord(String var1, String var2);

    public Boolean stopHiPerfRecord(Integer var1, HiPerfPath var2);

    public Boolean sendFile(String var1, String var2);

    public Boolean receiveFile(String var1, String var2);

    public Boolean deleteFile(String var1);

    public Boolean nativeHookCmd();

    public Boolean isOnline();

    public boolean isStartSysEvent();

    public String getCurrentAbilityName(String var1);

    public List<LifeCycleEventVo> queryAbilityEvent(LifeCycleEventQueryDto var1);

    public void startQueryAbilityEvent(LifeCycleEventQueryDto var1);

    public List<KeyEventVo> queryKeyEvent(KeyEventQueryRequest var1);

    public List<AbnormalData> queryEnergyAnomalyEvent(long var1, long var3);

    public boolean stopSysEventRecord();

    public boolean startSysEventRecord(String var1, String var2);

    public Boolean startHiTraceRecord();

    public Boolean stopHiTraceRecord(HiTracePath var1);

    public String getThreadName(int var1, int var2);

    public boolean startGpu(String var1);

    public boolean stopGpu();

    public byte queryGpuUsage(String var1);

    public String getAppInfo(String var1);

    public void stopApp(String var1);

    public String getAppStartUpResult(String var1, String var2, String var3, String var4);

    public Optional<String> startProcess(String var1, String var2, String var3, String var4);

    public Optional<String> findProcess(String var1);

    public void checkIsStartFtrace();

    public String dumpAbilityMission();

    public boolean initHiProfilerPlugin();

    public List<String> queryPlugins();

    public boolean setArkUiTraceParamState(boolean var1);

    public boolean getArkUiTraceParamState();

    public boolean setUserEventTraceParamStats(boolean var1);

    public boolean getUserEventTraceParamStats();

    public boolean setXpowerTraceStats(boolean var1);

    public boolean setPerfMonitorTraceParamStats(boolean var1);

    public boolean getPerfMonitorTraceParamStats();

    public boolean setConcurrencyTraceParamStats(boolean var1);

    public boolean getConcurrencyTraceParamStats();

    public String getTimeSnapshot();

    public String getInstalledApplications();

    public String getRunningSystemApplications();

    public Optional<String> getSpawn();

    public Optional<String> getApplication(String var1);

    public Optional<String> getApplicationDebugInfo(String var1);

    public Optional<String> getAppProvisionType(String var1);

    public Optional<String> getAppProfileable(String var1);

    public Optional<String> getApplicationTypeInfo(String var1);

    public void refreshVariable();

    public boolean takeScreenshot(String var1);

    public boolean setRenderProfilerServiceEnable(boolean var1);

    public boolean setScreenAlwaysOn(boolean var1);

    public boolean setWebDebugTraceEnable(boolean var1);

    public Optional<String> queryProcessInfoByPid(Integer var1);

    public Optional<String> getProcessMaps(Integer var1);

    public boolean enableAnalyzerRedundantFile(int var1);

    public boolean disableAnalyzerRedundantFile(String var1, RedundantETSFilePath var2);

    public boolean setComponentAnimationTraceParam(boolean var1);

    public String getComponentAnimationParamState();

    public int enableGpuCounters(Integer var1, Integer var2);

    public boolean disableGpuCounters();

    public List<String> getForegroundApplications();

    public static enum Type {
        PHONE,
        PAD,
        WATCH,
        GLASSES,
        BOARD,
        OTHER;

    }

    public static enum Status {
        ONLINE("Online"),
        OFFLINE("Offline");

        private final String value;

        private Status(String value) {
            this.value = value;
        }

        public String getValue() {
            return this.value;
        }

        public String toString() {
            return this.value;
        }
    }

    public static enum ConnectType {
        USB,
        TCP;

    }

    public static enum Category {
        OHOS,
        HOS;

    }
}

