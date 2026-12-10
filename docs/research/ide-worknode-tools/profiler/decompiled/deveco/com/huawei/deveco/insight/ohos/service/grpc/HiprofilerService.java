/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.ability.schedule.ScheduledTaskManager
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.ProfilerException
 *  com.huawei.deveco.insight.ohos.common.enums.UnitKey
 *  com.huawei.deveco.insight.ohos.manager.TimeManager
 *  com.huawei.deveco.insight.ohos.model.dto.config.Ftrace
 *  com.huawei.deveco.insight.ohos.utils.StringUtil
 *  io.grpc.StatusRuntimeException
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.commons.lang3.ObjectUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.insight.ohos.service.grpc;

import com.huawei.deveco.insight.ohos.ability.grpc.GrpcClient;
import com.huawei.deveco.insight.ohos.ability.grpc.HiProfilerManager;
import com.huawei.deveco.insight.ohos.ability.grpc.ReaderDeque;
import com.huawei.deveco.insight.ohos.ability.grpc.common.CommonUtil;
import com.huawei.deveco.insight.ohos.ability.grpc.common.GrpcConstants;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfiguratorManager;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.ProfilerServiceTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.session.SessionConfigurator;
import com.huawei.deveco.insight.ohos.ability.schedule.ScheduledTaskManager;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.enums.UnitKey;
import com.huawei.deveco.insight.ohos.manager.TimeManager;
import com.huawei.deveco.insight.ohos.model.dto.config.Ftrace;
import com.huawei.deveco.insight.ohos.model.dto.request.grpc.FtraceConfig;
import com.huawei.deveco.insight.ohos.model.dto.request.grpc.GrpcParams;
import com.huawei.deveco.insight.ohos.model.dto.response.StartHiprofilerResult;
import com.huawei.deveco.insight.ohos.service.grpc.HiProfilerEventService;
import com.huawei.deveco.insight.ohos.service.grpc.HiProfilerEventServiceManager;
import com.huawei.deveco.insight.ohos.service.grpc.IHiprofilerPluginService;
import com.huawei.deveco.insight.ohos.service.grpc.PluginServiceManager;
import com.huawei.deveco.insight.ohos.service.grpc.PluginUnitKey;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import io.grpc.StatusRuntimeException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.lang3.ObjectUtils;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class HiprofilerService {
    @Generated
    private static final Logger LOGGER = LoggerFactory.getLogger(HiprofilerService.class);
    private static final int WAIT_READER_QUEUE_HAS_NO_NEXT_SLEEP_MILLS = 200;
    private static final int WAIT_READER_QUEUE_HAS_NO_NEXT_TIMEOUT_MILLS = 10000;
    private static volatile HiprofilerService instance = null;
    private static final String KEEP_SESSION_TASK_KEY = "grpcKeepSession_%d";
    private static final String FETCH_DATA_TASK_KEY = "grpcFetchData_%d";
    private static final String SYNC_TIME_TASK_KEY = "syncTimestamp_%s";
    private static final String HANDLE_PLUGIN_STATE_TASK_KEY = "grpcPluginState_%d";
    private static final int[] SUPPORT_PLUGIN_EVENT_MIN_VERSION = new int[]{1, 0};
    private static final List<String> EVENTS = List.of("sched/sched_switch", "power/suspend_resume", "sched/sched_wakeup", "sched/sched_wakeup_new", "sched/sched_waking", "sched/sched_process_exit", "sched/sched_process_free", "task/task_newtask", "task/task_rename", "power/cpu_frequency", "power/cpu_idle");
    private static final List<String> HMFS_EVENT_LIST = List.of("block/block_rq_issue", "block/block_rq_complete", "hmfs/hmfs_read_enter", "hmfs/hmfs_read_exit", "hmfs/hmfs_write_enter", "hmfs/hmfs_write_exit");
    private GrpcClient grpcClient = null;
    private String frontendSessionId = "";
    private final List<Integer> realtimeSessionList = new ArrayList<Integer>();
    private Integer traceSessionId = 0;

    private HiprofilerService() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static HiprofilerService getInstance() {
        if (instance != null) return instance;
        Class<HiprofilerService> clazz = HiprofilerService.class;
        synchronized (HiprofilerService.class) {
            if (instance != null) return instance;
            instance = new HiprofilerService();
            // ** MonitorExit[var0] (shouldn't be in output)
            return instance;
        }
    }

    public synchronized StartHiprofilerResult startRealtimeSession(GrpcParams params) {
        LOGGER.info("Start realtime session. id: {}, append: {}, dataMask: {}", new Object[]{params.getSessionId(), params.getIsAppendPlugin(), params.getDataMask()});
        if (!this.initHiprofiler(params)) {
            return StartHiprofilerResult.failedResult();
        }
        Integer grpcSessionId = this.creatSession(params, GrpcConstants.SessionMode.ONLINE);
        LOGGER.info("Creat session. grpc session id: {}", (Object)grpcSessionId);
        if (grpcSessionId == 0) {
            return StartHiprofilerResult.failedResult();
        }
        this.startKeepSession(grpcSessionId);
        Optional<ProfilerServiceTypes.StartSessionResponse> startSessionResponse = this.startSession(grpcSessionId);
        if (startSessionResponse.isEmpty()) {
            return StartHiprofilerResult.failedResult();
        }
        List<CommonTypes.ProfilerPluginState> pluginStatusList = startSessionResponse.get().getPluginStatusList();
        boolean enableProfilerEvent = this.enableProfilerEvent(params.getDataMask(), pluginStatusList);
        if (enableProfilerEvent && !this.subscribeProfilerEvt(params, grpcSessionId)) {
            LOGGER.warn("Filed subsProfilerEvt. grpc session id: {}", (Object)grpcSessionId);
            return StartHiprofilerResult.failedResult();
        }
        if (!this.startFetchData(params.getSessionId(), grpcSessionId)) {
            return StartHiprofilerResult.failedResult();
        }
        if (this.frontendSessionId.isEmpty() && "HomePage".equals(params.getSessionId())) {
            this.startSyncTimeTask(params.getSessionId(), params.getDeviceKey());
        }
        this.frontendSessionId = params.getSessionId();
        this.realtimeSessionList.add(grpcSessionId);
        return new StartHiprofilerResult(true, enableProfilerEvent);
    }

    public synchronized boolean startFtraceSession(GrpcParams params, Ftrace ftrace) {
        LOGGER.info("Start ftrace session. id: {}, append: {}, dataMask: {}", new Object[]{params.getSessionId(), params.getIsAppendPlugin(), params.getDataMask()});
        FtraceConfig ftraceConfig = params.getFtraceConfig();
        if (ftraceConfig == null) {
            ftraceConfig = new FtraceConfig();
            params.setFtraceConfig(ftraceConfig);
        }
        ftraceConfig.setCategories(ftrace.getCategories());
        ftraceConfig.setEvents(EVENTS);
        ftraceConfig.setLiteMode(ftrace.isLiteMode());
        if ("Time".equals(params.getSessionName()) || "Network".equals(params.getSessionName())) {
            ftraceConfig.setCategories(List.of("app"));
            ftraceConfig.setEvents(Collections.emptyList());
        } else if ("FileSystem".equals(params.getSessionName())) {
            ftraceConfig.setEvents(Stream.concat(EVENTS.stream(), HMFS_EVENT_LIST.stream()).collect(Collectors.toList()));
        }
        params.setIsAppendPlugin(true);
        if (!this.initHiprofiler(params)) {
            return false;
        }
        Integer grpcSessionId = this.creatSession(params, GrpcConstants.SessionMode.OFFLINE);
        LOGGER.info("Creat session. grpc session id: {}", (Object)grpcSessionId);
        if (grpcSessionId == 0) {
            return false;
        }
        this.traceSessionId = grpcSessionId;
        this.frontendSessionId = params.getSessionId();
        this.startKeepSession(grpcSessionId);
        return this.startSession(grpcSessionId).isPresent();
    }

    public synchronized void stopRealtimeSession(String frontendSessionId, String deviceKey) {
        LOGGER.info("Stop realtime session. session id: {}, deviceKey: {}", (Object)frontendSessionId, (Object)StringUtil.anonymousString((String)deviceKey));
        if (this.realtimeSessionList.isEmpty()) {
            LOGGER.info("Realtime session is empty.");
            return;
        }
        this.realtimeSessionList.forEach(grpcSessionId -> {
            LOGGER.info("Start to stop session. id: {}", grpcSessionId);
            this.stopKeepSessionTask((int)grpcSessionId);
            this.stopSession((Integer)grpcSessionId);
            this.destroySession((Integer)grpcSessionId);
            this.stopFetchDataTask((int)grpcSessionId);
            this.stopSubsProfilerEvtTask((int)grpcSessionId);
            LOGGER.info("End to stop session. id: {}", grpcSessionId);
        });
        this.stopFrontendSyncTimeTask(frontendSessionId);
        this.stopEventHandTask(frontendSessionId);
        LOGGER.info("Stop all plugin.");
        PluginServiceManager.getInstance().markAllPluginBufferCompleted(frontendSessionId);
        this.realtimeSessionList.clear();
        this.frontendSessionId = "";
        this.killHiprofiler(deviceKey);
    }

    private void stopEventHandTask(String frontendSessionId) {
        List<CompletableFuture> futures = HiProfilerEventServiceManager.getInstance().getServiceList(frontendSessionId).stream().map(service -> CompletableFuture.runAsync(service::stop)).toList();
        CompletableFuture<Void> allOf = CompletableFuture.allOf(futures.toArray(new CompletableFuture[0]));
        try {
            allOf.get();
        }
        catch (ProfilerException | InterruptedException | ExecutionException e) {
            LOGGER.warn("Stop plugin event service error, session id: {}.", (Object)frontendSessionId, (Object)e);
        }
        HiProfilerEventServiceManager.getInstance().remove(frontendSessionId);
        LOGGER.warn("Stop plugin event service end, session id: {}.", (Object)frontendSessionId);
    }

    private void stopFrontendSyncTimeTask(String frontendSessionId) {
        String syncTimeTaskKey = String.format(Locale.ENGLISH, SYNC_TIME_TASK_KEY, frontendSessionId);
        ScheduledTaskManager.getInstance().shutdownNow(syncTimeTaskKey);
        ScheduledTaskManager.getInstance().removeTask(syncTimeTaskKey);
    }

    private void stopKeepSessionTask(int grpcSessionId) {
        String keepSessionTaskKey = String.format(Locale.ENGLISH, KEEP_SESSION_TASK_KEY, grpcSessionId);
        ScheduledTaskManager.getInstance().shutdownNow(keepSessionTaskKey);
        ScheduledTaskManager.getInstance().removeTask(keepSessionTaskKey);
    }

    private void stopFetchDataTask(int grpcSessionId) {
        String fetchDataTaskKey = String.format(Locale.ENGLISH, FETCH_DATA_TASK_KEY, grpcSessionId);
        Runnable task = ScheduledTaskManager.getInstance().getTask(fetchDataTaskKey);
        if (!(task instanceof FetchDataTask)) {
            LOGGER.warn("No fetch data task, task key: {}.", (Object)fetchDataTaskKey);
            return;
        }
        FetchDataTask fetchDataTask = (FetchDataTask)task;
        long startWaiteTime = System.currentTimeMillis();
        while (fetchDataTask.readerDeque.hasNext()) {
            if (System.currentTimeMillis() - startWaiteTime >= 10000L) {
                LOGGER.info("Wait grpc reader queue has no next timeout. Grpc session id: {}.", (Object)grpcSessionId);
                break;
            }
            LOGGER.info("Waiting grpc reader queue has no next. Grpc session id: {}.", (Object)grpcSessionId);
            try {
                TimeUnit.MILLISECONDS.sleep(200L);
            }
            catch (InterruptedException e) {
                LOGGER.warn("Sleep thread error.", (Throwable)e);
                break;
            }
        }
        ScheduledTaskManager.getInstance().shutdownNow(fetchDataTaskKey);
        ScheduledTaskManager.getInstance().removeTask(fetchDataTaskKey);
    }

    public synchronized void stopFtraceSession(String frontendSessionId, String deviceKey) {
        LOGGER.info("Stop trace session. session id: {}, deviceKey: {}", (Object)frontendSessionId, (Object)StringUtil.anonymousString((String)deviceKey));
        if (this.traceSessionId == 0) {
            LOGGER.info("Trace session is empty.");
            return;
        }
        String taskKey = String.format(Locale.ENGLISH, KEEP_SESSION_TASK_KEY, this.traceSessionId);
        ScheduledTaskManager.getInstance().shutdownNow(taskKey);
        ScheduledTaskManager.getInstance().removeTask(taskKey);
        this.stopSession(this.traceSessionId);
        this.destroySession(this.traceSessionId);
        this.traceSessionId = 0;
        this.frontendSessionId = "";
        this.killHiprofiler(deviceKey);
    }

    public void stopPluginService(String sessionId) {
        LOGGER.info("Stop plugin service, session id: {}.", (Object)sessionId);
        List<CompletableFuture> futures = PluginServiceManager.getInstance().getPluginService(sessionId).stream().map(service -> CompletableFuture.runAsync(service::stop)).toList();
        CompletableFuture<Void> allOf = CompletableFuture.allOf(futures.toArray(new CompletableFuture[0]));
        try {
            allOf.get();
        }
        catch (ProfilerException | InterruptedException | ExecutionException e) {
            throw new ProfilerException(ProfilerError.PLUGIN_STOP_ERROR, String.format("Stop plugin service error, session id: %s, error is %s.", sessionId, e.getMessage()));
        }
        PluginServiceManager.getInstance().removePluginService(sessionId);
        LOGGER.info("Stop plugin service end, session id: {}.", (Object)sessionId);
    }

    public Boolean hasRunningSession() {
        return !this.realtimeSessionList.isEmpty();
    }

    private boolean initHiprofiler(GrpcParams params) {
        LOGGER.info("Init hiprofiler. deviceKey: {}, dataMask: {},", (Object)StringUtil.anonymousString((String)params.getDeviceKey()), (Object)params.getDataMask());
        Boolean isAppend = (Boolean)ObjectUtils.defaultIfNull((Object)params.getIsAppendPlugin(), (Object)Boolean.FALSE);
        if (this.frontendSessionId.equals(params.getSessionId()) && isAppend.booleanValue()) {
            LOGGER.info("Init hiprofiler. append session id: {}", (Object)params.getSessionId());
            return true;
        }
        if (this.grpcClient != null) {
            this.stopRunningSession(params.getDeviceKey());
            this.killHiprofiler(params.getDeviceKey());
        }
        if (!HiProfilerManager.getInstance().initHiprofiler(params.getDeviceKey())) {
            LOGGER.warn("Failed to init hiprofiler.");
            HiProfilerManager.getInstance().shutDownHiProfiler(params.getDeviceKey());
            return false;
        }
        Integer forwardPort = HiProfilerManager.getInstance().getConnectPort();
        this.grpcClient = GrpcClient.getInstance(forwardPort);
        return true;
    }

    private void killHiprofiler(String deviceKey) {
        LOGGER.info("Kill hiprofiler. deviceKey: {}", (Object)StringUtil.anonymousString((String)deviceKey));
        if (!this.realtimeSessionList.isEmpty() || this.traceSessionId != 0) {
            LOGGER.info("kill hiprofiler. realtime session: {}, trace session: {}", (Object)this.realtimeSessionList.toString(), (Object)this.traceSessionId);
            return;
        }
        HiProfilerManager.getInstance().shutDownHiProfiler(deviceKey);
        if (this.grpcClient != null) {
            this.grpcClient.shutdown();
        }
        this.grpcClient = null;
    }

    private Integer creatSession(GrpcParams params, GrpcConstants.SessionMode mode) {
        List<PluginConfigurator> pluginConfigurators = PluginConfiguratorManager.getInstance().getPluginConfigurator(params.getDataMask());
        ProfilerServiceTypes.CreateSessionRequest request = ProfilerServiceTypes.CreateSessionRequest.newBuilder().setRequestId(CommonUtil.getRequestId()).setSessionConfig(new SessionConfigurator().setSessionMode(mode).setFrontendSessionId(params.getSessionId()).build()).addAllPluginConfigs(pluginConfigurators.stream().map(configurator -> configurator.setGrpcParams(params)).map(PluginConfigurator::build).collect(Collectors.toList())).build();
        try {
            ProfilerServiceTypes.CreateSessionResponse response = this.grpcClient.createSession(request);
            return response.getSessionId();
        }
        catch (StatusRuntimeException exception) {
            LOGGER.warn("Creat session error. {}", (Object)exception.getMessage());
            return 0;
        }
    }

    private void startKeepSession(Integer grpcSessionId) {
        Runnable task = () -> {
            ProfilerServiceTypes.KeepSessionRequest request = ProfilerServiceTypes.KeepSessionRequest.newBuilder().setRequestId(CommonUtil.getRequestId()).setSessionId(grpcSessionId).build();
            if (this.grpcClient == null) {
                LOGGER.warn("Keep session error, grpcClient is null.");
                return;
            }
            try {
                this.grpcClient.keepSession(request);
            }
            catch (StatusRuntimeException exception) {
                LOGGER.warn("Keep session error. {}", (Object)exception.getMessage());
            }
        };
        String taskKey = String.format(Locale.ENGLISH, KEEP_SESSION_TASK_KEY, grpcSessionId);
        ScheduledTaskManager.getInstance().addTask(taskKey, task);
        ScheduledTaskManager.getInstance().scheduleTaskAtFixedRate(taskKey, 10000L, TimeUnit.MILLISECONDS);
    }

    private Optional<ProfilerServiceTypes.StartSessionResponse> startSession(Integer grpcSessionId) {
        ProfilerServiceTypes.StartSessionRequest request = ProfilerServiceTypes.StartSessionRequest.newBuilder().setRequestId(CommonUtil.getRequestId()).setSessionId(grpcSessionId).build();
        try {
            ProfilerServiceTypes.StartSessionResponse startSessionResponse = this.grpcClient.startSession(request);
            return Optional.of(startSessionResponse);
        }
        catch (StatusRuntimeException exception) {
            LOGGER.warn("Start session error. {}", (Object)exception.getMessage());
            return Optional.empty();
        }
    }

    private boolean startFetchData(String sessionId, Integer grpcSessionId) {
        ProfilerServiceTypes.FetchDataRequest request = ProfilerServiceTypes.FetchDataRequest.newBuilder().setRequestId(CommonUtil.getRequestId()).setSessionId(grpcSessionId).build();
        try {
            ReaderDeque<ProfilerServiceTypes.FetchDataResponse> readerDeque = this.grpcClient.fetchData(request);
            this.startFetchDataTask(sessionId, grpcSessionId, readerDeque);
            return true;
        }
        catch (StatusRuntimeException exception) {
            LOGGER.warn("Start fetch data error. {}", (Object)exception.getMessage());
            return false;
        }
    }

    private void startFetchDataTask(String sessionId, Integer grpcSessionId, ReaderDeque<ProfilerServiceTypes.FetchDataResponse> readerDeque) {
        FetchDataTask fetchDataTask = new FetchDataTask(sessionId, readerDeque);
        String taskKey = String.format(Locale.ENGLISH, FETCH_DATA_TASK_KEY, grpcSessionId);
        ScheduledTaskManager.getInstance().addTask(taskKey, (Runnable)fetchDataTask);
        ScheduledTaskManager.getInstance().scheduleTaskWithFixedDelay(taskKey, 50L, 50L, TimeUnit.MILLISECONDS);
    }

    public void reFlushIsAppendPlugin(GrpcParams grpcParams) {
        int pluginDataMask = 0;
        List<IHiprofilerPluginService> pluginService = PluginServiceManager.getInstance().getPluginService(grpcParams.getSessionId());
        for (IHiprofilerPluginService iHiprofilerPluginService : pluginService) {
            PluginUnitKey pluginUnitKey = iHiprofilerPluginService.getClass().getAnnotation(PluginUnitKey.class);
            pluginDataMask += pluginUnitKey.unitKey().getMask();
        }
        grpcParams.setIsAppendPlugin((pluginDataMask & grpcParams.getDataMask()) == 0);
    }

    private void stopRunningSession(String deviceKey) {
        if (StringUtils.isEmpty((CharSequence)this.frontendSessionId)) {
            return;
        }
        LOGGER.info("stop running session. deviceKey: {}, frontend session: {}", (Object)StringUtil.anonymousString((String)deviceKey), (Object)this.frontendSessionId);
        this.stopRealtimeSession(this.frontendSessionId, deviceKey);
        HiprofilerService.getInstance().stopPluginService(this.frontendSessionId);
        this.stopFtraceSession(this.frontendSessionId, deviceKey);
    }

    private boolean stopSession(Integer grpcSessionId) {
        ProfilerServiceTypes.StopSessionRequest request = ProfilerServiceTypes.StopSessionRequest.newBuilder().setRequestId(CommonUtil.getRequestId()).setSessionId(grpcSessionId).build();
        try {
            this.grpcClient.stopSession(request);
            return true;
        }
        catch (StatusRuntimeException exception) {
            LOGGER.warn("stop session error. {}", (Object)exception.getMessage());
            return false;
        }
    }

    private boolean destroySession(Integer grpcSessionId) {
        ProfilerServiceTypes.DestroySessionRequest request = ProfilerServiceTypes.DestroySessionRequest.newBuilder().setRequestId(CommonUtil.getRequestId()).setSessionId(grpcSessionId).build();
        try {
            this.grpcClient.destroySession(request);
            return true;
        }
        catch (StatusRuntimeException exception) {
            LOGGER.warn("destroy session error. {}", (Object)exception.getMessage());
            return false;
        }
    }

    private void startSyncTimeTask(String frontendSessionId, String deviceKey) {
        Runnable task = () -> {
            LOGGER.info("sync timestamps. session: {}, device: {}", (Object)frontendSessionId, (Object)StringUtil.anonymousString((String)deviceKey));
            TimeManager.getInstance().updateTimeFromDevice(frontendSessionId, deviceKey);
        };
        String taskKey = String.format(Locale.ENGLISH, SYNC_TIME_TASK_KEY, frontendSessionId);
        ScheduledTaskManager.getInstance().addTask(taskKey, task);
        ScheduledTaskManager.getInstance().scheduleTaskWithFixedDelay(taskKey, 600000L, 600000L, TimeUnit.MILLISECONDS);
    }

    public boolean pushPluginData(String sessionId, CommonTypes.ProfilerPluginData pluginData) {
        ReaderDeque<CommonTypes.ProfilerPluginData> buffer = PluginServiceManager.getInstance().getPluginBuffer(sessionId, pluginData.getName());
        if (buffer == null) {
            return false;
        }
        buffer.push(pluginData);
        return true;
    }

    private boolean subscribeProfilerEvt(GrpcParams params, Integer grpcSessionId) {
        ProfilerServiceTypes.SubscribeProfilerEvtRequest request = ProfilerServiceTypes.SubscribeProfilerEvtRequest.newBuilder().setRequestId(CommonUtil.getRequestId()).setSessionId(grpcSessionId).build();
        try {
            ReaderDeque<ProfilerServiceTypes.SubscribeProfilerEvtResponse> readerDeque = this.grpcClient.subscribeProfilerEvt(request);
            return this.startSubscribeProfilerEvtTask(params.getDeviceType(), params.getSessionId(), params.getDataMask(), grpcSessionId, readerDeque);
        }
        catch (StatusRuntimeException exception) {
            LOGGER.warn("Start subsProfilerEvt error. {}", (Object)exception.getMessage());
            return false;
        }
    }

    private boolean enableProfilerEvent(Integer dataMask, List<CommonTypes.ProfilerPluginState> pluginStatusList) {
        if (UnitKey.NATIVE_HOOK.getMask() == dataMask.intValue()) {
            LOGGER.info("Native hook plugin does not support profiler event pushing capability.");
            return false;
        }
        if (CollectionUtils.isEmpty(pluginStatusList) || !this.checkPluginVersion(pluginStatusList.get(0).getVersion())) {
            LOGGER.info("HiProfiler does not support profiler event pushing capability.");
            return false;
        }
        return true;
    }

    private boolean checkPluginVersion(String version) {
        Integer[] romPluginVersion;
        if (StringUtil.isEmpty((String)version)) {
            return false;
        }
        try {
            romPluginVersion = (Integer[])Arrays.stream(version.split("\\.")).map(Integer::parseInt).toArray(Integer[]::new);
        }
        catch (NumberFormatException e) {
            LOGGER.warn("Failed to get the version for pluginState, error: {}.", (Object)e.getMessage());
            return false;
        }
        for (int i = 0; i < SUPPORT_PLUGIN_EVENT_MIN_VERSION.length; ++i) {
            if (i >= romPluginVersion.length) {
                return false;
            }
            if (romPluginVersion[i] == SUPPORT_PLUGIN_EVENT_MIN_VERSION[i]) continue;
            return romPluginVersion[i] > SUPPORT_PLUGIN_EVENT_MIN_VERSION[i];
        }
        return true;
    }

    private boolean startSubscribeProfilerEvtTask(String deviceType, String sessionId, Integer dataMask, Integer grpcSessionId, ReaderDeque<ProfilerServiceTypes.SubscribeProfilerEvtResponse> readerDeque) {
        Optional<HiProfilerEventService> serviceOptional = HiProfilerEventServiceManager.getInstance().initEventHandlerService(deviceType, sessionId, dataMask);
        if (serviceOptional.isEmpty()) {
            return false;
        }
        HiProfilerEventService hiProfilerEventService = serviceOptional.get();
        SubscribeProfilerTask subsProfilerTask = new SubscribeProfilerTask(readerDeque, hiProfilerEventService);
        String taskKey = String.format(Locale.ENGLISH, HANDLE_PLUGIN_STATE_TASK_KEY, grpcSessionId);
        ScheduledTaskManager.getInstance().addTask(taskKey, (Runnable)subsProfilerTask);
        ScheduledTaskManager.getInstance().scheduleTaskWithFixedDelay(taskKey, 50L, 50L, TimeUnit.MILLISECONDS);
        return true;
    }

    private void stopSubsProfilerEvtTask(int grpcSessionId) {
        String taskKey = String.format(Locale.ENGLISH, HANDLE_PLUGIN_STATE_TASK_KEY, grpcSessionId);
        Runnable task = ScheduledTaskManager.getInstance().getTask(taskKey);
        if (!(task instanceof SubscribeProfilerTask)) {
            LOGGER.warn("No profiler event task, task key: {}.", (Object)taskKey);
            return;
        }
        SubscribeProfilerTask subsProfilerTask = (SubscribeProfilerTask)task;
        long startWaiteTime = System.currentTimeMillis();
        while (subsProfilerTask.evtResponseReaderDeque.hasNext()) {
            if (System.currentTimeMillis() - startWaiteTime >= 10000L) {
                LOGGER.warn("Wait grpc plugin state queue event has no next timeout. Grpc session id: {}.", (Object)grpcSessionId);
                break;
            }
            try {
                TimeUnit.MILLISECONDS.sleep(200L);
            }
            catch (InterruptedException e) {
                LOGGER.warn("Wait grpc plugin state queue event has no next, sleep thread error: {}.", (Object)e.getMessage());
                break;
            }
        }
        ScheduledTaskManager.getInstance().shutdownNow(taskKey);
        ScheduledTaskManager.getInstance().removeTask(taskKey);
    }

    static class FetchDataTask
    implements Runnable {
        private String sessionId;
        private ReaderDeque<ProfilerServiceTypes.FetchDataResponse> readerDeque;

        @Override
        public void run() {
            ProfilerServiceTypes.FetchDataResponse response;
            while (this.readerDeque.hasNext() && (response = this.readerDeque.pop()) != null) {
                response.getPluginDataList().forEach(profilerPluginData -> {
                    ReaderDeque<CommonTypes.ProfilerPluginData> buffer = PluginServiceManager.getInstance().getPluginBuffer(this.sessionId, profilerPluginData.getName());
                    if (buffer == null) {
                        LOGGER.warn("No plugin buffer, session ID: {}, plugin name: {}.", (Object)this.sessionId, (Object)profilerPluginData.getName());
                        return;
                    }
                    buffer.push((CommonTypes.ProfilerPluginData)profilerPluginData);
                });
            }
        }

        @Generated
        public FetchDataTask(String sessionId, ReaderDeque<ProfilerServiceTypes.FetchDataResponse> readerDeque) {
            this.sessionId = sessionId;
            this.readerDeque = readerDeque;
        }
    }

    static class SubscribeProfilerTask
    implements Runnable {
        private ReaderDeque<ProfilerServiceTypes.SubscribeProfilerEvtResponse> evtResponseReaderDeque;
        private HiProfilerEventService hiProfilerEventService;

        @Override
        public void run() {
            ProfilerServiceTypes.SubscribeProfilerEvtResponse response;
            while (this.evtResponseReaderDeque.hasNext() && (response = this.evtResponseReaderDeque.pop()) != null) {
                response.getPluginStateList().forEach(profilerPluginState -> this.hiProfilerEventService.pushEvent((CommonTypes.ProfilerPluginState)profilerPluginState));
            }
        }

        @Generated
        public SubscribeProfilerTask(ReaderDeque<ProfilerServiceTypes.SubscribeProfilerEvtResponse> evtResponseReaderDeque, HiProfilerEventService hiProfilerEventService) {
            this.evtResponseReaderDeque = evtResponseReaderDeque;
            this.hiProfilerEventService = hiProfilerEventService;
        }
    }
}

