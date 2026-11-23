/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.Response
 *  com.huawei.deveco.insight.ohos.common.enums.UnitKey
 *  com.huawei.deveco.insight.ohos.model.dto.config.Ftrace
 *  com.huawei.deveco.insight.ohos.processor.sessiondata.SessionDataCacheManager
 *  com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping
 *  com.huawei.deveco.insight.ohos.service.config.CustomConfigService
 *  com.huawei.deveco.insight.ohos.service.nativeheap.NativeSnapshotCacheManager
 *  com.huawei.deveco.insight.ohos.utils.DocumentUtils
 *  com.huawei.deveco.insight.ohos.utils.JsonUtil
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  com.huawei.deveco.insight.ohos.utils.ValidateUtil
 *  com.huawei.deveco.insight.ohos.utils.singleton.SingletonContainer
 *  com.huawei.deveco.insight.ohos.utils.trace.TraceUtils
 */
package com.huawei.deveco.insight.ohos.processor;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.ability.grpc.TraceFilePathManager;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.Response;
import com.huawei.deveco.insight.ohos.common.enums.UnitKey;
import com.huawei.deveco.insight.ohos.model.dto.config.Ftrace;
import com.huawei.deveco.insight.ohos.model.dto.request.grpc.GrpcParams;
import com.huawei.deveco.insight.ohos.model.dto.request.grpc.StopFtraceRecordRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.grpc.StopMonitorRequest;
import com.huawei.deveco.insight.ohos.model.dto.response.StartHiprofilerResult;
import com.huawei.deveco.insight.ohos.processor.sessiondata.SessionDataCacheManager;
import com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping;
import com.huawei.deveco.insight.ohos.service.config.CustomConfigService;
import com.huawei.deveco.insight.ohos.service.grpc.HiprofilerService;
import com.huawei.deveco.insight.ohos.service.grpc.IHiprofilerPluginService;
import com.huawei.deveco.insight.ohos.service.grpc.PluginServiceManager;
import com.huawei.deveco.insight.ohos.service.nativeheap.NativeSnapshotCacheManager;
import com.huawei.deveco.insight.ohos.utils.DocumentUtils;
import com.huawei.deveco.insight.ohos.utils.JsonUtil;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.ValidateUtil;
import com.huawei.deveco.insight.ohos.utils.singleton.SingletonContainer;
import com.huawei.deveco.insight.ohos.utils.trace.TraceUtils;
import java.util.List;

@RequestMapping(path="dfx.hiprofiler")
public class HiprofilerProcessor {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(HiprofilerProcessor.class);

    @RequestMapping(path="dfx.startMonitor")
    public static synchronized Response<?> startRealtimeMonitor(JSONObject params) {
        LOGGER.info("start realtime session.");
        GrpcParams grpcParams = (GrpcParams)JsonUtil.parseObject((JSONObject)params, GrpcParams.class);
        ValidateUtil.validate((Object)grpcParams);
        HiprofilerService.getInstance().reFlushIsAppendPlugin(grpcParams);
        if (Boolean.FALSE.equals(grpcParams.getIsAppendPlugin())) {
            PluginServiceManager.getInstance().getPluginService(grpcParams.getSessionId()).forEach(IHiprofilerPluginService::clear);
            PluginServiceManager.getInstance().removePluginService(grpcParams.getSessionId());
        }
        List<IHiprofilerPluginService> pluginServices = PluginServiceManager.getInstance().initPluginService(grpcParams.getSessionId(), grpcParams.getDeviceKey(), grpcParams.getDataMask());
        pluginServices.forEach(pluginService -> {
            pluginService.getPluginName();
            if (!pluginService.start()) {
                TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)("Failed to start" + pluginService.getPluginName())).fluentPut("TEMPLATE", (Object)grpcParams.getSessionName()));
                LOGGER.warn("start plugin service error.");
            }
        });
        StartHiprofilerResult result = HiprofilerService.getInstance().startRealtimeSession(grpcParams);
        if (result == null || result.getIsSuccess() == null || !result.getIsSuccess().booleanValue()) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start realtime session.").fluentPut("TEMPLATE", (Object)grpcParams.getSessionName()));
            LOGGER.warn("start realtime session error.");
            return Response.failure((ProfilerError)ProfilerError.HIPROFILER_ERROR);
        }
        return Response.success((Object)result);
    }

    @RequestMapping(path="dfx.stopMonitor")
    public static synchronized Response<?> stopRealtimeMonitor(JSONObject params) {
        LOGGER.info("stop realtime session.");
        StopMonitorRequest request = (StopMonitorRequest)JsonUtil.parseObject((JSONObject)params, StopMonitorRequest.class);
        ValidateUtil.validate((Object)request);
        if (!HiprofilerService.getInstance().hasRunningSession().booleanValue()) {
            LOGGER.info("no running session. session id: {}", new Object[]{request.getSessionId()});
            return Response.success();
        }
        HiprofilerService.getInstance().stopRealtimeSession(request.getSessionId(), request.getDeviceKey());
        HiprofilerService.getInstance().stopPluginService(request.getSessionId());
        return Response.success();
    }

    @RequestMapping(path="dfx.startFtraceRecord")
    public static Response<?> startRecordFtrace(JSONObject params) {
        LOGGER.info("start record ftrace.");
        GrpcParams grpcParams = (GrpcParams)JsonUtil.parseObject((JSONObject)params, GrpcParams.class);
        ValidateUtil.validate((Object)grpcParams);
        Ftrace ftrace = CustomConfigService.getInstance().getFtraceConfig();
        if (!HiprofilerService.getInstance().startFtraceSession(grpcParams, ftrace)) {
            TraceUtils.trace((String)"FAIL_REASON", (JSONObject)new JSONObject().fluentPut("REASON", (Object)"Failed to start ftrace.").fluentPut("TEMPLATE", (Object)grpcParams.getSessionName()));
            LOGGER.warn("start ftrace session error.");
            return Response.failure((ProfilerError)ProfilerError.HIPROFILER_ERROR);
        }
        return Response.success();
    }

    @RequestMapping(path="dfx.stopFtraceRecord")
    public static Response<?> stopRecordFtrace(JSONObject params) {
        LOGGER.info("stop record ftrace.");
        StopFtraceRecordRequest request = (StopFtraceRecordRequest)JsonUtil.parseObject((JSONObject)params, StopFtraceRecordRequest.class);
        ValidateUtil.validate((Object)request);
        HiprofilerService.getInstance().stopFtraceSession(request.getSessionId(), request.getDeviceKey());
        String ftracePath = TraceFilePathManager.getInstance().getTraceFilePath(request.getSessionId());
        LOGGER.info("stop record ftrace. path: {}", new Object[]{DocumentUtils.getRelativePath((String)ftracePath)});
        return Response.success((Object)ftracePath);
    }

    @RequestMapping(path="dfx.deleteDfxMonitor")
    public static Response<?> clearCache(JSONObject params) {
        String sessionId = params.getString("sessionId");
        if (sessionId == null) {
            return Response.failure((ProfilerError)ProfilerError.REQUEST_PARAMETER_ERROR);
        }
        LOGGER.info("clear cache. session id: {}", new Object[]{sessionId});
        PluginServiceManager.getInstance().getPluginService(sessionId).forEach(IHiprofilerPluginService::clear);
        PluginServiceManager.getInstance().removePluginService(sessionId);
        ((NativeSnapshotCacheManager)SingletonContainer.getInstance(NativeSnapshotCacheManager.class, (Object[])new Object[0])).releaseNativeSnapshotCache(sessionId);
        SessionDataCacheManager.getInstance().clearCache(sessionId, UnitKey.NATIVE_HOOK);
        return Response.success();
    }
}

