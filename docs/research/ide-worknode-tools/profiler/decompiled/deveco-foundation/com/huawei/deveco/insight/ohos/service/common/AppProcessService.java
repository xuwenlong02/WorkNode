/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.gson.Gson
 *  com.intellij.ui.jcef.JBCefBrowser
 *  com.intellij.ui.jcef.JBCefBrowserBase
 *  lombok.Generated
 *  org.cef.browser.CefBrowser
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.insight.ohos.service.common;

import com.google.gson.Gson;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.ability.schedule.ScheduledExecutorServiceFactory;
import com.huawei.deveco.insight.ohos.ability.schedule.ScheduledTaskManager;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.ProjectContext;
import com.huawei.deveco.insight.ohos.common.constant.Constant;
import com.huawei.deveco.insight.ohos.common.constant.DeviceProcessConstants;
import com.huawei.deveco.insight.ohos.common.enums.TaskActionType;
import com.huawei.deveco.insight.ohos.model.bo.DeviceProcess;
import com.huawei.deveco.insight.ohos.model.dto.ApplicationInfoUpdateDto;
import com.huawei.deveco.insight.ohos.model.dto.Device;
import com.huawei.deveco.insight.ohos.model.dto.request.process.ProcessMonitorRequest;
import com.huawei.deveco.insight.ohos.model.dto.response.StartAppResultData;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ApplicationDetail;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ApplicationResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ChangeApplicationInfo;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ProcessResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.process.Spawn;
import com.huawei.deveco.insight.ohos.service.queue.BackgroundTask;
import com.huawei.deveco.insight.ohos.service.queue.TaskQueue;
import com.huawei.deveco.insight.ohos.utils.NumberUtil;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import com.huawei.deveco.insight.ohos.utils.singleton.SingletonContainer;
import com.intellij.ui.jcef.JBCefBrowser;
import com.intellij.ui.jcef.JBCefBrowserBase;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.concurrent.FutureTask;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import lombok.Generated;
import org.cef.browser.CefBrowser;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class AppProcessService {
    @Generated
    private static final Logger LOGGER = LoggerFactory.getLogger(AppProcessService.class);
    private static volatile AppProcessService processService = null;
    private static final Map<String, ScheduledExecutorService> timeApplicationExecutorMap = new HashMap<String, ScheduledExecutorService>();
    private static final Map<String, ScheduledExecutorService> timeProcessExecutorMap = new HashMap<String, ScheduledExecutorService>();
    private static final long DELAY_MILLIS = 1000L;
    private static final int APPLICATION_INTERVAL = 3000;
    private static final int CODE_START_MODE = 0;
    private static final Pattern PATTERN_CJ_APP = Pattern.compile("^([a-zA-Z0-9_]+.)+[a-zA-Z0-9_]+$");
    private static final int MAX_RETRY_TIME = 3;
    private final List<ApplicationDetail> runningApplicationList = new ArrayList<ApplicationDetail>();
    private final List<ApplicationDetail> installedApplicationList = new ArrayList<ApplicationDetail>();
    private final List<DeviceProcess> systemProcessList = new ArrayList<DeviceProcess>();
    private final Map<String, List<DeviceProcess>> appMainProcessListMap = new HashMap<String, List<DeviceProcess>>();
    private final Map<String, List<DeviceProcess>> appExtensionProcessListMap = new HashMap<String, List<DeviceProcess>>();
    private final Map<String, List<DeviceProcess>> appRenderProcessListMap = new HashMap<String, List<DeviceProcess>>();
    private final Map<String, Boolean> debugMap = new HashMap<String, Boolean>();
    private final Map<String, String> provisionTypeMap = new HashMap<String, String>();
    private String selectedDeviceKey;
    private int appTimeoutRetryCount = 0;
    private int processTimeoutRetryCount = 0;
    private int profilerProcessTimeoutRetryCount = 0;
    private Pattern pattern = Pattern.compile("^\\S+\\s+(\\S+)");

    private AppProcessService() {
    }

    private String buildCacheKey(String deviceKey, String bundleName) {
        return deviceKey + "@" + bundleName;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static AppProcessService getInstance() {
        if (processService != null) return processService;
        Class<AppProcessService> clazz = AppProcessService.class;
        synchronized (AppProcessService.class) {
            if (processService != null) return processService;
            processService = new AppProcessService();
            // ** MonitorExit[var0] (shouldn't be in output)
            return processService;
        }
    }

    public List<Device> queryDevice() {
        return OpenHarmonyDeviceManager.getInstance().getAllDeviceInfo();
    }

    public synchronized void startMonitorApplication(IHarmonyDevice device) {
        LOGGER.info("Application monitor is start, device key is {}", (Object)StringUtil.anonymousString(device.getId()));
        if (timeApplicationExecutorMap.get(device.getId()) != null) {
            LOGGER.info("Application monitor is already start, device key is {}.", (Object)StringUtil.anonymousString(device.getId()));
            return;
        }
        this.selectedDeviceKey = device.getId();
        ScheduledExecutorService executor = ScheduledExecutorServiceFactory.createExecutor(1, "MonitorApp_" + StringUtil.anonymousString(device.getId()));
        timeApplicationExecutorMap.put(device.getId(), executor);
        executor.scheduleAtFixedRate(() -> SingletonContainer.getInstance(TaskQueue.class, new Object[0]).submitTask(BackgroundTask.createDefaultTask(new FutureTask<Void>(() -> {
            this.monitorApplication(device);
            return null;
        }), TaskActionType.MONITOR_APP)), 1000L, 3000L, TimeUnit.MILLISECONDS);
    }

    public synchronized ApplicationResponse queryApplication() {
        return ApplicationResponse.builder().installedApplications(new ArrayList<ApplicationDetail>(this.installedApplicationList)).runningApplications(new ArrayList<ApplicationDetail>(this.runningApplicationList)).systemProcesses(new ArrayList<DeviceProcess>(this.systemProcessList)).build();
    }

    public synchronized void startMonitorProcess(IHarmonyDevice device, String bundleName) {
        LOGGER.info("Process monitor is start, device key is {}.", (Object)StringUtil.anonymousString(device.getId()));
        String cacheKey = this.buildCacheKey(device.getId(), bundleName);
        if (timeProcessExecutorMap.get(cacheKey) != null) {
            LOGGER.info("Process monitor is already start, bundle name is {}.", (Object)StringUtil.anonymousString(bundleName));
            return;
        }
        ScheduledExecutorService executor = ScheduledExecutorServiceFactory.createExecutor(1, "MonitorProcess_" + StringUtil.anonymousString(bundleName));
        timeProcessExecutorMap.put(cacheKey, executor);
        executor.scheduleAtFixedRate(() -> SingletonContainer.getInstance(TaskQueue.class, new Object[0]).submitTask(BackgroundTask.createDefaultTask(new FutureTask<Void>(() -> {
            this.monitorProcess(device, bundleName);
            return null;
        }), TaskActionType.MONITOR_PROCESS)), 1000L, 3000L, TimeUnit.MILLISECONDS);
    }

    public synchronized ProcessResponse queryProcess(String deviceKey, String bundleName) {
        String cacheKey = this.buildCacheKey(deviceKey, bundleName);
        return ProcessResponse.builder().mainProcesses(new ArrayList<DeviceProcess>(this.appMainProcessListMap.getOrDefault(cacheKey, new ArrayList()))).renderProcesses(new ArrayList<DeviceProcess>(this.appRenderProcessListMap.getOrDefault(cacheKey, new ArrayList()))).extensionProcesses(new ArrayList<DeviceProcess>(this.appExtensionProcessListMap.getOrDefault(cacheKey, new ArrayList()))).build();
    }

    public synchronized void stopApplicationMonitor(String deviceKey, boolean shouldClearCache) {
        if (timeApplicationExecutorMap.get(deviceKey) != null) {
            timeApplicationExecutorMap.get(deviceKey).shutdownNow();
            timeApplicationExecutorMap.remove(deviceKey);
        }
        if (shouldClearCache && Objects.equals(this.selectedDeviceKey, deviceKey)) {
            this.runningApplicationList.clear();
            this.installedApplicationList.clear();
            this.systemProcessList.clear();
            this.selectedDeviceKey = null;
        }
    }

    public synchronized void stopApplicationMonitorAll() {
        this.shutDownAndClearTimeExecutorMap(timeApplicationExecutorMap);
        this.runningApplicationList.clear();
        this.installedApplicationList.clear();
        this.systemProcessList.clear();
        this.selectedDeviceKey = null;
    }

    public synchronized void stopProcessMonitor(String deviceKey, String bundleName, boolean shouldClearCache) {
        String cacheKey = this.buildCacheKey(deviceKey, bundleName);
        if (timeProcessExecutorMap.get(cacheKey) != null) {
            timeProcessExecutorMap.get(cacheKey).shutdownNow();
            timeProcessExecutorMap.remove(cacheKey);
        }
        if (shouldClearCache) {
            this.clearBundleProcessCache(deviceKey, bundleName);
            this.debugMap.remove(cacheKey);
            this.provisionTypeMap.remove(cacheKey);
        }
    }

    public synchronized void stopProcessMonitorAll() {
        this.shutDownAndClearTimeExecutorMap(timeProcessExecutorMap);
        this.clearProcessCacheAll();
        this.debugMap.clear();
        this.provisionTypeMap.clear();
    }

    public boolean getApplicationDebugInfo(IHarmonyDevice device, String bundleName) {
        Optional<String> applicationDebugInfo = device.getApplicationDebugInfo(bundleName);
        if (applicationDebugInfo.isEmpty()) {
            LOGGER.info("get application debug info is empty");
            return false;
        }
        return this.isApplicationDebug(applicationDebugInfo.get());
    }

    public void startMonitorProfiledProcess(IHarmonyDevice device, ProcessMonitorRequest request) {
        String taskKey = String.format(Locale.ENGLISH, "MonitorProfiledProcess_%d", request.getPid());
        String taskPid = request.getPid().toString();
        this.profilerProcessTimeoutRetryCount = 0;
        ScheduledTaskManager.getInstance().addTask(taskKey, () -> SingletonContainer.getInstance(TaskQueue.class, new Object[0]).submitTask(BackgroundTask.createDefaultTask(new FutureTask<Void>(() -> {
            this.monitorProfilerProcess(device, request, taskPid);
            return null;
        }), TaskActionType.MONITOR_PROFILER_PROCESS)));
        ScheduledTaskManager.getInstance().scheduleTaskAtFixedRate(taskKey, 3000L, TimeUnit.MILLISECONDS);
    }

    private void monitorProfilerProcess(IHarmonyDevice device, ProcessMonitorRequest request, String taskPid) {
        LOGGER.info("The profiled process pid is {}.", (Object)request.getPid());
        Optional<String> profiledProcessInfo = device.queryProcessInfoByPid(request.getPid());
        if (profiledProcessInfo.isEmpty() || !profiledProcessInfo.get().contains(taskPid) || this.isProcessStop(profiledProcessInfo.get())) {
            if (this.profilerProcessTimeoutRetryCount < 3) {
                ++this.profilerProcessTimeoutRetryCount;
                LOGGER.warn("Profiled process info check failed, retry count: {}", (Object)this.profilerProcessTimeoutRetryCount);
                return;
            }
            this.invokeTerminalCallbackFunction(this.constructTerminatingResponse(request, DeviceProcessConstants.DeviceProcessStatus.DEAD.getValue()));
            LOGGER.warn("The profiled process was unexpectedly closed, stopping the recording. PID: {}", (Object)request.getPid());
            return;
        }
        this.profilerProcessTimeoutRetryCount = 0;
    }

    private boolean isProcessStop(String info) {
        Matcher matcher = this.pattern.matcher(info);
        return matcher.find() && "Z".equals(matcher.group(1));
    }

    public void updateMainProcessInfo(int processId, String deviceKey, StartAppResultData startAppResultData) {
        ArrayList<DeviceProcess> list = new ArrayList<DeviceProcess>();
        if (processId != 0) {
            list.add(this.constructTerminatingSignal(processId, startAppResultData.getBundleName(), DeviceProcessConstants.DeviceProcessStatus.DEAD.getValue(), startAppResultData.isDebug()));
        }
        list.add(this.constructTerminatingSignal(startAppResultData.getPid(), startAppResultData.getBundleName(), DeviceProcessConstants.DeviceProcessStatus.ALIVE.getValue(), startAppResultData.isDebug()));
        this.invokeTerminalCallbackFunction(ProcessResponse.builder().deviceKey(deviceKey).bundleName(startAppResultData.getBundleName()).isDebug(startAppResultData.isDebug()).appProvisionType(startAppResultData.getType()).mainProcesses(list).renderProcesses(Collections.emptyList()).extensionProcesses(Collections.emptyList()).build());
    }

    public void stopMonitorProfiledProcess(IHarmonyDevice device, ProcessMonitorRequest request) {
        String taskKey = String.format(Locale.ENGLISH, "MonitorProfiledProcess_%d", request.getPid());
        ScheduledTaskManager.getInstance().shutdownNow(taskKey);
        ScheduledTaskManager.getInstance().removeTask(taskKey);
    }

    public String getAppProvisionType(IHarmonyDevice device, String bundleName) {
        Optional<String> appProvisionTypeInfo = device.getAppProvisionType(bundleName);
        if (appProvisionTypeInfo.isEmpty()) {
            LOGGER.info("get app provision type is empty");
            return "";
        }
        return this.getAppProvisionType(appProvisionTypeInfo.get());
    }

    public String getAppProfileable(IHarmonyDevice device, String bundleName) {
        Optional<String> profileableInfo = device.getAppProfileable(bundleName);
        if (profileableInfo.isEmpty()) {
            LOGGER.info("get app profileable is empty");
            return "";
        }
        return this.getProfileable(profileableInfo.get());
    }

    public boolean isReleaseAppProvisionType(String deviceKey, String bundleName) {
        Optional<IHarmonyDevice> device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("isReleaseAppProvisionType, device is empty");
            throw new ProfilerException(ProfilerError.DEVICE_EMPTY);
        }
        String provisionType = this.getAppProvisionType(device.get(), bundleName);
        return "\"release\"".replace("\"", "").equals(provisionType);
    }

    public boolean getApplicationTypeInfo(IHarmonyDevice device, String bundleName) {
        Optional<String> applicationDebugInfo = device.getApplicationTypeInfo(bundleName);
        if (applicationDebugInfo.isEmpty()) {
            LOGGER.info("get application type info is empty");
            return false;
        }
        return this.isCangjieApplication(applicationDebugInfo.get());
    }

    private boolean isCangjieApplication(String debugInfo) {
        String[] infoArray;
        for (String info : infoArray = debugInfo.split(String.valueOf('\n'))) {
            Matcher matcher;
            String[] debugInfoArray = info.split(":");
            if (debugInfoArray.length < 2 || !debugInfoArray[0].contains("\"srcEntrance\"") || !(matcher = PATTERN_CJ_APP.matcher(debugInfoArray[1].substring(2, debugInfoArray[1].length() - 2))).matches()) continue;
            return true;
        }
        return false;
    }

    private void shutDownAndClearTimeExecutorMap(Map<String, ScheduledExecutorService> executorServiceMap) {
        for (Map.Entry<String, ScheduledExecutorService> executorEntry : executorServiceMap.entrySet()) {
            if (executorEntry.getValue() == null) continue;
            executorEntry.getValue().shutdownNow();
        }
        executorServiceMap.clear();
    }

    private boolean isSocketResultNotValid(String result) {
        return result.contains("Get parameter") || result.contains("[Fail]") || Objects.equals(result, "verify") || result.contains("execute sendRemoteCommand exception");
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void monitorApplication(IHarmonyDevice device) {
        String runningSystemApplications;
        boolean isGetRunningAppFailed;
        if (!timeApplicationExecutorMap.containsKey(device.getId())) {
            return;
        }
        String appNames = device.getInstalledApplications();
        boolean isGetAppNamesFailed = this.isSocketResultNotValid(appNames);
        if (isGetAppNamesFailed) {
            LOGGER.warn("get installed application error");
        }
        if (isGetRunningAppFailed = this.isSocketResultNotValid(runningSystemApplications = device.getRunningSystemApplications())) {
            LOGGER.warn("get running system application error");
        }
        AppProcessService appProcessService = this;
        synchronized (appProcessService) {
            if (isGetAppNamesFailed || isGetRunningAppFailed) {
                if (this.appTimeoutRetryCount < 3) {
                    ++this.appTimeoutRetryCount;
                    return;
                }
                this.sendSystemProcessAndApplications(device, new ArrayList<DeviceProcess>(), new ArrayList<ApplicationDetail>());
                this.systemProcessList.clear();
                this.runningApplicationList.clear();
                this.installedApplicationList.clear();
                return;
            }
            this.appTimeoutRetryCount = 0;
            List<DeviceProcess> processes = this.getProcesses(runningSystemApplications);
            List<ApplicationDetail> appList = this.getApplicationList(appNames);
            ArrayList<DeviceProcess> systemProcess = new ArrayList();
            if (device.isHarmonyDevice()) {
                systemProcess = this.filterSystemProcess(processes, appList);
            }
            this.distinguishApplications(processes, appList);
            this.sendSystemProcessAndApplications(device, systemProcess, appList);
            this.systemProcessList.clear();
            this.runningApplicationList.clear();
            this.installedApplicationList.clear();
            this.systemProcessList.addAll(systemProcess);
            appList.forEach(e -> {
                if (e.getStatus().equals(DeviceProcessConstants.ApplicationStatus.RUNNING.getValue())) {
                    this.runningApplicationList.add((ApplicationDetail)e);
                } else {
                    this.installedApplicationList.add((ApplicationDetail)e);
                }
            });
        }
    }

    private synchronized void sendSystemProcessAndApplications(IHarmonyDevice device, List<DeviceProcess> systemProcess, List<ApplicationDetail> appList) {
        List<ApplicationDetail> changedApplication;
        List<Object> changedProcess = new ArrayList();
        if (device.isHarmonyDevice()) {
            changedProcess = this.getChangedSystemProcess(systemProcess);
        }
        if ((changedApplication = this.getChangedApplication(appList)).isEmpty() && changedProcess.isEmpty()) {
            return;
        }
        String jsonStr = new Gson().toJson((Object)ChangeApplicationInfo.builder().deviceKey(device.getId()).systemProcesses(changedProcess).applications(changedApplication).build());
        String command = String.format(Locale.ENGLISH, "window.appSystemCallback(JSON.stringify(%s));", jsonStr);
        Optional.ofNullable(ProjectContext.getJbCefBrowser()).map(JBCefBrowserBase::getCefBrowser).ifPresent(cefBrowser -> cefBrowser.executeJavaScript(command, cefBrowser.getURL(), 0));
    }

    private synchronized List<ApplicationDetail> getChangedApplication(List<ApplicationDetail> applications) {
        ArrayList<ApplicationDetail> changedApplication = new ArrayList<ApplicationDetail>();
        ArrayList<ApplicationDetail> oldApplicationVec = new ArrayList<ApplicationDetail>();
        oldApplicationVec.addAll(this.runningApplicationList);
        oldApplicationVec.addAll(this.installedApplicationList);
        for (ApplicationDetail application : oldApplicationVec) {
            ApplicationDetail matchingApp = applications.stream().filter(app -> application.getBundleName().equals(app.getBundleName())).findFirst().orElse(null);
            if (matchingApp == null) {
                LOGGER.info("UnInstalled application is {}", (Object)StringUtil.anonymousString(application.getBundleName()));
                application.setStatus(DeviceProcessConstants.ApplicationStatus.UNINSTALLED.getValue());
                changedApplication.add(application);
                continue;
            }
            if (application.getStatus().equals(matchingApp.getStatus())) continue;
            changedApplication.add(matchingApp);
        }
        for (ApplicationDetail application : applications) {
            boolean isNewApplication = oldApplicationVec.stream().noneMatch(app -> application.getBundleName().equals(app.getBundleName()));
            if (!isNewApplication) continue;
            changedApplication.add(application);
        }
        return changedApplication;
    }

    private synchronized List<DeviceProcess> getChangedSystemProcess(List<DeviceProcess> systemProcesses) {
        ArrayList<DeviceProcess> changedProcess = new ArrayList<DeviceProcess>();
        List<DeviceProcess> oldSystemProcessVec = this.systemProcessList;
        for (DeviceProcess systemProcess : oldSystemProcessVec) {
            DeviceProcess matchingProcess = systemProcesses.stream().filter(pro -> systemProcess.getPid().equals(pro.getPid())).findFirst().orElse(null);
            if (matchingProcess == null) {
                LOGGER.info("Dead system process: PID is {}, name is {}", (Object)systemProcess.getPid(), (Object)StringUtil.anonymousString(systemProcess.getProcessName()));
                systemProcess.setStatus(DeviceProcessConstants.DeviceProcessStatus.DEAD.getValue());
                changedProcess.add(systemProcess);
                continue;
            }
            if (!this.processChanged(systemProcess, matchingProcess)) continue;
            changedProcess.add(matchingProcess);
        }
        for (DeviceProcess systemProcess : systemProcesses) {
            boolean isNewProcess = oldSystemProcessVec.stream().noneMatch(process -> systemProcess.getPid().equals(process.getPid()));
            if (!isNewProcess) continue;
            changedProcess.add(systemProcess);
        }
        return changedProcess;
    }

    private void monitorProcess(IHarmonyDevice device, String bundleName) {
        String cacheKey = this.buildCacheKey(device.getId(), bundleName);
        if (!timeProcessExecutorMap.containsKey(cacheKey)) {
            return;
        }
        Optional<String> spawn = device.getSpawn();
        ApplicationInfoUpdateDto applicationInfoUpdateDto = ApplicationInfoUpdateDto.builder().appProvisionType("").bundleName(bundleName).isDebug(false).build();
        if (spawn.isEmpty()) {
            if (this.processTimeoutRetryCount < 3) {
                ++this.processTimeoutRetryCount;
                return;
            }
            this.updateApplications(device.getId(), new ArrayList<DeviceProcess>(), applicationInfoUpdateDto);
            this.clearBundleProcessCache(device.getId(), bundleName);
            return;
        }
        if (this.isSocketResultNotValid(spawn.get())) {
            LOGGER.warn("Failed to get spawn, cause: result is invalid.");
            return;
        }
        Spawn spawnPid = this.getSpawnPid(this.getProcesses(spawn.get()));
        applicationInfoUpdateDto.setSpawnPid(spawnPid);
        Optional<String> debugInfo = device.getApplicationDebugInfo(bundleName);
        Optional<String> appProvisionTypeInfo = device.getAppProvisionType(bundleName);
        if (debugInfo.isEmpty() || appProvisionTypeInfo.isEmpty()) {
            if (this.processTimeoutRetryCount < 3) {
                ++this.processTimeoutRetryCount;
                return;
            }
            this.updateApplications(device.getId(), new ArrayList<DeviceProcess>(), applicationInfoUpdateDto);
            this.clearBundleProcessCache(device.getId(), bundleName);
            return;
        }
        if (this.isSocketResultNotValid(debugInfo.get()) || this.isSocketResultNotValid(appProvisionTypeInfo.get())) {
            LOGGER.warn("Failed to get debugInfo and appProvisionTypeInfo, cause: result is invalid.");
            return;
        }
        boolean isDebug = this.isApplicationDebug(debugInfo.get());
        String appProvisionType = this.getAppProvisionType(appProvisionTypeInfo.get());
        Optional<String> profileableInfo = device.getAppProfileable(bundleName);
        String profileable = profileableInfo.isPresent() ? this.getProfileable(profileableInfo.get()) : "";
        applicationInfoUpdateDto.setDebug(isDebug);
        applicationInfoUpdateDto.setAppProvisionType(appProvisionType);
        applicationInfoUpdateDto.setProfileable(profileable);
        Optional<String> application = device.getApplication(bundleName);
        if (application.isEmpty()) {
            if (this.processTimeoutRetryCount < 3) {
                ++this.processTimeoutRetryCount;
                return;
            }
            this.updateApplications(device.getId(), new ArrayList<DeviceProcess>(), applicationInfoUpdateDto);
            this.clearBundleProcessCache(device.getId(), bundleName);
            return;
        }
        if (this.isSocketResultNotValid(application.get())) {
            LOGGER.warn("Failed to get application info, cause: result is invalid.");
            return;
        }
        this.processTimeoutRetryCount = 0;
        List<DeviceProcess> processes = this.getProcesses(application.get());
        processes.forEach(process -> process.setLocalHandleEnabled(this.isLibArkJsRuntimeDiagLoaded(device, process.getPid())));
        this.updateApplications(device.getId(), processes, applicationInfoUpdateDto);
    }

    private boolean isApplicationDebug(String debugInfo) {
        String[] infoArray;
        for (String info : infoArray = debugInfo.split(String.valueOf('\n'))) {
            String[] debugInfoArray = info.split(":");
            if (debugInfoArray.length < 2 || !debugInfoArray[0].contains("\"debug\"")) continue;
            return debugInfoArray[1].contains("true");
        }
        return false;
    }

    private String getAppProvisionType(String appProvisionTypeInfo) {
        String[] infoArray;
        for (String info : infoArray = appProvisionTypeInfo.split(String.valueOf('\n'))) {
            String[] provisionTypeInfoArr = info.split(":");
            if (provisionTypeInfoArr.length < 2 || !provisionTypeInfoArr[0].contains("\"appProvisionType\"")) continue;
            if (provisionTypeInfoArr[1].contains("\"release\"")) {
                return "\"release\"".replace("\"", "");
            }
            if (!provisionTypeInfoArr[1].contains("\"debug\"")) continue;
            return "\"debug\"".replace("\"", "");
        }
        return "";
    }

    private String getProfileable(String profileableInfo) {
        String[] infoArray;
        for (String info : infoArray = profileableInfo.split(String.valueOf('\n'))) {
            String[] profileableInfoArr = info.split(":");
            if (profileableInfoArr.length < 2 || !profileableInfoArr[0].contains("\"profileable\"") || !profileableInfoArr[1].contains("true")) continue;
            return "true";
        }
        return "false";
    }

    private void updateApplications(String deviceKey, List<DeviceProcess> processes, ApplicationInfoUpdateDto applicationInfoUpdateDto) {
        ArrayList<DeviceProcess> mainProcesses = new ArrayList<DeviceProcess>();
        ArrayList<DeviceProcess> renderProcesses = new ArrayList<DeviceProcess>();
        ArrayList<DeviceProcess> extensionProcesses = new ArrayList<DeviceProcess>();
        String bundleName = applicationInfoUpdateDto.getBundleName();
        boolean isDebug = applicationInfoUpdateDto.isDebug();
        String appProvisionType = applicationInfoUpdateDto.getAppProvisionType();
        String profileable = applicationInfoUpdateDto.getProfileable();
        this.updateProcessesInfo(processes, mainProcesses, renderProcesses, extensionProcesses, applicationInfoUpdateDto);
        List<DeviceProcess> changedMainProcesses = this.getChangedApplicationProcesses(deviceKey, mainProcesses, DeviceProcessConstants.ProcessType.MAIN_PROCESS, bundleName);
        List<DeviceProcess> changedRenderProcesses = this.getChangedApplicationProcesses(deviceKey, renderProcesses, DeviceProcessConstants.ProcessType.RENDER_PROCESS, bundleName);
        List<DeviceProcess> changedExtensionProcesses = this.getChangedApplicationProcesses(deviceKey, extensionProcesses, DeviceProcessConstants.ProcessType.EXTENSION_PROCESS, bundleName);
        ProcessResponse processInfo = ProcessResponse.builder().deviceKey(deviceKey).bundleName(bundleName).isDebug(isDebug).appProvisionType(appProvisionType).profileable(profileable).mainProcesses(changedMainProcesses).renderProcesses(changedRenderProcesses).extensionProcesses(changedExtensionProcesses).build();
        if (this.applicationInfoChanged(processInfo)) {
            String jsonStr = new Gson().toJson((Object)processInfo);
            String command = String.format(Locale.ENGLISH, "window.processCallback(JSON.stringify(%s));", jsonStr);
            Optional.ofNullable(ProjectContext.getJbCefBrowser()).map(JBCefBrowserBase::getCefBrowser).ifPresent(cefBrowser -> cefBrowser.executeJavaScript(command, cefBrowser.getURL(), 0));
        }
        processInfo = ProcessResponse.builder().deviceKey(deviceKey).bundleName(bundleName).isDebug(isDebug).appProvisionType(appProvisionType).profileable(profileable).mainProcesses(mainProcesses).renderProcesses(renderProcesses).extensionProcesses(extensionProcesses).build();
        this.updateRenderOrExtensionProcessInfo(processInfo);
    }

    private void updateProcessesInfo(List<DeviceProcess> processes, List<DeviceProcess> mainProcesses, List<DeviceProcess> renderProcesses, List<DeviceProcess> extensionProcesses, ApplicationInfoUpdateDto applicationInfoUpdateDto) {
        boolean isDebug = applicationInfoUpdateDto.isDebug();
        String appProvisionType = applicationInfoUpdateDto.getAppProvisionType();
        String profileable = applicationInfoUpdateDto.getProfileable();
        String bundleName = applicationInfoUpdateDto.getBundleName();
        Spawn spawnPid = applicationInfoUpdateDto.getSpawnPid() == null ? new Spawn() : applicationInfoUpdateDto.getSpawnPid();
        for (DeviceProcess process : processes) {
            process.setDebug(isDebug);
            process.setAppProvisionType(appProvisionType);
            process.setProfileable(profileable);
            process.setStatus(DeviceProcessConstants.DeviceProcessStatus.ALIVE.getValue());
            if (this.findCount(spawnPid.getNWebSpawnPid(), process) > 0 || Objects.equals(process.getProcessName(), bundleName + ":render")) {
                process.setType(DeviceProcessConstants.ProcessType.RENDER_PROCESS.getValue());
                renderProcesses.add(process);
                continue;
            }
            int count = this.findCount(spawnPid.getAppSpawnPid(), process);
            int cjAppCount = this.findCount(spawnPid.getCjappSpawnPid(), process);
            if (cjAppCount > 0) {
                process.setCangjieProcess(true);
            }
            if (Objects.equals(bundleName, process.getProcessName())) {
                process.setType(DeviceProcessConstants.ProcessType.MAIN_PROCESS.getValue());
                mainProcesses.add(process);
                continue;
            }
            if (count <= 0 && process.getPpid() != 1 && cjAppCount <= 0) continue;
            process.setType(DeviceProcessConstants.ProcessType.EXTENSION_PROCESS.getValue());
            extensionProcesses.add(process);
        }
    }

    private synchronized void updateRenderOrExtensionProcessInfo(ProcessResponse processInfo) {
        if (processInfo.getBundleName().isEmpty()) {
            return;
        }
        String cacheKey = this.buildCacheKey(processInfo.getDeviceKey(), processInfo.getBundleName());
        this.debugMap.put(cacheKey, processInfo.isDebug());
        this.provisionTypeMap.put(cacheKey, processInfo.getAppProvisionType());
        this.appMainProcessListMap.put(cacheKey, processInfo.getMainProcesses());
        this.appRenderProcessListMap.put(cacheKey, processInfo.getRenderProcesses());
        this.appExtensionProcessListMap.put(cacheKey, processInfo.getExtensionProcesses());
    }

    private boolean applicationInfoChanged(ProcessResponse processInfo) {
        return !processInfo.getMainProcesses().isEmpty() || !processInfo.getRenderProcesses().isEmpty() || !processInfo.getExtensionProcesses().isEmpty() || this.isApplicationDebugChanged(processInfo) || this.isAppProvisionTypeChanged(processInfo);
    }

    private synchronized boolean isApplicationDebugChanged(ProcessResponse processInfo) {
        String cacheKey = this.buildCacheKey(processInfo.getDeviceKey(), processInfo.getBundleName());
        if (!this.debugMap.containsKey(cacheKey)) {
            return true;
        }
        return !this.debugMap.get(cacheKey).equals(processInfo.isDebug());
    }

    private synchronized boolean isAppProvisionTypeChanged(ProcessResponse processInfo) {
        String cacheKey = this.buildCacheKey(processInfo.getDeviceKey(), processInfo.getBundleName());
        if (!this.provisionTypeMap.containsKey(cacheKey)) {
            return true;
        }
        return !this.provisionTypeMap.get(cacheKey).equals(processInfo.getAppProvisionType());
    }

    private synchronized List<DeviceProcess> getChangedApplicationProcesses(String deviceKey, List<DeviceProcess> processes, DeviceProcessConstants.ProcessType processType, String bundleName) {
        DeviceProcess item;
        ArrayList<DeviceProcess> changedProcess = new ArrayList<DeviceProcess>();
        List<DeviceProcess> oldProcesses = this.getHistoryProcesses(deviceKey, processType, bundleName);
        for (DeviceProcess oldProcess : oldProcesses) {
            item = processes.stream().filter(pro -> oldProcess.getPid().equals(pro.getPid())).findFirst().orElse(null);
            if (item == null) {
                oldProcess.setStatus(DeviceProcessConstants.DeviceProcessStatus.DEAD.getValue());
                changedProcess.add(oldProcess);
                continue;
            }
            if (!this.processChanged(oldProcess, item)) continue;
            changedProcess.add(item);
        }
        for (DeviceProcess systemProcess : processes) {
            item = oldProcesses.stream().filter(process -> systemProcess.getPid().equals(process.getPid())).findFirst().orElse(null);
            if (item != null) continue;
            changedProcess.add(systemProcess);
        }
        return changedProcess;
    }

    private boolean processChanged(DeviceProcess oldProcess, DeviceProcess newProcess) {
        if (!oldProcess.getPid().equals(newProcess.getPid())) {
            return true;
        }
        if (!oldProcess.getPpid().equals(newProcess.getPpid())) {
            return true;
        }
        if (!oldProcess.getProcessName().equals(newProcess.getProcessName())) {
            return true;
        }
        if (oldProcess.isDebug() != newProcess.isDebug()) {
            return true;
        }
        if (oldProcess.isLocalHandleEnabled() != newProcess.isLocalHandleEnabled()) {
            return true;
        }
        return !oldProcess.getStatus().equals(newProcess.getStatus());
    }

    private List<DeviceProcess> getHistoryProcesses(String deviceKey, DeviceProcessConstants.ProcessType processType, String bundleName) {
        String cacheKey = this.buildCacheKey(deviceKey, bundleName);
        if (processType == DeviceProcessConstants.ProcessType.RENDER_PROCESS) {
            return this.appRenderProcessListMap.getOrDefault(cacheKey, new ArrayList());
        }
        if (processType == DeviceProcessConstants.ProcessType.EXTENSION_PROCESS) {
            return this.appExtensionProcessListMap.getOrDefault(cacheKey, new ArrayList());
        }
        if (processType == DeviceProcessConstants.ProcessType.MAIN_PROCESS) {
            return this.appMainProcessListMap.getOrDefault(cacheKey, new ArrayList());
        }
        return new ArrayList<DeviceProcess>();
    }

    private int findCount(List<Integer> processPids, DeviceProcess process) {
        return Math.toIntExact(processPids.stream().filter(pid -> pid.equals(process.getPpid())).count());
    }

    private Spawn getSpawnPid(List<DeviceProcess> processes) {
        ArrayList<Integer> appSpawnList = new ArrayList<Integer>();
        ArrayList<Integer> nWebSpawnList = new ArrayList<Integer>();
        ArrayList<Integer> cjappSpawnList = new ArrayList<Integer>();
        for (DeviceProcess process : processes) {
            if ("nwebspawn".equals(process.getProcessName())) {
                nWebSpawnList.add(process.getPid());
                continue;
            }
            if ("appspawn".equals(process.getProcessName()) || "appspawndf".equals(process.getProcessName())) {
                appSpawnList.add(process.getPid());
                continue;
            }
            if ("cjappspawn".equals(process.getProcessName())) {
                cjappSpawnList.add(process.getPid());
                continue;
            }
            LOGGER.warn("spawn is not app or nweb");
        }
        return Spawn.builder().nWebSpawnPid(nWebSpawnList).appSpawnPid(appSpawnList).cjappSpawnPid(cjappSpawnList).build();
    }

    private void distinguishApplications(List<DeviceProcess> processes, List<ApplicationDetail> applications) {
        for (ApplicationDetail application : applications) {
            long count = processes.stream().filter(process -> process.getProcessName().equals(application.getBundleName()) || process.getProcessName().contains(application.getBundleName() + ":")).count();
            if (count <= 0L) continue;
            application.setStatus(DeviceProcessConstants.ApplicationStatus.RUNNING.getValue());
        }
    }

    private List<DeviceProcess> filterSystemProcess(List<DeviceProcess> processes, List<ApplicationDetail> applications) {
        ArrayList<DeviceProcess> systemProcess = new ArrayList<DeviceProcess>();
        for (DeviceProcess process : processes) {
            long count = applications.stream().filter(application -> application.getBundleName().contains(process.getProcessName())).count();
            if (count != 0L || process.getPpid() != 1) continue;
            systemProcess.add(process);
        }
        return systemProcess;
    }

    private List<ApplicationDetail> getApplicationList(String result) {
        String[] applicationInfos;
        ArrayList<ApplicationDetail> applications = new ArrayList<ApplicationDetail>();
        for (String applicationInfo : applicationInfos = result.split(String.valueOf('\n') + "\t")) {
            if (applicationInfo.isEmpty() || applicationInfo.startsWith("ID: ")) continue;
            ApplicationDetail application = ApplicationDetail.builder().bundleName(applicationInfo.trim()).status(DeviceProcessConstants.ApplicationStatus.INSTALLED.getValue()).build();
            applications.add(application);
        }
        return applications;
    }

    private synchronized void clearBundleProcessCache(String deviceKey, String bundleName) {
        String cacheKey = this.buildCacheKey(deviceKey, bundleName);
        this.appMainProcessListMap.remove(cacheKey);
        this.appRenderProcessListMap.remove(cacheKey);
        this.appExtensionProcessListMap.remove(cacheKey);
    }

    private synchronized void clearProcessCacheAll() {
        this.appMainProcessListMap.clear();
        this.appRenderProcessListMap.clear();
        this.appExtensionProcessListMap.clear();
    }

    private List<DeviceProcess> getProcesses(String primalProcess) {
        String[] processData;
        ArrayList<DeviceProcess> processList = new ArrayList<DeviceProcess>();
        for (String data : processData = primalProcess.split(String.valueOf('\n'))) {
            String processName;
            Matcher matcher;
            if (data.isEmpty() || !(matcher = DeviceProcessConstants.RUNNING_SYSTEM_PATTERN.matcher(data)).matches() || (processName = matcher.group(5)).contains("bm dump -n") || processName.contains("ps -ef") || processName.matches(".*\\bgrep\\s+.*") || this.isSocketResultNotValid(processName)) continue;
            DeviceProcess process = DeviceProcess.builder().pid(NumberUtil.tryParseInt(matcher.group(2))).ppid(NumberUtil.tryParseInt(matcher.group(3))).uid(matcher.group(1)).processName(processName.trim()).isDebug(false).build();
            processList.add(process);
        }
        return processList;
    }

    private void invokeTerminalCallbackFunction(ProcessResponse response) {
        JBCefBrowser jbCefBrowser = ProjectContext.getJbCefBrowser();
        if (Objects.isNull(jbCefBrowser)) {
            LOGGER.warn("Failed to invokeTerminalCallbackFunction, caused by: JBCefBrowser is null");
            return;
        }
        CefBrowser cefBrowser = jbCefBrowser.getCefBrowser();
        String jsonStr = new Gson().toJson((Object)response);
        cefBrowser.executeJavaScript(String.format(Locale.ENGLISH, "window.processCallback(JSON.stringify(%s));", jsonStr), cefBrowser.getURL(), 0);
    }

    private ProcessResponse constructTerminatingResponse(ProcessMonitorRequest request, String status) {
        return ProcessResponse.builder().deviceKey(request.getDeviceKey()).bundleName(request.getBundleName()).isDebug(false).appProvisionType("").mainProcesses(Collections.singletonList(this.constructTerminatingSignal(request.getPid(), request.getBundleName(), status, false))).renderProcesses(Collections.emptyList()).extensionProcesses(Collections.emptyList()).build();
    }

    private DeviceProcess constructTerminatingSignal(Integer pid, String processName, String status, boolean debuggable) {
        DeviceProcess deviceProcess = new DeviceProcess();
        deviceProcess.setProcessName(processName);
        deviceProcess.setPid(pid);
        deviceProcess.setStatus(status);
        deviceProcess.setDebug(debuggable);
        deviceProcess.setType(DeviceProcessConstants.ProcessType.MAIN_PROCESS.getValue());
        return deviceProcess;
    }

    private boolean isLibArkJsRuntimeDiagLoaded(IHarmonyDevice device, Integer pid) {
        String maps = device.getProcessMaps(pid).orElse("");
        return Arrays.stream(Constant.ARK_LOCAL_HANDLE_PLUGIN_MODULE).anyMatch(maps::contains);
    }

    public List<String> getForegroundApplications(IHarmonyDevice device) {
        return device.getForegroundApplications();
    }

    @Generated
    public String getSelectedDeviceKey() {
        return this.selectedDeviceKey;
    }
}

