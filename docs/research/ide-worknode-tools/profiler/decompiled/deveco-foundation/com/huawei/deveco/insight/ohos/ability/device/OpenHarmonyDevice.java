/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.hdclib.ohos.client.CanCancelReceiver
 *  com.huawei.deveco.hdclib.ohos.devices.DebugClient
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.intellij.openapi.application.ApplicationManager
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.insight.ohos.ability.device;

import com.huawei.deveco.hdclib.ohos.client.CanCancelReceiver;
import com.huawei.deveco.hdclib.ohos.devices.DebugClient;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.insight.ohos.ability.device.AbstractHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.constant.Constant;
import com.huawei.deveco.insight.ohos.common.constant.DeviceProcessConstants;
import com.huawei.deveco.insight.ohos.common.constant.FrameConstants;
import com.huawei.deveco.insight.ohos.common.enums.HiPerfEventType;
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
import com.huawei.deveco.insight.ohos.service.config.CustomConfigService;
import com.huawei.deveco.insight.ohos.service.event.SysEventMessageService;
import com.huawei.deveco.insight.ohos.service.gpu.GpuDataCacheManager;
import com.huawei.deveco.insight.ohos.service.receiver.ProcessOutputReceiver;
import com.huawei.deveco.insight.ohos.service.receiver.StartHiperfLaunchReceiver;
import com.huawei.deveco.insight.ohos.utils.DocumentUtils;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.NumberUtil;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import com.huawei.deveco.insight.ohos.utils.ThreadUtil;
import com.intellij.openapi.application.ApplicationManager;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.TimeoutException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;

public final class OpenHarmonyDevice
extends AbstractHarmonyDevice {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(OpenHarmonyDevice.class);
    private static final DateTimeFormatter TRACE_TIME_SUFFIX = DateTimeFormatter.ofPattern("yyyyMMddHHmmss");
    private static final Pattern PATTERN_ARK_COMMAND = Pattern.compile("@(.+)$");
    private static final Pattern PATTERN_GPU_COUNTERS_COMMAND = Pattern.compile("(?i)pid\\s*=\\s*(\\d+)");
    private static final Integer EXECUTE_CMD_TIME_OUT = 3000;
    private static final Integer EXECUTE_START_CMD_TIME_OUT = 20000;
    private static final int MAX_RETRY_TIME = 3;
    private static final Integer CHECK_HIPROFILER_TIME_OUT = 2000;
    private static final Integer CHECK_HIPROFILER_INTERVAL = 200;
    private static final String CURRENT_MISSION_LISTS = "current mission lists";
    private ProcessOutputReceiver receiver;
    private StartHiperfLaunchReceiver hiperfLaunchReceiver;
    private boolean isGpuRecordStart;
    private String dumpAbilityCommand;
    private List<String> pluginList;
    private Boolean isSupportLocalHandleRecord;

    public OpenHarmonyDevice(@NotNull Devices device) {
        if (device == null) {
            OpenHarmonyDevice.$$$reportNull$$$0(0);
        }
        this.isGpuRecordStart = false;
        this.dumpAbilityCommand = "hidumper -s WindowManagerService -a -a";
        this.harmonyDevice = device;
        this.name = device.getName();
        this.id = device.getSerialNumber();
        this.serialNumber = device.getSerialNumber();
        this.isHarmonyDevice = "HUAWEI".equals(this.productBrand);
    }

    @Override
    public void refreshVariable() {
        this.name = this.harmonyDevice.getName();
        this.id = this.harmonyDevice.getSerialNumber();
        this.serialNumber = this.harmonyDevice.getSerialNumber();
    }

    @Override
    public IHarmonyDevice.Category getCategory() {
        return IHarmonyDevice.Category.OHOS;
    }

    @Override
    public IHarmonyDevice.Type getDeviceType() {
        return this.type;
    }

    @Override
    public boolean isHarmonyDevice() {
        if (this.productBrand == null) {
            this.setProductBrand();
        }
        return "HUAWEI".equals(this.productBrand);
    }

    @Override
    public IHarmonyDevice.Status getStatus() {
        if (this.harmonyDevice != null) {
            this.status = this.harmonyDevice.isOnline() ? IHarmonyDevice.Status.ONLINE : IHarmonyDevice.Status.OFFLINE;
        }
        return this.status;
    }

    @Override
    public Device getDeviceInfo() {
        this.refreshVariable();
        return Device.builder().deviceKey(this.harmonyDevice.getSerialNumber()).status(this.getStatus().getValue()).connectType(this.harmonyDevice.getSerialNumber().contains(".") ? "WIFI" : "USB").category("harmony").cpuAbi(this.getDeviceCpuAbiType()).apiVersion(this.harmonyDevice.getApiVersion()).deviceName(this.harmonyDevice.getDeviceName()).productModel(this.getProductModel()).productName(this.getProductName()).deviceType(this.harmonyDevice.getDeviceType()).softwareVersion(this.harmonyDevice.getSoftwareVersion()).productBrand(this.productBrand).isSupportLocalHandleRecord(this.isDeviceSupportLocalHandleRecord()).build();
    }

    @Override
    public boolean isSocketConnected() {
        if (StringUtil.isEmpty(this.productBrand) || "UNKNOWN".equals(this.productBrand)) {
            this.setProductBrand();
        }
        if (StringUtil.isEmpty(this.productModel) || "UNKNOWN".equals(this.productModel)) {
            this.setProductModel();
        }
        if (StringUtil.isEmpty(this.productName) || "UNKNOWN".equals(this.productName)) {
            this.setProductName();
        }
        LOGGER.info("productBrand: {}, productModel: {}", this.productBrand, this.productModel);
        return !StringUtil.isEmpty(this.productBrand) && !"UNKNOWN".equals(this.productBrand) && !StringUtil.isEmpty(this.productModel) && !"UNKNOWN".equals(this.productModel) && !StringUtil.isEmpty(this.productName) && !"UNKNOWN".equals(this.productName);
    }

    private String getProductModel() {
        return this.productModel;
    }

    private String getProductName() {
        return this.productName;
    }

    private String getDeviceCpuAbiType() {
        try {
            String command = this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "param get const.product.cpu.abilist", new Object[0]), EXECUTE_CMD_TIME_OUT.intValue());
            return command.isBlank() ? "" : command;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get device acr type, cause timeout, command:{}.", String.format(Locale.ENGLISH, "param get const.product.cpu.abilist", new Object[0]));
            return "";
        }
    }

    @Override
    public List<DeviceProcess> getProcessList() {
        if (this.harmonyDevice != null && this.harmonyDevice.isOnline()) {
            return this.executePsByClient();
        }
        return null;
    }

    private List<DeviceProcess> executePsByClient() {
        ArrayList<DeviceProcess> processes = new ArrayList<DeviceProcess>();
        List allDebugClientList = this.harmonyDevice.getAllDebugClientList();
        for (DebugClient client : allDebugClientList) {
            try {
                processes.add(new DeviceProcess(client.getClientData().getPackageName(), Integer.parseInt(client.getClientData().getPid())));
            }
            catch (NumberFormatException e) {
                LOGGER.warn("Failed to add process in executePsByClient, cause: {} ", e.getMessage());
            }
        }
        return processes;
    }

    @Override
    public Boolean addForwardPort(String command) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to add forward port, cause the device is unNormal.");
            return Boolean.FALSE;
        }
        String encryptedCommand = "";
        try {
            String result = null;
            for (int i = 0; i < 8; ++i) {
                result = this.harmonyDevice.getClient().sendSyncCommand(command, 1000);
                encryptedCommand = this.replaceArkName(command);
                if (!result.contains("OK")) continue;
                LOGGER.info("Add forward port success. command:{}. result:{}.", encryptedCommand, result);
                return Boolean.TRUE;
            }
            LOGGER.warn("Failed to add forward port, command:{}, result:{}.", encryptedCommand, result);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to add forward port, cause timeout, command:{}.", encryptedCommand);
        }
        return Boolean.FALSE;
    }

    @Override
    public Boolean removeForwardPort(String command) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to remove forward port cause the device is unNormal.");
            return Boolean.FALSE;
        }
        String encryptedCommand = "";
        try {
            String result = this.harmonyDevice.getClient().sendSyncCommand(command, 1000);
            encryptedCommand = this.replaceArkName(command);
            if (result.isEmpty() || result.toLowerCase(Locale.ROOT).contains("success")) {
                LOGGER.info("Remove forward port success. command:{}.", encryptedCommand);
                return Boolean.TRUE;
            }
            LOGGER.warn("Failed to remove forward port, command:{}.", encryptedCommand);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to remove forward port, cause time out, command:{}.", encryptedCommand);
        }
        return Boolean.FALSE;
    }

    @Override
    public Optional<DebugClient> getDebugClient(String packageName) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get debug client, cause the harmonyDevice is unNormal.");
            return Optional.empty();
        }
        return Optional.of(this.harmonyDevice.getDebugClient(packageName));
    }

    @Override
    public Optional<DebugClient> getAppClient(String packageName) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get app client, cause the harmonyDevice is unNormal.");
            return Optional.empty();
        }
        return Optional.of(this.harmonyDevice.getAppClient(packageName));
    }

    @Override
    public Boolean wakeUpProcess(long pid) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to wake up the process because the harmonyDevice is unNormal.");
            return Boolean.FALSE;
        }
        try {
            String res = this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "hidumper -s 1910 -a 'Thaw %s'", pid), 1000);
            return !res.isEmpty();
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to wake up the process, cause timeout, command:{}.", String.format(Locale.ENGLISH, "hidumper -s 1910 -a 'Thaw %s'", pid));
            return Boolean.FALSE;
        }
    }

    @Override
    public boolean attachProcess(String bundleName) {
        LOGGER.info("Attach process, bundleName is {}.", StringUtil.anonymousString(bundleName));
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to attach the process because the harmonyDevice is unNormal.");
            return false;
        }
        try {
            String escapedBundleName = this.escapeShellArgument(bundleName);
            String result = this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "aa attach -b %s", escapedBundleName), 1000);
            if (result.contains("success")) {
                return true;
            }
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to attach the process, cause timeout.");
        }
        return false;
    }

    @Override
    public boolean detachProcess(String bundleName) {
        LOGGER.info("Detach process, bundleName is {}.", StringUtil.anonymousString(bundleName));
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to detach the process because the harmonyDevice is unNormal.");
            return false;
        }
        try {
            String escapedBundleName = this.escapeShellArgument(bundleName);
            String result = this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "aa detach -b %s", escapedBundleName), 1000);
            if (result.contains("success")) {
                return true;
            }
            LOGGER.warn("Failed to detach the process {}, cause {}.", StringUtil.anonymousString(bundleName), result);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to detach the process, cause timeout.");
        }
        return false;
    }

    @Override
    public String getRomImageVersion() {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get rom version, cause the harmonyDevice is unNormal.");
            return "";
        }
        return this.harmonyDevice.getSoftwareVersion();
    }

    @Override
    public boolean isSockListening(long pid, String packageName) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get client in isSockListening, cause the harmonyDevice is unNormal.");
            return false;
        }
        try {
            String escapePackageName = this.escapeShellArgument(packageName);
            String netstatCommand = String.format(Locale.ENGLISH, "netstat -an | grep LISTENING | grep @%s%s", pid, escapePackageName);
            String result = this.harmonyDevice.getClient().sendSyncShellCommand(netstatCommand, 1000);
            return !StringUtil.isEmpty(result);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to netstat in isSockListening, cause time out, command:{}", String.format(Locale.ENGLISH, "netstat -an | grep LISTENING | grep @%s%s", pid, StringUtil.anonymousString(packageName)));
            return false;
        }
    }

    @Override
    public Boolean startHiProfiler() {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to start HiProfiler, openHarmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        try {
            String res = this.harmonyDevice.getClient().sendSyncShellCommand("hiprofiler_cmd -s", EXECUTE_CMD_TIME_OUT.intValue());
            int retryTime = 2;
            for (int i = 0; i < retryTime && !res.isEmpty(); ++i) {
                LOGGER.warn("Failed to start HiProfiler, command: {}, retryTime is {}, res is {}", "hiprofiler_cmd -s", i, res);
                res = this.harmonyDevice.getClient().sendSyncShellCommand("hiprofiler_cmd -s", EXECUTE_CMD_TIME_OUT.intValue());
            }
            LOGGER.info("Start HiProfiler, command:{}, final res is:{}", "hiprofiler_cmd -s", res);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to start HiProfiler, cause timeout.");
            return Boolean.FALSE;
        }
        if (!this.waitProcessExist("hiprofilerd", CHECK_HIPROFILER_INTERVAL.intValue(), CHECK_HIPROFILER_TIME_OUT.intValue())) {
            LOGGER.warn("Failed to wait hiprofilerd exist, cause {} start hiprofiler timeout", StringUtil.anonymousString(this.harmonyDevice.getSerialNumber()));
            return Boolean.FALSE;
        }
        if (!this.waitProcessExist("hiprofiler_plugins", CHECK_HIPROFILER_INTERVAL.intValue(), CHECK_HIPROFILER_TIME_OUT.intValue())) {
            LOGGER.warn("Failed to wait hiprofiler_plugins exist, cause {} start hiprofiler_plugins timeout", StringUtil.anonymousString(this.harmonyDevice.getSerialNumber()));
            return Boolean.FALSE;
        }
        if (!this.waitProcessExist("native_daemon", CHECK_HIPROFILER_INTERVAL.intValue(), CHECK_HIPROFILER_TIME_OUT.intValue())) {
            LOGGER.warn("Failed to wait native_daemon exist, cause {} start native_daemon timeout", StringUtil.anonymousString(this.harmonyDevice.getSerialNumber()));
            return Boolean.FALSE;
        }
        return Boolean.TRUE;
    }

    @Override
    public Boolean stopHiProfiler() {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to stop HiProfiler, openHarmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        try {
            LOGGER.info("Stop HiProfiler send hiprofiler_cmd -k, res is: ", this.harmonyDevice.getClient().sendSyncShellCommand("hiprofiler_cmd -k", 3000));
            return Boolean.TRUE;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to stop HiProfiler, command is {}, cause timeout.", "hiprofiler_cmd -k");
            return Boolean.FALSE;
        }
    }

    @Override
    public Boolean stopHiPerfProcess() {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to stop HiPerf process, openHarmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        try {
            this.harmonyDevice.getClient().sendSyncShellCommand("hiperf record --control stop", 1000);
            return Boolean.TRUE;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to stop HiPerf process, command is {}, cause timeout.", "hiperf record --control stop");
            return Boolean.FALSE;
        }
    }

    @Override
    public synchronized Boolean startHiPerfRecord(Integer pid, int eventType) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to start HiPerf record, openHarmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        LOGGER.info("Stop HiPerf record before start record.");
        try {
            Object command;
            String stopResp = this.harmonyDevice.getClient().sendSyncShellCommand("hiperf record --control stop", 10000);
            LOGGER.info("Stop HiPerf record result is {}", stopResp);
            LOGGER.info("Start HiPerf record");
            if (this.checkFileExist("/data/local/tmp/perf.data")) {
                this.deleteFile("/data/local/tmp/perf.data");
            }
            String samplingFreq = CustomConfigService.getInstance().getHiPerfFrequency();
            Object object = command = this.checkExcludeThreadOption() ? String.format(Locale.ENGLISH, "hiperf record --control prepare --clockid monotonic -p %s --exclude-thread SamplingThread -o /data/local/tmp/perf.data --call-stack dwarf %s", pid, samplingFreq) : String.format(Locale.ENGLISH, "hiperf record --control prepare --clockid monotonic -p %s -o /data/local/tmp/perf.data --call-stack dwarf %s", pid, samplingFreq);
            if (HiPerfEventType.HMFS.getType() == eventType) {
                command = (String)command + HiPerfEventType.HMFS.getParam();
            }
            LOGGER.info("hiperf command: {}", command);
            boolean isPrepareSuccess = this.executePrepareCommand((String)command);
            if (!isPrepareSuccess) {
                return Boolean.FALSE;
            }
            String startResp = this.harmonyDevice.getClient().sendSyncShellCommand("hiperf record --control start", 3000);
            if (!startResp.toLowerCase(Locale.ROOT).contains("success")) {
                LOGGER.warn("Failed to start HiPerf record, startResp is {}.", startResp);
                return Boolean.FALSE;
            }
            return Boolean.TRUE;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to start HiPerf record, cause timeout.");
            return Boolean.FALSE;
        }
    }

    private boolean executePrepareCommand(String command) {
        int count = 3;
        boolean isPrepareSuccess = false;
        while (count > 0) {
            try {
                String prepareResp = this.harmonyDevice.getClient().sendSyncShellCommand(command, 2000);
                if (prepareResp.toLowerCase(Locale.ROOT).contains("success")) {
                    isPrepareSuccess = true;
                    break;
                }
                LOGGER.warn("Failed to execute HiPerf prepare, prepareResp is {}.", prepareResp);
                count = this.sleep2PrepareHiPerf(count);
            }
            catch (TimeoutException e) {
                LOGGER.warn("Failed to execute HiPerf record, cause timeout.");
                count = this.sleep2PrepareHiPerf(count);
            }
        }
        return isPrepareSuccess;
    }

    @Override
    public synchronized Boolean startHiPerfLaunchRecord(String bundleName, String sessionId) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to start HiPerf with launch record, openHarmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        LOGGER.info("Stop HiPerf with launch record before start record.");
        try {
            String escapedBundleName = this.escapeShellArgument(bundleName);
            String stopResp = this.harmonyDevice.getClient().sendSyncShellCommand("hiperf record --control stop", 10000);
            LOGGER.info("Stop HiPerf with launch record result is {}", stopResp);
            LOGGER.info("Start HiPerf with launch record");
            if (this.checkFileExist("/data/local/tmp/perf.data")) {
                this.deleteFile("/data/local/tmp/perf.data");
            }
            String samplingFreq = CustomConfigService.getInstance().getHiPerfFrequency();
            String command = this.checkExcludeThreadOption() ? String.format(Locale.ENGLISH, "hiperf record --restart --control prepare --chkms 1 --clockid monotonic --app %s --exclude-thread SamplingThread -o /data/local/tmp/perf.data --call-stack dwarf %s", escapedBundleName, samplingFreq) : String.format(Locale.ENGLISH, "hiperf record --restart --control prepare --chkms 1 --clockid monotonic --app %s -o /data/local/tmp/perf.data --call-stack dwarf %s", escapedBundleName, samplingFreq);
            this.hiperfLaunchReceiver = new StartHiperfLaunchReceiver(sessionId);
            this.harmonyDevice.getClient().sendShellCommandWithReceiver(command, (CanCancelReceiver)this.hiperfLaunchReceiver);
            LOGGER.info("HiPerf with launch start time is {}", System.currentTimeMillis());
            return Boolean.TRUE;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to start HiPerf with launch record, cause timeout.");
            return Boolean.FALSE;
        }
    }

    private boolean checkExcludeThreadOption() throws TimeoutException {
        String result = this.harmonyDevice.getClient().sendSyncShellCommand("hiperf record --help", 1000);
        return result.contains("--exclude-thread");
    }

    @Override
    public synchronized Boolean stopHiPerfRecord(Integer pid, HiPerfPath hiPerfPath) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to stop HiPerf record, openHarmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        LOGGER.info("Stop HiPerf record.");
        if (this.hiperfLaunchReceiver != null) {
            this.hiperfLaunchReceiver.cancel();
        } else {
            LOGGER.info("stop hiperf launch receiver failed, because it is null");
        }
        Integer stopWaitingTime = CustomConfigService.getInstance().getHiPerfStopWaitingTime();
        try {
            String stopResp;
            int retry = 2;
            while (retry-- > 0 && !(stopResp = this.harmonyDevice.getClient().sendSyncShellCommand("hiperf record --control stop", stopWaitingTime.intValue())).toLowerCase(Locale.ROOT).contains("success")) {
                LOGGER.warn("Failed to stop HiPerf record. retry:{}. stopResp is {}", retry, stopResp);
            }
            LOGGER.info("HiPerf write data end.");
            hiPerfPath.setTracePath("/data/local/tmp/perf.data");
            return Boolean.TRUE;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to stop HiPerf record, cause timeout.");
            return Boolean.TRUE;
        }
    }

    private boolean checkFileExist(String filePath) throws TimeoutException {
        String result = this.harmonyDevice.getClient().sendSyncShellCommand("ls " + filePath, 1000);
        return filePath.equals(result);
    }

    @Override
    public Boolean sendFile(String srcFilePath, String destFilePath) {
        return Boolean.FALSE;
    }

    @Override
    public Boolean receiveFile(String srcFilePath, String destFilePath) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to receive file, harmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        String command = String.format(Locale.ENGLISH, "file recv \"%s\" \"%s\"", srcFilePath, destFilePath);
        LOGGER.info("PC receive file from device begin, destFilePath: {}.", DocumentUtils.getRelativePath(destFilePath));
        try {
            String msg = this.harmonyDevice.getClient().sendSyncCommand(command, 180000);
            LOGGER.info("PC receive file from device end, destFilePath: {}, msg is {}.", DocumentUtils.getRelativePath(destFilePath), msg);
            if (!msg.contains("FileTransfer finish")) {
                LOGGER.warn("Failed to receive file, because don't contains 'FileTransfer finish success', return message is {}", msg);
                return Boolean.FALSE;
            }
            return Boolean.TRUE;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to receive file, command is {}, cause timeout.", command);
            return Boolean.FALSE;
        }
    }

    @Override
    public Boolean deleteFile(String destFilePath) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to delete file, harmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        String command = String.format(Locale.ENGLISH, "rm %s", destFilePath);
        try {
            String msg = this.harmonyDevice.getClient().sendSyncShellCommand(command, EXECUTE_CMD_TIME_OUT.intValue());
            if (!StringUtil.isEmpty(msg)) {
                LOGGER.warn("Failed to delete file, return message is {}", msg);
                return Boolean.FALSE;
            }
            return Boolean.TRUE;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to delete file, command is {}, cause timeout.", command);
            return Boolean.FALSE;
        }
    }

    @Override
    public Boolean nativeHookCmd() {
        return Boolean.FALSE;
    }

    @Override
    public String toString() {
        return super.toString();
    }

    @Override
    public String getCpuAbi() {
        return this.cpuAbi;
    }

    @Override
    public String getHiTraceTimeMsg() {
        return "";
    }

    @Override
    public String getApiVersion() {
        return this.apiVersion;
    }

    @Override
    public String getProductBrand() {
        return this.productBrand;
    }

    @Override
    public void setProductBrand() {
        this.productBrand = this.getDeviceInfo("param get const.product.brand");
    }

    @Override
    public void setProductModel() {
        this.productModel = this.getDeviceInfo("param get const.product.model");
    }

    @Override
    public void setProductName() {
        this.productName = this.getDeviceInfo("param get const.product.name");
    }

    @Override
    public Boolean isOnline() {
        return this.harmonyDevice.isOnline();
    }

    @Override
    public String getCurrentAbilityName(String bundleName) {
        if (this.sysEventMessageService == null) {
            LOGGER.warn("Failed to get current ability name, cause sysEventMessageHandler is null");
            return "Background";
        }
        return this.sysEventMessageService.queryCurrentAbilityName();
    }

    @Override
    public String dumpAbilityMission() {
        String abilityMission = "";
        try {
            abilityMission = this.harmonyDevice.getClient().sendSyncShellCommand(this.dumpAbilityCommand, EXECUTE_CMD_TIME_OUT.intValue());
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to dump ability mission, cause timeout.");
        }
        return abilityMission;
    }

    @Override
    public List<LifeCycleEventVo> queryAbilityEvent(LifeCycleEventQueryDto lifeCycleEventQueryDto) {
        if (this.sysEventMessageService == null) {
            LOGGER.warn("Failed to query ability event, cause sysEventMessageHandler is null");
            return null;
        }
        return this.sysEventMessageService.queryLifeCycleEventList(lifeCycleEventQueryDto);
    }

    @Override
    public void startQueryAbilityEvent(LifeCycleEventQueryDto lifeCycleEventQueryDto) {
        if (this.sysEventMessageService == null) {
            LOGGER.warn("Failed to start query ability event, cause sysEventMessageHandler is null");
        }
        this.sysEventMessageService.startQueryLifeCycleEventList(lifeCycleEventQueryDto);
    }

    @Override
    public List<KeyEventVo> queryKeyEvent(KeyEventQueryRequest keyEventQueryRequest) {
        if (this.sysEventMessageService == null) {
            LOGGER.warn("Failed to query key event, cause sysEventMessageHandler is null");
            return null;
        }
        return this.sysEventMessageService.queryKeyEventList(keyEventQueryRequest);
    }

    @Override
    public List<AbnormalData> queryEnergyAnomalyEvent(long startTime, long endTime) {
        if (this.sysEventMessageService == null) {
            LOGGER.warn("Failed to query energy anomaly event, cause sysEventMessageHandler is null");
            return null;
        }
        return this.sysEventMessageService.getEnergyAnomalyCache().queryData(startTime, endTime);
    }

    @Override
    public synchronized boolean stopSysEventRecord() {
        this.isStartSysEvent = false;
        if (this.receiver != null) {
            this.receiver.cancel();
            this.sysEventMessageService.cleanCache();
        } else {
            LOGGER.warn("Stop system event record but receiver is null");
        }
        return true;
    }

    @Override
    public synchronized boolean startSysEventRecord(String sessionId, String bundleName) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to start system record, harmonyDevice variable unexpected");
            return false;
        }
        if (this.isStartSysEvent) {
            LOGGER.warn("hisysevent has stared, restart hisysevent");
            this.stopSysEventRecord();
        }
        this.isStartSysEvent = true;
        this.sysEventMessageService = new SysEventMessageService(this.serialNumber);
        this.sysEventMessageService.init(sessionId, bundleName);
        this.receiver = new ProcessOutputReceiver(this.sysEventMessageService);
        this.checkDumpAbilityMission();
        this.harmonyDevice.getClient().sendShellCommandWithReceiver("hisysevent -r -d", (CanCancelReceiver)this.receiver);
        LOGGER.info("Hisysevent start time is {}", System.currentTimeMillis());
        return true;
    }

    private String getDeviceInfo(String cmd) {
        try {
            String res = this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, cmd, new Object[0]), EXECUTE_CMD_TIME_OUT.intValue());
            if (this.isRemoteCommandResValid(res)) {
                return res;
            }
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get device info, cause timeout, command:{}.", String.format(Locale.ENGLISH, cmd, new Object[0]));
        }
        return "UNKNOWN";
    }

    private boolean waitProcessExist(String processName, long interval, long timeout) {
        for (long count = timeout / interval; count > 0L; --count) {
            if (this.checkProcessExist(processName)) {
                return true;
            }
            ThreadUtil.threadSleep(interval);
        }
        return false;
    }

    private boolean checkProcessExist(String processName) {
        String processStr;
        try {
            processStr = this.harmonyDevice.getClient().sendSyncShellCommand("ps -ef | grep " + processName, EXECUTE_CMD_TIME_OUT.intValue());
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to check process exist , cause tiemout.");
            return false;
        }
        List<DeviceProcess> deviceProcessList = this.getProcesses(processStr);
        for (DeviceProcess dp : deviceProcessList) {
            if (!dp.getProcessName().equals(processName)) continue;
            return true;
        }
        return false;
    }

    private List<DeviceProcess> getProcesses(String primalProcess) {
        String[] processData;
        ArrayList<DeviceProcess> processList = new ArrayList<DeviceProcess>();
        for (String data : processData = primalProcess.split(String.valueOf('\n'))) {
            String processName;
            Matcher matcher;
            if (data.isEmpty() || !(matcher = DeviceProcessConstants.RUNNING_SYSTEM_PATTERN.matcher(data)).matches() || (processName = matcher.group(5)).contains("ps -ef") || processName.contains("grep")) continue;
            DeviceProcess process = DeviceProcess.builder().pid(NumberUtil.tryParseInt(matcher.group(2))).ppid(NumberUtil.tryParseInt(matcher.group(3))).uid(matcher.group(1)).processName(processName.trim()).isDebug(false).build();
            processList.add(process);
        }
        return processList;
    }

    @Override
    public Boolean startHiTraceRecord() {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to start HiTrace record, harmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        this.tryStopHiTraceRecord();
        try {
            String msg = this.harmonyDevice.getClient().sendSyncShellCommand("hitrace --trace_begin ability app", EXECUTE_CMD_TIME_OUT.intValue());
            LOGGER.info("Start HiTrace record, return message is {}", msg);
            if (!"capturing trace...".equals(msg) && !msg.contains("OpenRecording done")) {
                LOGGER.warn("Failed to start HiTrace record, cause send SyncShellCommand failed");
                return Boolean.FALSE;
            }
            return Boolean.TRUE;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to start HiTrace record, cause timeout.");
            return Boolean.FALSE;
        }
    }

    private void tryStopHiTraceRecord() {
        String traceDevicePath = "/data/local/tmp/user_trace_" + TRACE_TIME_SUFFIX.format(LocalDateTime.now()) + ".trace";
        try {
            this.harmonyDevice.getClient().sendSyncShellCommand("hitrace --trace_finish -o " + traceDevicePath, EXECUTE_CMD_TIME_OUT.intValue());
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to try stop HiTrace record, cause timeout.");
        }
        finally {
            this.deleteFile(traceDevicePath);
        }
    }

    @Override
    public Boolean stopHiTraceRecord(HiTracePath hiTracePath) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to stop HiTrace record, harmonyDevice variable unexpected");
            return Boolean.FALSE;
        }
        String tempTraceName = "user_trace_" + TRACE_TIME_SUFFIX.format(LocalDateTime.now()) + ".trace";
        String traceDevicePath = "/data/local/tmp/" + tempTraceName;
        try {
            String msg = this.harmonyDevice.getClient().sendSyncShellCommand("hitrace --trace_finish -o " + traceDevicePath, EXECUTE_CMD_TIME_OUT.intValue());
            LOGGER.info("Stop HiTrace record, return message is {}", msg);
            if (!msg.equals(String.format("write trace to %s", traceDevicePath)) && !msg.contains(String.format("trace read done, output: %s", traceDevicePath))) {
                LOGGER.warn("Failed to stop HiTrace record, sendSyncShellCommand return message: {}", msg);
                this.deleteFile(traceDevicePath);
                return Boolean.FALSE;
            }
            hiTracePath.setTraceName(tempTraceName);
            hiTracePath.setTraceDevicePath(traceDevicePath);
            LOGGER.info("Stop HiTrace record success, trace in device Path: {}", DocumentUtils.getRelativePath(traceDevicePath));
            return Boolean.TRUE;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to stop HiTrace record, cause timeout.");
            return Boolean.FALSE;
        }
    }

    @Override
    public String getThreadName(int tid, int samplePid) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get thread name, harmonyDevice variable unexpected");
            return "";
        }
        try {
            String msg = this.harmonyDevice.getClient().sendSyncShellCommand("cat /proc/" + samplePid + "/task/" + tid + "/cmdline", EXECUTE_CMD_TIME_OUT.intValue());
            if (msg.startsWith("[Fail]") || msg.contains("No such file")) {
                LOGGER.warn("Failed to get thread name, return message: {}", msg);
                return "";
            }
            return msg;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get thread name, cause timeout.");
            return "";
        }
    }

    @Override
    public synchronized boolean startGpu(String sessionId) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to start GPU, harmonyDevice variable unexpected");
            return false;
        }
        if (this.isGpuRecordStart) {
            LOGGER.warn("Failed to start GPU, cause GPU plugin has stared");
            return true;
        }
        this.isGpuRecordStart = true;
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            LOGGER.info("Begin recording gpu usage");
            while (this.isGpuRecordStart) {
                long begin = System.currentTimeMillis();
                this.queryGpuUsage(sessionId);
                long end = System.currentTimeMillis();
                long queryTime = end - begin;
                ThreadUtil.threadSleep(queryTime < 100L ? 100L - queryTime : 100L);
            }
            LOGGER.info("Finish recording gpu usage");
        });
        return true;
    }

    @Override
    public synchronized boolean stopGpu() {
        this.isGpuRecordStart = false;
        return true;
    }

    @Override
    public byte queryGpuUsage(String sessionId) {
        byte usage = 0;
        if (!this.isGpuRecordStart) {
            LOGGER.warn("Failed to query GPU usage, gpu recording is already stopped");
            return usage;
        }
        if (this.harmonyDevice == null || !this.harmonyDevice.isOnline() || this.harmonyDevice.getClient() == null) {
            LOGGER.warn("Failed to query GPU usage, harmonyDevice variable unexpected");
            return usage;
        }
        try {
            String usageStr = this.harmonyDevice.getClient().sendSyncShellCommand("cat /sys/class/devfreq/gpufreq/gpu_scene_aware/utilisation", EXECUTE_CMD_TIME_OUT.intValue());
            if (!usageStr.matches("^(100|[1-9]\\d|\\d)$")) {
                LOGGER.warn("Failed to query GPU usage, return message is {}", usageStr);
                return usage;
            }
            usage = Byte.parseByte(usageStr);
            GpuDataCacheManager.getInstance().getGpuDataCache(sessionId).addGpuUsage(usage);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to query GPU usage, cause timeout.");
        }
        return usage;
    }

    @Override
    public String getAppInfo(String bundleName) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get App Info, harmony device variable unexpected.");
            return "";
        }
        String appInfoMsg = "";
        try {
            String escapedBundleName = this.escapeShellArgument(bundleName);
            appInfoMsg = this.harmonyDevice.getClient().sendSyncShellCommand("bm dump -n " + escapedBundleName, EXECUTE_CMD_TIME_OUT.intValue());
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get app info, cause timeout.");
            return "";
        }
        if (!appInfoMsg.startsWith(bundleName)) {
            LOGGER.info("Get App Info is null");
            return "";
        }
        return appInfoMsg;
    }

    @Override
    public void stopApp(String bundleName) {
        String pidMsg;
        String escapedBundleName;
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to stop App, harmony device variable unexpected.");
            return;
        }
        try {
            escapedBundleName = this.escapeShellArgument(bundleName);
            pidMsg = this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "bm dump -a | grep %s", escapedBundleName), EXECUTE_CMD_TIME_OUT.intValue());
            LOGGER.info("Stop App about installed result is {}", StringUtil.anonymousString(pidMsg));
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to stop app about get app pid, cause timeout.");
            return;
        }
        if (StringUtils.isNotEmpty((CharSequence)pidMsg)) {
            try {
                escapedBundleName = this.escapeShellArgument(bundleName);
                String stopMessage = this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "aa force-stop %s", escapedBundleName), EXECUTE_START_CMD_TIME_OUT.intValue());
                ThreadUtil.threadSleep(400L);
                LOGGER.info("Stop App result is {}", stopMessage);
            }
            catch (TimeoutException e) {
                LOGGER.warn("Failed to stop app, cause timeout.");
            }
        }
    }

    @Override
    public String getAppStartUpResult(String bundleName, String abilityName, String collectedDataType, String uid) {
        String findPidMsg;
        String startMsg;
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to start up app, harmony device variable unexpected.");
            return "";
        }
        String escapedBundleName = this.escapeShellArgument(bundleName);
        String escapedAbilityName = this.escapeShellArgument(abilityName);
        String escapedUid = this.escapeShellArgument(uid);
        Object startCommand = String.format(Locale.ENGLISH, "aa start -a %s -b %s %s", escapedAbilityName, escapedBundleName, collectedDataType);
        if ("-p 'dumpheap'".equals(collectedDataType)) {
            startCommand = (String)startCommand + ";" + String.format(Locale.ENGLISH, "hidumper -s 1910 -a 'ExemptApp %s %s'", escapedUid, escapedBundleName);
        }
        LOGGER.info("Start up app cmd is {}", startCommand);
        try {
            startMsg = this.harmonyDevice.getClient().sendSyncShellCommand((String)startCommand, EXECUTE_START_CMD_TIME_OUT.intValue());
            LOGGER.info("Start up app command result is {}", startMsg);
            ThreadUtil.threadSleep(200L);
        }
        catch (TimeoutException e) {
            LOGGER.warn("startApp start app timeout.");
            return "";
        }
        try {
            findPidMsg = this.harmonyDevice.getClient().sendSyncShellCommand("ps -ef | grep nweb;ps -ef | grep " + escapedBundleName, EXECUTE_START_CMD_TIME_OUT.intValue());
            LOGGER.info("StartApp findPidMsg result: {}", findPidMsg);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to start up app, cause timeout.");
            return "";
        }
        return startMsg + findPidMsg;
    }

    @Override
    public Optional<String> startProcess(String bundleName, String abilityName, String collectedDataType, String uid) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to start process, harmony device is offline.");
            return Optional.empty();
        }
        String escapedBundleName = this.escapeShellArgument(bundleName);
        String escapedAbilityName = this.escapeShellArgument(abilityName);
        String escapedUid = this.escapeShellArgument(uid);
        Object startProcessCmd = String.format(Locale.ENGLISH, "aa start -a %s -b %s %s", escapedAbilityName, escapedBundleName, collectedDataType);
        if ("-p 'dumpheap'".equals(collectedDataType)) {
            startProcessCmd = (String)startProcessCmd + ";" + String.format(Locale.ENGLISH, "hidumper -s 1910 -a 'ExemptApp %s %s'", escapedUid, escapedBundleName);
        }
        LOGGER.info("Start process bundleName is: {}, abilityName is {}, collectedDataType is {}, uid is {}", StringUtil.anonymousString(escapedBundleName), escapedAbilityName, collectedDataType, escapedUid);
        try {
            String startProcessResult = this.harmonyDevice.getClient().sendSyncShellCommand((String)startProcessCmd, EXECUTE_START_CMD_TIME_OUT.intValue());
            LOGGER.info("Start process cmd execute result: {}", System.lineSeparator() + startProcessResult);
            return Optional.of(startProcessResult);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Start process cmd execute timeout.", e);
            return Optional.empty();
        }
    }

    @Override
    public Optional<String> findProcess(String bundleName) {
        try {
            String escapedBundleName = this.escapeShellArgument(bundleName);
            String findProcessCmd = "ps -ef | grep nweb;ps -ef | grep " + escapedBundleName;
            LOGGER.info("Find process bundle name is {}", StringUtil.anonymousString(escapedBundleName));
            String findProcessResult = this.harmonyDevice.getClient().sendSyncShellCommand(findProcessCmd, EXECUTE_START_CMD_TIME_OUT.intValue());
            return Optional.of(findProcessResult);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Find process cmd execute timeout.", e);
            return Optional.empty();
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @Override
    public boolean initHiProfilerPlugin() {
        if (!this.startHiProfiler().booleanValue()) {
            LOGGER.warn("initHiProfilerPlugin failed, cause can not start hiProfiler.");
            return false;
        }
        try {
            String pluginListStr = this.harmonyDevice.getClient().sendSyncShellCommand("hiprofiler_cmd -l", EXECUTE_CMD_TIME_OUT.intValue());
            if (StringUtils.isEmpty((CharSequence)pluginListStr)) {
                LOGGER.info("HiProfiler plugin list command return empty message");
                boolean bl = false;
                return bl;
            }
            if (this.pluginList == null) {
                this.pluginList = new ArrayList<String>();
            }
            Pattern pattern = Pattern.compile("name: \"(.*?)\"");
            Matcher matcher = pattern.matcher(pluginListStr);
            while (matcher.find()) {
                this.pluginList.add(matcher.group(1));
            }
            LOGGER.info("find plugins, List:{}", this.pluginList.toString());
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get hiProfilerList, cause timeout.");
            boolean bl = false;
            return bl;
        }
        finally {
            this.stopHiProfiler();
        }
        return true;
    }

    @Override
    public List<String> queryPlugins() {
        ArrayList<String> list;
        block5: {
            block4: {
                list = new ArrayList<String>();
                if (this.isDeviceOffline()) {
                    LOGGER.warn("Failed to queryPlugins, harmony device variable unexpected.");
                    return list;
                }
                if (this.pluginList != null) break block4;
                if (!this.initHiProfilerPlugin()) break block5;
            }
            this.pluginList.stream().filter(plugin -> "gpu-plugin".equals(plugin) || "xpower-plugin".equals(plugin)).forEach(list::add);
        }
        return list;
    }

    @Override
    public void checkIsStartFtrace() {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to checkIsStartFtrace, harmony device variable unexpected.");
            return;
        }
        String message = "";
        try {
            String pidResult = this.harmonyDevice.getClient().sendSyncShellCommand("pidof hiprofiler_plugins", EXECUTE_CMD_TIME_OUT.intValue());
            if (StringUtils.isEmpty((CharSequence)pidResult)) {
                LOGGER.info("CheckIsStartFtrace pid is null");
                return;
            }
            for (int i = 0; i < 10; ++i) {
                message = this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "ps -T -p %s | grep TraceReader", pidResult), EXECUTE_CMD_TIME_OUT.intValue());
                if (StringUtils.isEmpty((CharSequence)message) || !message.contains("TraceReader")) continue;
                return;
            }
            if (this.productModel != null && this.productModel.startsWith("XYAO")) {
                try {
                    Thread.sleep(1000L);
                }
                catch (InterruptedException e) {
                    LOGGER.warn("CheckIsStartFtrace Interrupted. {}", e);
                }
            }
            LOGGER.info("CheckIsStartFtrace result is {}", message);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to CheckIsStartFtrace, cause timeout.");
        }
    }

    private synchronized void checkDumpAbilityMission() {
        LOGGER.info("Check system dump ability mission command.");
        try {
            String msg = this.harmonyDevice.getClient().sendSyncShellCommand("hidumper -s AbilityManagerService -a -a", EXECUTE_CMD_TIME_OUT.intValue());
            if (msg != null && msg.toLowerCase(Locale.ENGLISH).contains(CURRENT_MISSION_LISTS)) {
                this.dumpAbilityCommand = "hidumper -s AbilityManagerService -a -a";
                LOGGER.info("The system use WindowManagerService dump ability mission.");
                return;
            }
            LOGGER.warn("The system can not dump ability mission.");
            msg = this.harmonyDevice.getClient().sendSyncShellCommand("hidumper -s WindowManagerService -a -a", EXECUTE_CMD_TIME_OUT.intValue());
            if (msg != null && msg.toLowerCase(Locale.ENGLISH).contains(CURRENT_MISSION_LISTS)) {
                this.dumpAbilityCommand = "hidumper -s WindowManagerService -a -a";
                LOGGER.info("The system use AbilityManagerService dump ability mission.");
                return;
            }
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to checkDumpAbilityMission, dump ability mission timeout.");
        }
    }

    @Override
    public boolean setArkUiTraceParamState(boolean isEnabled) {
        return this.execCmd(String.format(Locale.ENGLISH, "param set persist.ace.trace.layout.enabled %s", isEnabled)).contains("success");
    }

    @Override
    public boolean getArkUiTraceParamState() {
        return this.execCmd("param get persist.ace.trace.layout.enabled").contains("true");
    }

    private boolean isDeviceOffline() {
        return this.harmonyDevice == null || this.harmonyDevice.getClient() == null || !this.harmonyDevice.isOnline();
    }

    private Boolean isDeviceSupportLocalHandleRecord() {
        if (this.isSupportLocalHandleRecord != null) {
            return this.isSupportLocalHandleRecord;
        }
        for (int i = 0; i < 3; ++i) {
            if (this.isDeviceOffline()) {
                LOGGER.warn("[isDeviceSupportLocalHandleRecord] Device is offline when checking local handle support, retry {}/{}", i + 1, 3);
            } else {
                int retryIndex = i + 1;
                this.isSupportLocalHandleRecord = Arrays.stream(Constant.ARK_LOCAL_HANDLE_PLUGIN_MODULE).anyMatch(module -> {
                    try {
                        return this.checkFileExist((String)module);
                    }
                    catch (TimeoutException e) {
                        LOGGER.warn("[isDeviceSupportLocalHandleRecord] Check file existence timeout for module: {}, retry {}/{}", module, retryIndex, 3);
                        return false;
                    }
                });
                if (this.isSupportLocalHandleRecord.booleanValue()) break;
                LOGGER.info("[isDeviceSupportLocalHandleRecord] Local handle check returned false, retry {}/{}", retryIndex, 3);
            }
            if (i >= 2) continue;
            this.sleep2PrepareHiPerf(1);
        }
        if (this.isSupportLocalHandleRecord == null) {
            this.isSupportLocalHandleRecord = false;
        }
        return this.isSupportLocalHandleRecord;
    }

    private int sleep2PrepareHiPerf(int count) {
        try {
            Thread.sleep(500L);
        }
        catch (InterruptedException ex) {
            LOGGER.warn("Thread sleep failed.");
        }
        return --count;
    }

    @Override
    public boolean setUserEventTraceParamStats(boolean isEnabled) {
        return this.execCmd(String.format(Locale.ENGLISH, "param set persist.ace.trace.inputevent.enabled %s", isEnabled)).contains("success");
    }

    @Override
    public boolean getUserEventTraceParamStats() {
        return this.execCmd("param get persist.ace.trace.inputevent.enabled").contains("true");
    }

    @Override
    public boolean setXpowerTraceStats(boolean isEnabled) {
        return this.execCmd(String.format(Locale.ENGLISH, "hidumper -s 1213 -a '--test %s'", isEnabled ? FrameConstants.RENDER_PROFILER_SERVICE_ENABLE : FrameConstants.RENDER_PROFILER_SERVICE_DISABLE)).contains("XpowerManager");
    }

    @Override
    public boolean setPerfMonitorTraceParamStats(boolean isEnabled) {
        return this.execCmd(String.format(Locale.ENGLISH, "param set persist.ace.performance.monitor.enabled %s", isEnabled)).contains("success");
    }

    @Override
    public boolean getPerfMonitorTraceParamStats() {
        return this.execCmd("param get persist.ace.performance.monitor.enabled").contains("true");
    }

    @Override
    public boolean setConcurrencyTraceParamStats(boolean isEnabled) {
        String cmd = String.format(Locale.ENGLISH, "param set persist.ark.properties %s", isEnabled ? "0x10105c" : "0x105c");
        return this.execCmd(cmd).contains("success");
    }

    @Override
    public boolean getConcurrencyTraceParamStats() {
        return this.execCmd("param get persist.ark.properties").contains("0x10105c");
    }

    private String execCmd(String cmd) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to exec cmd, cause the harmonyDevice is unNormal.");
            throw new ProfilerException(ProfilerError.DEVICE_EMPTY);
        }
        try {
            return this.harmonyDevice.getClient().sendSyncShellCommand(cmd, EXECUTE_CMD_TIME_OUT.intValue());
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to exec cmd, cause timeout {}, command:{}.", EXECUTE_CMD_TIME_OUT, cmd);
            return "";
        }
    }

    @Override
    public String getTimeSnapshot() {
        return this.execCmd("timestamps");
    }

    @Override
    public String getInstalledApplications() {
        return this.execCmd(String.format(Locale.ENGLISH, "bm dump -a", new Object[0]));
    }

    @Override
    public String getRunningSystemApplications() {
        return this.execCmd(String.format(Locale.ENGLISH, "app=(`ps -eo PID,CMDLINE -P 1 | grep -w appspawn`);nweb=(`ps -eo PID,CMDLINE -P 1 | grep nwebspawn`);cjapp=(`ps -eo PID,CMDLINE -P 1 | grep cjappspawn`);appdf=(`ps -eo PID,CMDLINE -P 1 | grep -w appspawndf`);pids=\"1\"; [[ -n \"${app[0]}\" ]] && pids+=\",${app[0]}\";[[ -n \"${nweb[0]}\" ]] && pids+=\",${nweb[0]}\";[[ -n \"${appdf[0]}\" ]] && pids+=\",${appdf[0]}\";[[ -n \"${cjapp[0]}\" ]] && pids+=\",${cjapp[0]}\"; ps -ef -P $pids", new Object[0]));
    }

    @Override
    public Optional<String> getSpawn() {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get spawn, cause the harmonyDevice is unNormal.");
            return Optional.empty();
        }
        try {
            return Optional.of(this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "ps -ef | grep %s", "spawn"), EXECUTE_CMD_TIME_OUT.intValue()));
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get spawn, cause timeout, command:{}.", String.format(Locale.ENGLISH, "ps -ef | grep %s", "spawn"));
            return Optional.empty();
        }
    }

    @Override
    public Optional<String> getApplication(String bundleName) {
        String escapedBundleName = this.escapeShellArgument(bundleName);
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get application detail, cause the harmonyDevice is unNormal.");
            return Optional.empty();
        }
        try {
            return Optional.of(this.harmonyDevice.getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "ps -ef | grep %s", escapedBundleName), EXECUTE_CMD_TIME_OUT.intValue()));
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get application detail, cause timeout, command:{}.", String.format(Locale.ENGLISH, "ps -ef | grep %s", StringUtil.anonymousString(escapedBundleName)));
            return Optional.empty();
        }
    }

    @Override
    public Optional<String> getApplicationDebugInfo(String bundleName) {
        String escapedBundleName = this.escapeShellArgument(bundleName);
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get application debug info, cause the harmonyDevice is unNormal.");
            return Optional.empty();
        }
        try {
            return Optional.of(this.harmonyDevice.getClient().sendSyncShellCommand("bm dump -n " + escapedBundleName + " | grep debug", EXECUTE_CMD_TIME_OUT.intValue()));
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get application detail, cause timeout, command:{}.", String.format(Locale.ENGLISH, "app=(`ps -eo PID,CMDLINE -P 1 | grep -w appspawn`);nweb=(`ps -eo PID,CMDLINE -P 1 | grep nwebspawn`);cjapp=(`ps -eo PID,CMDLINE -P 1 | grep cjappspawn`);appdf=(`ps -eo PID,CMDLINE -P 1 | grep -w appspawndf`);pids=\"1\"; [[ -n \"${app[0]}\" ]] && pids+=\",${app[0]}\";[[ -n \"${nweb[0]}\" ]] && pids+=\",${nweb[0]}\";[[ -n \"${appdf[0]}\" ]] && pids+=\",${appdf[0]}\";[[ -n \"${cjapp[0]}\" ]] && pids+=\",${cjapp[0]}\"; ps -ef -P $pids", new Object[0]));
            return Optional.empty();
        }
    }

    @Override
    public Optional<String> getAppProvisionType(String bundleName) {
        String escapedBundleName = this.escapeShellArgument(bundleName);
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get application provision type, cause the harmonyDevice is unNormal.");
            return Optional.empty();
        }
        try {
            return Optional.of(this.harmonyDevice.getClient().sendSyncShellCommand("bm dump -n " + escapedBundleName + " | grep appProvisionType", EXECUTE_CMD_TIME_OUT.intValue()));
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get application detail, cause timeout, command:{}.", String.format(Locale.ENGLISH, "app=(`ps -eo PID,CMDLINE -P 1 | grep -w appspawn`);nweb=(`ps -eo PID,CMDLINE -P 1 | grep nwebspawn`);cjapp=(`ps -eo PID,CMDLINE -P 1 | grep cjappspawn`);appdf=(`ps -eo PID,CMDLINE -P 1 | grep -w appspawndf`);pids=\"1\"; [[ -n \"${app[0]}\" ]] && pids+=\",${app[0]}\";[[ -n \"${nweb[0]}\" ]] && pids+=\",${nweb[0]}\";[[ -n \"${appdf[0]}\" ]] && pids+=\",${appdf[0]}\";[[ -n \"${cjapp[0]}\" ]] && pids+=\",${cjapp[0]}\"; ps -ef -P $pids", new Object[0]));
            return Optional.empty();
        }
    }

    @Override
    public Optional<String> getAppProfileable(String bundleName) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get application profileable, cause the harmonyDevice is unNormal.");
            return Optional.empty();
        }
        try {
            String escapedBundleName = this.escapeShellArgument(bundleName);
            return Optional.of(this.harmonyDevice.getClient().sendSyncShellCommand("bm dump -n " + escapedBundleName + " | grep profileable", EXECUTE_CMD_TIME_OUT.intValue()));
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get application profileable, cause timeout, command:{}.", String.format(Locale.ENGLISH, "app=(`ps -eo PID,CMDLINE -P 1 | grep -w appspawn`);nweb=(`ps -eo PID,CMDLINE -P 1 | grep nwebspawn`);cjapp=(`ps -eo PID,CMDLINE -P 1 | grep cjappspawn`);appdf=(`ps -eo PID,CMDLINE -P 1 | grep -w appspawndf`);pids=\"1\"; [[ -n \"${app[0]}\" ]] && pids+=\",${app[0]}\";[[ -n \"${nweb[0]}\" ]] && pids+=\",${nweb[0]}\";[[ -n \"${appdf[0]}\" ]] && pids+=\",${appdf[0]}\";[[ -n \"${cjapp[0]}\" ]] && pids+=\",${cjapp[0]}\"; ps -ef -P $pids", new Object[0]));
            return Optional.empty();
        }
    }

    @Override
    public Optional<String> getApplicationTypeInfo(String bundleName) {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get application type, cause the harmonyDevice is unNormal.");
            return Optional.empty();
        }
        String escapedBundleName = this.escapeShellArgument(bundleName);
        try {
            return Optional.of(this.harmonyDevice.getClient().sendSyncShellCommand("bm dump -n " + escapedBundleName + " | grep srcEntrance", EXECUTE_CMD_TIME_OUT.intValue()));
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get application detail, cause timeout, command:{}.", "bm dump -n " + escapedBundleName + " | grep srcEntrance");
            return Optional.empty();
        }
    }

    private String escapeShellArgument(String input) {
        if (input == null) {
            return "";
        }
        return input.replace("\\", "\\\\").replace("\"", "\\\"").replace("'", "'\\''").replace("$", "\\$").replace("`", "\\`").replace(";", "\\;").replace("|", "\\|").replace("&", "\\&").replace("<", "\\<").replace(">", "\\>").replace("\n", "").replace("\r", "");
    }

    private boolean isRemoteCommandResValid(String parameter) {
        return this.isSocketChannelStable(parameter) && this.isSocketResValid(parameter) && StringUtils.isNotBlank((CharSequence)parameter);
    }

    private boolean isSocketResValid(String parameter) {
        if (parameter == null) {
            return false;
        }
        return !parameter.contains("Get parameter") && !parameter.contains("Device not founded or connected") && !parameter.contains("[Fail]");
    }

    private boolean isSocketChannelStable(String parameter) {
        if (parameter == null) {
            return false;
        }
        return !parameter.contains("empty") && !"verify".equals(parameter) && !"execute sendRemoteCommand exception".equals(parameter);
    }

    @Override
    public boolean takeScreenshot(String devicePath) {
        String msg = this.execCmd(String.format(Locale.ENGLISH, "snapshot_display -f %s", devicePath));
        return msg.contains("success");
    }

    @Override
    public boolean setRenderProfilerServiceEnable(boolean isEnable) {
        String msg = this.execCmd(String.format("param set persist.graphic.profiler.enabled %s", isEnable ? FrameConstants.RENDER_PROFILER_SERVICE_ENABLE : FrameConstants.RENDER_PROFILER_SERVICE_DISABLE));
        return msg.contains("success");
    }

    @Override
    public boolean setScreenAlwaysOn(boolean isAlwaysOn) {
        String msg = this.execCmd(String.format("hidumper -s 3301 -a %s", isAlwaysOn ? "-t" : "-f"));
        return msg.contains("PowerManagerService");
    }

    private String replaceArkName(String result) {
        Matcher matcher = PATTERN_ARK_COMMAND.matcher(result);
        if (matcher.find()) {
            String name = matcher.group(1);
            String encryptedName = StringUtil.anonymousString(name);
            return result.replace(name, encryptedName);
        }
        return result;
    }

    @Override
    public boolean setWebDebugTraceEnable(boolean isEnable) {
        String msg = this.execCmd(isEnable ? "param set web.debug.trace true" : "param set web.debug.trace false");
        return msg.contains("success");
    }

    @Override
    public Optional<String> queryProcessInfoByPid(Integer pid) {
        String msg = this.execCmd(String.format(Locale.ENGLISH, "ps -lp %d|tail -n +2", pid));
        return Optional.ofNullable(msg);
    }

    @Override
    public Optional<String> getProcessMaps(Integer pid) {
        String msg = this.execCmd(String.format(Locale.ENGLISH, "hidumper --mem-smaps %d", pid));
        return Optional.ofNullable(msg);
    }

    @Override
    public boolean enableAnalyzerRedundantFile(int arkImportDuration) {
        boolean enableResult = this.execCmd(String.format(Locale.ENGLISH, "param set persist.ark.properties 0x1200105c", new Object[0])).contains("success");
        if (!enableResult) {
            LOGGER.warn("Failed to enable redundant file");
            return false;
        }
        boolean setDurationResult = this.execCmd(String.format(Locale.ENGLISH, "param set persist.ark.importDuration %s", arkImportDuration)).contains("success");
        if (!setDurationResult) {
            LOGGER.warn("Failed to set persist ark importDuration");
            return false;
        }
        return true;
    }

    @Override
    public boolean disableAnalyzerRedundantFile(String bundleName, RedundantETSFilePath redundantETSFilePath) {
        boolean enableResult = this.execCmd(String.format(Locale.ENGLISH, "param set persist.ark.properties 0x000105c", new Object[0])).contains("success");
        if (!enableResult) {
            LOGGER.warn("Failed to disable redundant file");
            return false;
        }
        redundantETSFilePath.setRedundantETSFilePath(String.format("data/app/el2/100/base/%s/files/%s_redundant_file.txt", bundleName, bundleName));
        return true;
    }

    @Override
    public boolean setComponentAnimationTraceParam(boolean isEnable) {
        return this.execCmd(String.format("param set persist.rosen.animationtrace.enabled %d", isEnable ? 1 : 0)).contains("success");
    }

    @Override
    public String getComponentAnimationParamState() {
        return this.execCmd("param get persist.rosen.animationtrace.enabled");
    }

    @Override
    public int enableGpuCounters(Integer recordingDuration, Integer samplingInterval) {
        String enableResult = this.execCmd(String.format(Locale.ENGLISH, "counters_gather -s %d -p %d", recordingDuration, samplingInterval));
        if (enableResult == null || !enableResult.contains("pid")) {
            LOGGER.warn("Failed to enable gpu counters_layer, cause {}", enableResult);
            return -1;
        }
        Matcher matcher = PATTERN_GPU_COUNTERS_COMMAND.matcher(enableResult);
        int countersPid = -1;
        if (!matcher.find()) {
            LOGGER.warn("Failed to enable gpu counters_layer, cause {}", enableResult);
            return -1;
        }
        String countersPidStr = matcher.group(1);
        try {
            countersPid = Integer.parseInt(countersPidStr);
        }
        catch (NumberFormatException e) {
            LOGGER.warn("Failed to get counters_layer info {}", countersPidStr);
        }
        return countersPid;
    }

    @Override
    public boolean disableGpuCounters() {
        return this.execCmd("counters_gather -c stop").contains("processes");
    }

    @Override
    public List<String> getForegroundApplications() {
        if (this.isDeviceOffline()) {
            LOGGER.warn("Failed to get foreground applications, cause the harmonyDevice is offline.");
            return Collections.emptyList();
        }
        try {
            String dumpResult = this.harmonyDevice.getClient().sendSyncShellCommand("aa dump -l", EXECUTE_CMD_TIME_OUT.intValue());
            return this.parseForegroundApplications(dumpResult);
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to get foreground applications, cause timeout.");
            return Collections.emptyList();
        }
    }

    private List<String> parseForegroundApplications(String dumpResult) {
        if (dumpResult == null || dumpResult.isEmpty()) {
            return Collections.emptyList();
        }
        return this.parseDumpResultLines(dumpResult.split(String.valueOf('\n')));
    }

    private List<String> parseDumpResultLines(String[] lines) {
        ForegroundAppParser parser = new ForegroundAppParser();
        for (String line : lines) {
            parser.parseLine(line.trim());
        }
        return parser.getResult();
    }

    private static String extractBracketContent(String line) {
        int start = line.indexOf(91);
        int end = line.indexOf(93);
        if (start != -1 && end != -1 && start < end) {
            return line.substring(start + 1, end);
        }
        return null;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "device", "com/huawei/deveco/insight/ohos/ability/device/OpenHarmonyDevice", "<init>"));
    }

    private static class ForegroundAppParser {
        private final List<String> foregroundApps = new ArrayList<String>();
        private String currentBundleName;
        private boolean isAbilityForeground;
        private boolean isAppForeground;

        private ForegroundAppParser() {
        }

        void parseLine(String trimmed) {
            if (this.parseBundleName(trimmed)) {
                return;
            }
            if (this.parseAbilityState(trimmed)) {
                return;
            }
            this.parseAppState(trimmed);
        }

        private boolean parseBundleName(String trimmed) {
            if (trimmed.startsWith("bundle name [")) {
                this.currentBundleName = OpenHarmonyDevice.extractBracketContent(trimmed);
                this.isAbilityForeground = false;
                this.isAppForeground = false;
                return true;
            }
            return false;
        }

        private boolean parseAbilityState(String trimmed) {
            if (trimmed.startsWith("state #")) {
                this.isAbilityForeground = trimmed.contains("state #FOREGROUND");
                return true;
            }
            return false;
        }

        private void parseAppState(String trimmed) {
            if (!trimmed.startsWith("app state #")) {
                return;
            }
            this.isAppForeground = trimmed.contains("app state #FOREGROUND");
            if (!this.isAbilityForeground || !this.isAppForeground || this.currentBundleName == null) {
                return;
            }
            if (this.foregroundApps.contains(this.currentBundleName)) {
                return;
            }
            this.foregroundApps.add(this.currentBundleName);
        }

        List<String> getResult() {
            return this.foregroundApps;
        }
    }
}

