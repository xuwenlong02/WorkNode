/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.ability.connect.connectserver.ConnectServerWrapper
 *  com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice
 *  com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.Response
 *  com.huawei.deveco.insight.ohos.common.constant.ArkExecuteType
 *  com.huawei.deveco.insight.ohos.common.enums.UnitKey
 *  com.huawei.deveco.insight.ohos.dao.ArkVmProfilerDao
 *  com.huawei.deveco.insight.ohos.manager.TimeManager
 *  com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkExecuteRequest
 *  com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkQueryRequest
 *  com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkReleaseDataRequest
 *  com.huawei.deveco.insight.ohos.model.dto.request.common.CommonExecuteRequest
 *  com.huawei.deveco.insight.ohos.model.dto.request.common.CommonQueryRequest
 *  com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkInstanceMetadata
 *  com.huawei.deveco.insight.ohos.model.dto.response.hiperf.HiPerfThreadCallStack
 *  com.huawei.deveco.insight.ohos.processor.sessiondata.SessionDataCacheManager
 *  com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping
 *  com.huawei.deveco.insight.ohos.service.ark.ArkCpuService
 *  com.huawei.deveco.insight.ohos.service.ark.ArkRecordManager
 *  com.huawei.deveco.insight.ohos.service.common.AppProcessService
 *  com.huawei.deveco.insight.ohos.service.file.JsTraceFileService
 *  com.huawei.deveco.insight.ohos.utils.JsonUtil
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  com.huawei.deveco.insight.ohos.utils.ValidateUtil
 *  com.huawei.deveco.insight.ohos.utils.singleton.SingletonContainer
 *  com.huawei.deveco.insight.ohos.utils.trace.TraceUtils
 *  com.intellij.openapi.application.ApplicationManager
 */
package com.huawei.deveco.insight.ohos.processor.arkheap;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.ability.connect.connectserver.ConnectServerWrapper;
import com.huawei.deveco.insight.ohos.ability.deepcode.SymbolSystemFacade;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.Response;
import com.huawei.deveco.insight.ohos.common.constant.ArkExecuteType;
import com.huawei.deveco.insight.ohos.common.enums.UnitKey;
import com.huawei.deveco.insight.ohos.dao.ArkVmProfilerDao;
import com.huawei.deveco.insight.ohos.manager.TimeManager;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkExecuteRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkQueryRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkReleaseDataRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.common.CommonExecuteRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.common.CommonQueryRequest;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkCpuStateLane;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkInstanceMetadata;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkMergedCallstackDetail;
import com.huawei.deveco.insight.ohos.model.dto.response.hiperf.HiPerfThreadCallStack;
import com.huawei.deveco.insight.ohos.processor.sessiondata.SessionDataCacheManager;
import com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping;
import com.huawei.deveco.insight.ohos.service.ark.ArkConnectService;
import com.huawei.deveco.insight.ohos.service.ark.ArkCpuService;
import com.huawei.deveco.insight.ohos.service.ark.ArkRecordManager;
import com.huawei.deveco.insight.ohos.service.common.AppProcessService;
import com.huawei.deveco.insight.ohos.service.file.JsTraceFileService;
import com.huawei.deveco.insight.ohos.utils.JsonUtil;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.ValidateUtil;
import com.huawei.deveco.insight.ohos.utils.singleton.SingletonContainer;
import com.huawei.deveco.insight.ohos.utils.trace.TraceUtils;
import com.intellij.openapi.application.ApplicationManager;
import java.util.Collections;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.TimeUnit;

@RequestMapping(path="ark.profiler")
public class ArkProfilerProcessor {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(ArkProfilerProcessor.class);

    @RequestMapping(path="ark.startCpuProfiler")
    public static Response<?> startArkProfiler(JSONObject params) {
        ArkExecuteRequest request = (ArkExecuteRequest)JsonUtil.parseObject((JSONObject)params, ArkExecuteRequest.class);
        ValidateUtil.validate((Object)request);
        if (AppProcessService.getInstance().isReleaseAppProvisionType(request.getDeviceKey(), request.getBundleName())) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start cpuProfiler, cause:release signed app is not supported.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to startCpuProfiler, Release signed app is not supported.");
            return Response.failure((ProfilerError)ProfilerError.NOT_SUPPORTED_RELEASE_APP);
        }
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(request.getDeviceKey());
        if (device.isEmpty() || "Offline".equals(((IHarmonyDevice)device.get()).getStatus().getValue())) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start cpuProfiler, cause:device is empty or offline.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to startArkProfiler, cause device is empty or offline.");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        ApplicationManager.getApplication().executeOnPooledThread(() -> ((SymbolSystemFacade)SingletonContainer.getInstance(SymbolSystemFacade.class, (Object[])new Object[0])).init());
        ArkRecordManager arkRecordManager = ArkRecordManager.getInstance();
        arkRecordManager.initData(ArkExecuteType.PROFILER, request.getSessionId());
        arkRecordManager.creatArkRecordService(request.getPid().intValue());
        if (!arkRecordManager.executeArkTask(request, ArkExecuteType.PROFILER_START, params)) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start cpuProfiler, cause:ark vm is error.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to start ark cpu profiler, cause ark vm is error.");
            return Response.failure((ProfilerError)ProfilerError.PLUGIN_START_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="ark.stopCpuProfiler")
    public static Response<?> stopArkProfiler(JSONObject params) {
        ArkExecuteRequest request = (ArkExecuteRequest)JsonUtil.parseObject((JSONObject)params, ArkExecuteRequest.class);
        ValidateUtil.validate((Object)request);
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(request.getDeviceKey());
        if (device.isEmpty() || "Offline".equals(((IHarmonyDevice)device.get()).getStatus().getValue())) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to stop cpuProfiler, cause:device is empty or offline.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to stopArkProfiler, cause device is empty or offline.");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        ArkRecordManager arkRecordManager = ArkRecordManager.getInstance();
        if (!arkRecordManager.executeArkTask(request, ArkExecuteType.PROFILER_STOP, params)) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to stop cpuProfiler, cause:ark vm is error.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to stop ark cpu profiler, cause ark vm is error.");
            ConnectServerWrapper.getInstance().sendMessage(request.getPid().intValue(), "{'stopDebugger'}");
            ArkConnectService.getInstance().releaseConnect(request.getPid(), request.getDeviceKey());
            ArkConnectService.getInstance().removeEventListener(request.getPid());
            return Response.failure((ProfilerError)ProfilerError.PLUGIN_STOP_ERROR);
        }
        ConnectServerWrapper.getInstance().sendMessage(request.getPid().intValue(), "{'stopDebugger'}");
        ArkConnectService.getInstance().releaseConnect(request.getPid(), request.getDeviceKey());
        ArkConnectService.getInstance().removeEventListener(request.getPid());
        return Response.success();
    }

    @RequestMapping(path="ark.parseCpuProfiler")
    public static Response<?> parseArkProfiler(JSONObject params) {
        ArkExecuteRequest request = (ArkExecuteRequest)JsonUtil.parseObject((JSONObject)params, ArkExecuteRequest.class);
        ValidateUtil.validate((Object)request);
        ArkRecordManager arkRecordManager = ArkRecordManager.getInstance();
        if (!arkRecordManager.executeArkTask(request, ArkExecuteType.PROFILER_PARSE, params)) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to stop cpuProfiler, cause:parse error.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
            LOGGER.warn("Failed to parse ark cpu profile, cause parse error.");
            return Response.failure((ProfilerError)ProfilerError.FILE_PARSING_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="ark.queryCpuState")
    public static Response<?> queryCpuStateList(JSONObject params) {
        CommonQueryRequest request = (CommonQueryRequest)JsonUtil.parseObject((JSONObject)params, CommonQueryRequest.class);
        ValidateUtil.validate((Object)request);
        long startRecordTime = (long)((double)request.getStartRecordTime().longValue() * 1000.0);
        long startTime = (long)((double)request.getStartTime().longValue() / 1000.0 + (double)startRecordTime);
        long endTime = (long)((double)request.getEndTime().longValue() / 1000.0 + (double)startRecordTime);
        List cpuStates = ArkVmProfilerDao.getInstance().selectArkCpuStates(request.getSessionId(), request.getTid().intValue(), startTime, endTime, startRecordTime);
        LOGGER.info("ArkCpuStates, startTime = {}, endTime = {}, size = {}", new Object[]{startTime, endTime, cpuStates.size()});
        return Response.success((Object)new ArkCpuStateLane(cpuStates));
    }

    @RequestMapping(path="ark.queryMergedCallStack")
    public static Response<?> queryMergedCallStack(JSONObject params) {
        ArkQueryRequest request = (ArkQueryRequest)JsonUtil.parseObject((JSONObject)params, ArkQueryRequest.class);
        ValidateUtil.validate((Object)request);
        long diffTime = ArkProfilerProcessor.getDiffTime(request.getSessionId(), request.getDeviceKey());
        long startRecordTime = (long)((double)request.getStartRecordTime().longValue() * 1000.0);
        long startTime = (long)((double)request.getStartTime().longValue() / 1000.0 + (double)startRecordTime) - diffTime;
        long endTime = (long)((double)request.getEndTime().longValue() / 1000.0 + (double)startRecordTime) - diffTime;
        Optional arkCpuService = ArkRecordManager.getInstance().getArkCpuService(request.getSessionId());
        if (arkCpuService.isEmpty() || request.getTid().isEmpty()) {
            return Response.success((Object)new ArkMergedCallstackDetail(Collections.emptyList()));
        }
        return Response.success((Object)new ArkMergedCallstackDetail(((ArkCpuService)arkCpuService.get()).queryMergeDataByTime(request.getTid(), startTime, endTime)));
    }

    @RequestMapping(path="ark.queryIcicleCallStack")
    public static Response<?> queryIcicleCallStack(JSONObject params) {
        ArkQueryRequest request = (ArkQueryRequest)JsonUtil.parseObject((JSONObject)params, ArkQueryRequest.class);
        ValidateUtil.validate((Object)request);
        Optional arkCpuService = ArkRecordManager.getInstance().getArkCpuService(request.getSessionId());
        if (arkCpuService.isEmpty()) {
            return Response.success((Object)new ArkMergedCallstackDetail(Collections.emptyList()));
        }
        List hiPerfNodes = ((ArkCpuService)arkCpuService.get()).queryIcicleCallStackByTime(request.getTid(), request.getStartRecordTime() * 1000L - ArkProfilerProcessor.getDiffTime(request.getSessionId(), request.getDeviceKey()));
        LOGGER.info("ArkCallStack, size = {}", new Object[]{hiPerfNodes.size()});
        return Response.success((Object)new HiPerfThreadCallStack(hiPerfNodes, request.getTid()));
    }

    @RequestMapping(path="ark.queryArkCpuTidMetadata")
    public static Response<?> queryArkMetadata(JSONObject params) {
        CommonExecuteRequest request = (CommonExecuteRequest)JsonUtil.parseObject((JSONObject)params, CommonExecuteRequest.class);
        ValidateUtil.validate((Object)request);
        return Response.success((Object)new ArkInstanceMetadata(ArkRecordManager.getInstance().queryInstanceMetadata(request.getSessionId(), request.getPid())));
    }

    @RequestMapping(path="ark.deleteSessionForJsCpu")
    public static Response<?> releaseDataForArkProfiler(JSONObject params) {
        ArkReleaseDataRequest request = (ArkReleaseDataRequest)JsonUtil.parseObject((JSONObject)params, ArkReleaseDataRequest.class);
        ValidateUtil.validate((Object)request);
        SessionDataCacheManager.getInstance().clearCache(request.getSessionId(), UnitKey.CPU_PROFILE);
        ArkRecordManager.getInstance().releaseArkCpuProfilerService(request.getSessionId());
        JsTraceFileService.getInstance().cleanCache(request.getSessionId());
        return Response.success();
    }

    private static long getDiffTime(String sessionId, String deviceKey) {
        return TimeManager.getInstance().getDiffMonoTime(sessionId, deviceKey, TimeUnit.MICROSECONDS);
    }
}

