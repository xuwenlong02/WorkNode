/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice
 *  com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager
 *  com.huawei.deveco.insight.ohos.common.NotificationError
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.ProfilerException
 *  com.huawei.deveco.insight.ohos.common.Response
 *  com.huawei.deveco.insight.ohos.common.enums.HiPerfEventType
 *  com.huawei.deveco.insight.ohos.manager.TimeManager
 *  com.huawei.deveco.insight.ohos.model.dto.HiPerfPath
 *  com.huawei.deveco.insight.ohos.model.dto.response.StartAppResultData
 *  com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping
 *  com.huawei.deveco.insight.ohos.service.common.AppProcessService
 *  com.huawei.deveco.insight.ohos.service.file.FileManager
 *  com.huawei.deveco.insight.ohos.utils.BalloonNotification
 *  com.huawei.deveco.insight.ohos.utils.JsonUtil
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  com.huawei.deveco.insight.ohos.utils.StringUtil
 *  com.huawei.deveco.insight.ohos.utils.ValidateUtil
 *  com.huawei.deveco.insight.ohos.utils.annotations.ParsedJson
 *  com.huawei.deveco.insight.ohos.utils.trace.TraceUtils
 *  com.intellij.notification.NotificationType
 */
package com.huawei.deveco.insight.ohos.processor;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.common.NotificationError;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.Response;
import com.huawei.deveco.insight.ohos.common.enums.HiPerfEventType;
import com.huawei.deveco.insight.ohos.manager.TimeManager;
import com.huawei.deveco.insight.ohos.model.dto.HiPerfPath;
import com.huawei.deveco.insight.ohos.model.dto.request.StartAppDto;
import com.huawei.deveco.insight.ohos.model.dto.request.hiperf.HiPerfLaunchStartRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.hiperf.HiPerfStartRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.launch.MonitorAppStartRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.launch.StopMonitorAppStartRequest;
import com.huawei.deveco.insight.ohos.model.dto.response.StartAppResultData;
import com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping;
import com.huawei.deveco.insight.ohos.service.common.AppProcessService;
import com.huawei.deveco.insight.ohos.service.file.FileManager;
import com.huawei.deveco.insight.ohos.service.launch.StartAppService;
import com.huawei.deveco.insight.ohos.utils.BalloonNotification;
import com.huawei.deveco.insight.ohos.utils.JsonUtil;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import com.huawei.deveco.insight.ohos.utils.ValidateUtil;
import com.huawei.deveco.insight.ohos.utils.annotations.ParsedJson;
import com.huawei.deveco.insight.ohos.utils.trace.TraceUtils;
import com.intellij.notification.NotificationType;
import java.io.IOException;
import java.util.Optional;

@RequestMapping(path="hdc.command")
public class HdcCommandProcessor {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(HdcCommandProcessor.class);

    @RequestMapping(path="hdc.addForwardPort")
    public static Response<?> addForwardPort(JSONObject params) {
        String deviceKey = params.getString("deviceKey");
        Optional addForwardDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (addForwardDevice.isEmpty()) {
            LOGGER.warn("Failed to addForwardPort, OpenHarmonyDeviceManager getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        String forwardPort = params.getString("forwardPort");
        if (!((IHarmonyDevice)addForwardDevice.get()).addForwardPort(forwardPort).booleanValue()) {
            LOGGER.warn("HdcCommandHandler addForwardPort, addForwardPort failed");
            return Response.failure((ProfilerError)ProfilerError.FPORT_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.removeForwardPort")
    public static Response<?> removeForwardPort(JSONObject params) {
        String deviceKey = params.getString("deviceKey");
        Optional removeForwardDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (removeForwardDevice.isEmpty()) {
            LOGGER.warn("Failed to removeForwardPort, OpenHarmonyDeviceManager getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        String forwardPort = params.getString("forwardPort");
        if (!((IHarmonyDevice)removeForwardDevice.get()).removeForwardPort(forwardPort).booleanValue()) {
            LOGGER.warn("Failed to removeForwardPort, removeForwardPort return false, forwardPort is {}.", new Object[]{forwardPort});
            return Response.failure((ProfilerError)ProfilerError.FPORT_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.startHiProfiler")
    public static Response<?> startHiProfiler(JSONObject params) {
        String deviceKey = params.getString("deviceKey");
        Optional startHiProfilerDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (startHiProfilerDevice.isEmpty()) {
            LOGGER.warn("Failed to startHiProfiler, OpenHarmonyDeviceManager getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        if (!((IHarmonyDevice)startHiProfilerDevice.get()).startHiProfiler().booleanValue()) {
            LOGGER.warn("Failed to startHiProfiler, startHiProfiler return false");
            return Response.failure((ProfilerError)ProfilerError.PLUGIN_START_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.stopHiProfiler")
    public static Response<?> stopHiProfiler(JSONObject params) {
        String deviceKey = params.getString("deviceKey");
        Optional stopHiProfilerDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (stopHiProfilerDevice.isEmpty()) {
            LOGGER.warn("Failed to stopHiProfiler, OpenHarmonyDeviceManager getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        if (!((IHarmonyDevice)stopHiProfilerDevice.get()).stopHiProfiler().booleanValue()) {
            LOGGER.warn("Failed to stopHiProfiler, stopHiProfiler return false");
            return Response.failure((ProfilerError)ProfilerError.PLUGIN_STOP_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.startHiPerfRecord")
    public static Response<?> startHiPerfRecord(@ParsedJson HiPerfStartRequest request) {
        String deviceKey = request.getDeviceKey();
        if (HdcCommandProcessor.isReleaseAndNotProfileable(deviceKey, request.getBundleName())) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start HiPerfRecord, cause:release signed app is not supported.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to startHiPerfRecord, Release signed app is not supported.");
            return Response.failure((ProfilerError)ProfilerError.NOT_SUPPORTED_RELEASE_APP);
        }
        Optional startHiPerfDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (startHiPerfDevice.isEmpty()) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start HiPerfRecord, cause:device is empty or offline.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to startHiPerfRecord, OpenHarmonyDeviceManager getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        Integer pid = request.getPid();
        int eventType = HiPerfEventType.NORMAL.getType();
        if ("FileSystem".equals(request.getSessionName())) {
            eventType = HiPerfEventType.HMFS.getType();
        }
        if (!((IHarmonyDevice)startHiPerfDevice.get()).startHiPerfRecord(pid, eventType).booleanValue()) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start hiperf record, cause:startHiPerfRecord commands failed.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to startHiPerfRecord, startHiPerfRecord return false, pid is {}.", new Object[]{pid});
            return Response.failure((ProfilerError)ProfilerError.PLUGIN_START_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.startHiPerfLaunchRecord")
    public static Response<?> startHiPerfLaunchRecord(@ParsedJson HiPerfLaunchStartRequest request) {
        String deviceKey = request.getDeviceKey();
        if (HdcCommandProcessor.isReleaseAndNotProfileable(deviceKey, request.getBundleName())) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start HiPerfLaunchRecord, cause:release signed app is not supported.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to start HiPerfLaunchRecord, Release signed app is not supported.");
            return Response.failure((ProfilerError)ProfilerError.NOT_SUPPORTED_RELEASE_APP);
        }
        Optional startHiPerfLaunchDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (startHiPerfLaunchDevice.isEmpty() || "Offline".equals(((IHarmonyDevice)startHiPerfLaunchDevice.get()).getStatus().getValue())) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start HiPerfLaunchRecord, cause:device is empty or offline.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to startHiPerfLaunchRecord, OpenHarmonyDeviceManager getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        String bundleName = request.getBundleName();
        String sessionId = request.getSessionId();
        if (!((IHarmonyDevice)startHiPerfLaunchDevice.get()).startHiPerfLaunchRecord(bundleName, sessionId).booleanValue()) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start HiPerfLaunchRecord, cause:startHiPerfLaunchRecord commands failed.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to startHiPerfLaunchRecord, startHiPerfLaunchRecord return false, bundleName is {}, sessionId is {}.", new Object[]{StringUtil.anonymousString((String)bundleName), sessionId});
            return Response.failure((ProfilerError)ProfilerError.PLUGIN_START_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.stopHiPerfRecord")
    public static Response<?> stopHiPerfRecord(JSONObject params) {
        String traceDir;
        try {
            traceDir = FileManager.getInstance().getInsightTracePath().getCanonicalPath();
        }
        catch (IOException e) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to stop hiPerfRecord, cause:release signed app is not supported.").fluentPut("TEMPLATE", (Object)params.getString("sessionName")));
            LOGGER.warn("Failed to startHiPerfLaunchRecord, Release signed app is not supported.");
            LOGGER.warn("Failed to stopHiPerfRecord, get trace path failed, IOException occurred {}.", new Object[]{e.getMessage()});
            return Response.failure((ProfilerError)ProfilerError.SERVER_INTERNAL_ERROR);
        }
        HiPerfPath hiPerfPath = new HiPerfPath(traceDir);
        Integer pid = params.getInteger("pid");
        String deviceKey = params.getString("deviceKey");
        Optional stopHiPerfDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (stopHiPerfDevice.isEmpty() || "Offline".equals(((IHarmonyDevice)stopHiPerfDevice.get()).getStatus().getValue())) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start hiPerfRecord, cause:device is empty or offline.").fluentPut("TEMPLATE", (Object)params.getString("sessionName")));
            LOGGER.warn("Failed to stopHiPerfRecord, OpenHarmonyDeviceManager getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        if (!((IHarmonyDevice)stopHiPerfDevice.get()).stopHiPerfRecord(pid, hiPerfPath).booleanValue()) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to stop hiPerfRecord, cause:stopHiPerfRecord commands failed.").fluentPut("TEMPLATE", (Object)params.getString("sessionName")));
            LOGGER.warn("Failed to stopHiPerfRecord, stopHiPerfRecord return false, pid is {}.", new Object[]{pid});
            return Response.failure((ProfilerError)ProfilerError.PLUGIN_STOP_ERROR);
        }
        return Response.success((Object)hiPerfPath);
    }

    @RequestMapping(path="hdc.sendFile")
    public static Response<?> sendFile(JSONObject params) {
        String deviceKey = params.getString("deviceKey");
        Optional sendFileDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (sendFileDevice.isEmpty()) {
            LOGGER.warn("Failed to send file, OpenHarmonyDeviceManager getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        String srcFilePath = params.getString("srcFilePath");
        String destFilePath = params.getString("destFilePath");
        if (!((IHarmonyDevice)sendFileDevice.get()).sendFile(srcFilePath, destFilePath).booleanValue()) {
            LOGGER.warn("Failed to send file, cause sendFile result is false");
            return Response.failure((ProfilerError)ProfilerError.FILE_PARSING_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.receiveFile")
    public static Response<?> receiveFile(JSONObject params) {
        String deviceKey = params.getString("deviceKey");
        Optional receiveFileDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (receiveFileDevice.isEmpty()) {
            LOGGER.warn("Failed to receive file, OpenHarmonyDeviceManager getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        String srcFilePath = params.getString("srcFilePath");
        String destFilePath = params.getString("destFilePath");
        if (!((IHarmonyDevice)receiveFileDevice.get()).receiveFile(srcFilePath, destFilePath).booleanValue()) {
            LOGGER.warn("Failed to receive file, cause receiveFile result is false");
            return Response.failure((ProfilerError)ProfilerError.FILE_IO_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.nativeHookCmd")
    public static Response<?> nativeHookCmd(JSONObject params) {
        String deviceKey = params.getString("deviceKey");
        Optional nativeHookDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (nativeHookDevice.isEmpty()) {
            LOGGER.warn("Failed to execute native hook command, getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        if (!((IHarmonyDevice)nativeHookDevice.get()).nativeHookCmd().booleanValue()) {
            LOGGER.warn("Failed to execute native hook command");
            return Response.failure((ProfilerError)ProfilerError.PLUGIN_INTERNAL_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.killApp")
    public static Response<?> killApp(JSONObject params) {
        if (!params.containsKey("bundleName") || !params.containsKey("deviceKey")) {
            return Response.failure((ProfilerError)ProfilerError.PARSE_PARAMETER_ERROR);
        }
        String bundleName = params.getString("bundleName");
        String deviceKey = params.getString("deviceKey");
        if (bundleName.isEmpty() || deviceKey.isEmpty()) {
            return Response.failure((ProfilerError)ProfilerError.PARSE_PARAMETER_ERROR);
        }
        Optional startAppDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (startAppDevice.isEmpty()) {
            LOGGER.warn("Failed to execute killApp command, cause getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        ((IHarmonyDevice)startAppDevice.get()).stopApp(bundleName);
        return Response.success();
    }

    @RequestMapping(path="hdc.killAndStartApp")
    public static Response<?> killAndStartApp(JSONObject params) {
        StartAppResultData startAppResultData;
        TraceUtils.trace((String)"LAUNCH_MODE", (JSONObject)new JSONObject().fluentPut("MODE", (Object)"auto"));
        StartAppDto startAppDto = (StartAppDto)JsonUtil.parseObject((JSONObject)params, StartAppDto.class);
        ValidateUtil.validate((Object)startAppDto);
        Optional startAppDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(startAppDto.getDeviceKey());
        if (startAppDevice.isEmpty()) {
            TraceUtils.trace((String)"launchFailed", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Empty device."));
            LOGGER.warn("Failed to execute killAndStartApp command, cause getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        try {
            startAppResultData = StartAppService.getInstance().startApp(startAppDto.getBundleName(), startAppDto.getCollectedDataType(), (IHarmonyDevice)startAppDevice.get(), startAppDto.isStartFtrace());
            if (startAppResultData == null) {
                LOGGER.warn("Failed to execute startApp command, cause startAppResultData is null");
                TraceUtils.trace((String)"launchFailed", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start app."));
                BalloonNotification.show((String)NotificationError.START_APP_FAILED_ERROR.getContent(), (NotificationType)NotificationType.ERROR);
                return Response.failure((ProfilerError)ProfilerError.START_APP_ERROR);
            }
            if (startAppResultData.isLocked()) {
                LOGGER.warn("Failed to execute startApp command, cause screen is locked");
                TraceUtils.trace((String)"launchFailed", (JSONObject)new JSONObject().fluentPut("REASON", (Object)" Locked screen."));
                return Response.failure((ProfilerError)ProfilerError.START_APP_LOCK_ERROR);
            }
        }
        catch (ProfilerException e) {
            TraceUtils.trace((String)"launchFailed", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start app."));
            BalloonNotification.show((String)NotificationError.START_APP_FAILED_ERROR.getContent(), (NotificationType)NotificationType.ERROR);
            return Response.failure((ProfilerError)e.getInsightError());
        }
        StartAppResultData copyAppResultData = startAppResultData.clone();
        copyAppResultData.setBundleName(StringUtil.anonymousString((String)copyAppResultData.getBundleName()));
        copyAppResultData.setProcessName(StringUtil.anonymousString((String)copyAppResultData.getProcessName()));
        LOGGER.info("StartApp result is {}", new Object[]{JSON.toJSONString((Object)copyAppResultData)});
        AppProcessService.getInstance().updateMainProcessInfo(startAppDto.getProcessId(), startAppDto.getDeviceKey(), startAppResultData);
        return Response.success((Object)startAppResultData);
    }

    @RequestMapping(path="hdc.monitorAppStart")
    public static Response<?> monitorAppStart(JSONObject params) {
        Optional<StartAppResultData> startAppResultData;
        TraceUtils.trace((String)"LAUNCH_MODE", (JSONObject)new JSONObject().fluentPut("MODE", (Object)"manual"));
        MonitorAppStartRequest request = (MonitorAppStartRequest)JsonUtil.parseObject((JSONObject)params, MonitorAppStartRequest.class);
        ValidateUtil.validate((Object)request);
        try {
            startAppResultData = StartAppService.getInstance().waitAppLaunch(request);
        }
        catch (ProfilerException e) {
            TraceUtils.trace((String)"wait app launch failed", null);
            BalloonNotification.show((String)NotificationError.MANUAL_LAUNCH_FAILED_ERROR.getContent(), (NotificationType)NotificationType.ERROR);
            return Response.failure((ProfilerError)e.getInsightError());
        }
        if (startAppResultData.isEmpty()) {
            return Response.failure((ProfilerError)ProfilerError.APP_LAUNCH_TIMEOUT);
        }
        StartAppResultData copyAppResultData = startAppResultData.get().clone();
        copyAppResultData.setBundleName(StringUtil.anonymousString((String)copyAppResultData.getBundleName()));
        copyAppResultData.setProcessName(StringUtil.anonymousString((String)copyAppResultData.getProcessName()));
        LOGGER.info("StartApp result is {}", new Object[]{JSON.toJSONString((Object)copyAppResultData)});
        AppProcessService.getInstance().updateMainProcessInfo(0, request.getDeviceKey(), startAppResultData.get());
        return Response.success((Object)startAppResultData.get());
    }

    @RequestMapping(path="hdc.stopMonitorAppStart")
    public static Response<?> stopMonitorAppStart(@ParsedJson StopMonitorAppStartRequest request) {
        StartAppService.getInstance().stopMonitorAppStart(request);
        return Response.success();
    }

    @RequestMapping(path="hdc.queryVariablePlugin")
    public static Response<?> queryVariablePlugin(JSONObject params) {
        String deviceKey = params.getString("deviceKey");
        Optional queryVariablePlugin = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (queryVariablePlugin.isEmpty()) {
            LOGGER.warn("execute queryGpuPluginIfExist command, getDeviceByKey failed");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        return Response.success((Object)((IHarmonyDevice)queryVariablePlugin.get()).queryPlugins());
    }

    @RequestMapping(path="hdc.syncTimestamps")
    public static Response<?> syncTimeSnapshot(JSONObject params) {
        String deviceKey = params.getString("deviceKey");
        String sessionId = params.getString("sessionId");
        if (TimeManager.getInstance().updateTimeFromDevice(sessionId, deviceKey)) {
            return Response.success();
        }
        return Response.failure((ProfilerError)ProfilerError.SYNC_TIMESTAMP);
    }

    private static boolean isReleaseAndNotProfileable(String deviceKey, String bundleName) {
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            return false;
        }
        String provisionType = AppProcessService.getInstance().getAppProvisionType((IHarmonyDevice)device.get(), bundleName);
        boolean isRelease = "\"release\"".replace("\"", "").equals(provisionType);
        if (!isRelease) {
            return false;
        }
        String profileable = AppProcessService.getInstance().getAppProfileable((IHarmonyDevice)device.get(), bundleName);
        return "false".equals(profileable);
    }
}

