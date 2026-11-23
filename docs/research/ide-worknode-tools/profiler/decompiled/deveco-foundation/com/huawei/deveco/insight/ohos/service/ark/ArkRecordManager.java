/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.panda.websocket.protocol.types.profiler.Profile
 *  com.intellij.openapi.application.ApplicationManager
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.ibatis.exceptions.PersistenceException
 */
package com.huawei.deveco.insight.ohos.service.ark;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.ability.arkcpu.parser.JSTraceParser;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.RawHeapSnapshot;
import com.huawei.deveco.insight.ohos.ability.deepcode.entity.LruCache;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.constant.ArkExecuteType;
import com.huawei.deveco.insight.ohos.manager.TimeManager;
import com.huawei.deveco.insight.ohos.model.bo.TraceFile;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkExecuteRequest;
import com.huawei.deveco.insight.ohos.service.ark.ArkCpuService;
import com.huawei.deveco.insight.ohos.service.ark.ArkMemoryService;
import com.huawei.deveco.insight.ohos.service.ark.ArkRecordService;
import com.huawei.deveco.insight.ohos.service.ark.RecordServiceBase;
import com.huawei.deveco.insight.ohos.service.file.JsTraceFileService;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.panda.websocket.protocol.types.profiler.Profile;
import com.intellij.openapi.application.ApplicationManager;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.Callable;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.apache.ibatis.exceptions.PersistenceException;

public class ArkRecordManager {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(ArkRecordManager.class);
    private static volatile ArkRecordManager arkRecordManager = null;
    private static final Object LOCK = new Object();
    private final Map<Integer, ArkRecordService> arkRecordServiceMap = new ConcurrentHashMap<Integer, ArkRecordService>();
    private final Map<String, ArkCpuService> arkCpuServiceMap = new ConcurrentHashMap<String, ArkCpuService>();
    private final LruCache<String, ArkMemoryService> arkMemoryServiceMap = new LruCache(4, 0.75f, true);
    private final Map<Integer, Set<Integer>> instanceMap = new ConcurrentHashMap<Integer, Set<Integer>>();
    private final Map<String, Set<Integer>> sessionInstanceMap = new ConcurrentHashMap<String, Set<Integer>>();
    private ArkExecuteType currentMode = ArkExecuteType.UNKNOWN;
    private String currentSession;

    private ArkRecordManager() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static ArkRecordManager getInstance() {
        if (arkRecordManager != null) return arkRecordManager;
        Class<ArkRecordManager> clazz = ArkRecordManager.class;
        synchronized (ArkRecordManager.class) {
            if (arkRecordManager != null) return arkRecordManager;
            arkRecordManager = new ArkRecordManager();
            // ** MonitorExit[var0] (shouldn't be in output)
            return arkRecordManager;
        }
    }

    public Optional<ArkRecordService> getArkRecordService(int instanceId) {
        if (!this.arkRecordServiceMap.containsKey(instanceId)) {
            LOGGER.warn("Failed to get ark record service. Instance is {}.", instanceId);
            return Optional.empty();
        }
        return Optional.of(this.arkRecordServiceMap.get(instanceId));
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void creatArkRecordService(int mainInstanceId, int subInstanceId) {
        Object object = LOCK;
        synchronized (object) {
            this.arkRecordServiceMap.computeIfAbsent(subInstanceId, k -> new ArkRecordService(mainInstanceId, subInstanceId));
            this.instanceMap.computeIfAbsent(mainInstanceId, k -> new HashSet()).add(subInstanceId);
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void creatArkRecordService(int mainInstanceId) {
        Object object = LOCK;
        synchronized (object) {
            this.arkRecordServiceMap.computeIfAbsent(mainInstanceId, k -> new ArkRecordService(mainInstanceId, mainInstanceId));
            this.instanceMap.computeIfAbsent(mainInstanceId, k -> new HashSet()).add(mainInstanceId);
        }
    }

    public void addArkInstance(String sessionId, Set<Integer> subInstanceSet) {
        this.sessionInstanceMap.computeIfAbsent(sessionId, k -> subInstanceSet);
    }

    public Optional<ArkCpuService> getArkCpuService(String sessionId) {
        if (!this.arkCpuServiceMap.containsKey(sessionId)) {
            LOGGER.warn("Failed to get ark cpu service. sessionId is {}.", sessionId);
            return Optional.empty();
        }
        return Optional.of(this.arkCpuServiceMap.get(sessionId));
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public ArkCpuService creatArkCpuService(String sessionId) {
        Object object = LOCK;
        synchronized (object) {
            if (!this.arkCpuServiceMap.containsKey(sessionId)) {
                LOGGER.info("creat ark cpu service. sessionId: {}", sessionId);
                this.arkCpuServiceMap.put(sessionId, new ArkCpuService());
            }
        }
        return this.arkCpuServiceMap.get(sessionId);
    }

    public ArkMemoryService getArkMemoryService(String sessionId) {
        if (!this.arkMemoryServiceMap.containsKey(sessionId)) {
            this.recoverArkMemoryService(sessionId);
        }
        return this.arkMemoryServiceMap.get(sessionId);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public ArkMemoryService creatArkMemoryService(String sessionId) {
        Object object = LOCK;
        synchronized (object) {
            if (!this.arkMemoryServiceMap.containsKey(sessionId)) {
                LOGGER.info("creat ark memory service. sessionId: {}", sessionId);
                this.arkMemoryServiceMap.put(sessionId, new ArkMemoryService());
            }
        }
        return this.arkMemoryServiceMap.get(sessionId);
    }

    public void initData(ArkExecuteType mode, String sessionId) {
        this.currentMode = mode;
        this.currentSession = sessionId;
    }

    public boolean startArkRecord(int mainInstanceId, int subInstanceId) {
        this.creatArkRecordService(mainInstanceId, subInstanceId);
        switch (this.currentMode) {
            case PROFILER: {
                return this.getArkRecordService(subInstanceId).map(arkRecordService -> arkRecordService.startArkCpuProfiler(false)).orElse(false);
            }
            case HEAP_PROFILER: {
                boolean isTrackAllocations = this.getArkRecordService(mainInstanceId).map(RecordServiceBase::isTrackAllocations).orElse(false);
                return this.getArkRecordService(subInstanceId).map(arkRecordService -> {
                    arkRecordService.startArkHeapUsageTimer();
                    return arkRecordService.startArkHeapTimeLine(isTrackAllocations);
                }).orElse(false);
            }
        }
        LOGGER.warn("Unmatched action in startArkRecord.");
        return true;
    }

    public boolean executeArkTask(ArkExecuteRequest request, ArkExecuteType action, JSONObject params) {
        if (!this.instanceMap.containsKey(request.getPid())) {
            return false;
        }
        if (action == ArkExecuteType.PROFILER_STOP || action == ArkExecuteType.HEAP_PROFILER_STOP) {
            this.sessionInstanceMap.put(request.getSessionId(), new HashSet(this.instanceMap.get(request.getPid())));
            this.currentMode = ArkExecuteType.UNKNOWN;
            OpenHarmonyDeviceManager.getInstance().getDeviceByKey(request.getDeviceKey()).ifPresent(iHarmonyDevice -> iHarmonyDevice.wakeUpProcess(request.getPid().intValue()));
        }
        ArrayList<Future<Boolean>> futureList = new ArrayList<Future<Boolean>>();
        this.instanceMap.get(request.getPid()).forEach(instanceId -> {
            Callable<Boolean> task = () -> {
                try {
                    Optional<ArkRecordService> serviceOpt = this.getArkRecordService((int)instanceId);
                    return serviceOpt.filter(arkRecordService -> this.executeTask((ArkRecordService)arkRecordService, request.getSessionId(), action, params)).isPresent();
                }
                catch (PersistenceException e) {
                    LOGGER.warn("Failed to execute ark task, cause PersistenceException occurred {}.", e.getMessage());
                    return false;
                }
                catch (ProfilerException e) {
                    LOGGER.warn("Failed to execute executeArkTask, ProfilerException occurred: ", e);
                    return false;
                }
            };
            if (ApplicationManager.getApplication() != null) {
                Future future = ApplicationManager.getApplication().executeOnPooledThread(task);
                futureList.add(future);
            }
        });
        boolean isSuccessFul = this.isResultValid(futureList);
        if (action == ArkExecuteType.PROFILER_STOP || action == ArkExecuteType.HEAP_PROFILER_STOP) {
            this.detachApp(request);
        }
        return isSuccessFul;
    }

    private void detachApp(ArkExecuteRequest request) {
        Optional<IHarmonyDevice> device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(request.getDeviceKey());
        if (device.isEmpty()) {
            LOGGER.warn("Failed to detach app, cause device is offline.");
            return;
        }
        device.get().detachProcess(request.getBundleName());
    }

    public List<Integer> queryInstanceMetadata(String sessionId, Integer pid) {
        ArrayList<Integer> tidList = new ArrayList<Integer>();
        tidList.add(pid);
        if (this.sessionInstanceMap.containsKey(sessionId)) {
            this.putInstanceTid(pid, tidList, this.sessionInstanceMap.get(sessionId));
        } else if (this.instanceMap.containsKey(pid)) {
            this.putInstanceTid(pid, tidList, this.instanceMap.get(pid));
        }
        return tidList;
    }

    private void putInstanceTid(Integer pid, List<Integer> tidList, Set<Integer> instanceList) {
        if (instanceList == null || instanceList.isEmpty()) {
            return;
        }
        ArrayList<Integer> list = new ArrayList<Integer>(instanceList);
        Collections.sort(list);
        for (Integer tid : list) {
            if (pid.equals(tid)) continue;
            tidList.add(tid);
        }
    }

    public void releaseAllMemoryResources() {
        this.arkRecordServiceMap.clear();
        this.instanceMap.clear();
        this.arkCpuServiceMap.clear();
        this.arkMemoryServiceMap.forEach((k, v) -> v.cleanTemporaryFiles());
        this.arkMemoryServiceMap.clear();
    }

    public void releaseArkCpuProfilerService(String sessionId) {
        LOGGER.info("release ark cpu service. sessionId: {}", sessionId);
        this.arkCpuServiceMap.remove(sessionId);
        this.sessionInstanceMap.remove(sessionId);
    }

    public void releaseArkMemoryService(String sessionId) {
        LOGGER.info("release ark memory service. sessionId: {}", sessionId);
        this.arkMemoryServiceMap.remove(sessionId);
        this.sessionInstanceMap.remove(sessionId);
    }

    private boolean executeTask(ArkRecordService service, String sessionId, ArkExecuteType action, JSONObject params) {
        switch (action) {
            case PROFILER_START: {
                return service.startArkCpuProfiler(params.getBoolean("isLaunchMode"));
            }
            case PROFILER_STOP: {
                return service.stopArkCpuProfiler();
            }
            case PROFILER_PARSE: {
                long timeOffset = TimeManager.getInstance().getDiffMonoTime(sessionId, params.getString("deviceKey"), TimeUnit.MICROSECONDS);
                Profile profile = service.getCpuProfile();
                if (profile == null) {
                    LOGGER.warn("Failed to receive cdp profile. Tid is {}.", service.getTid());
                    return !Objects.equals(params.getInteger("pid"), service.getTid());
                }
                ArkCpuService arkCpuService = this.creatArkCpuService(sessionId);
                return arkCpuService.processArkCpuProfile(sessionId, service.getTid(), profile, timeOffset);
            }
            case HEAP_PROFILER_START: {
                return service.startArkHeapTimeLine(ArkRecordManager.isTrackAllocations(params));
            }
            case HEAP_PROFILER_STOP: {
                return service.stopArkHeapTimeLine(this.currentSession, params.getLong("startRecordTime"));
            }
            case HEAP_PROFILER_PARSE: {
                Optional<RawHeapSnapshot> heapSnapshot = service.getRawHeapSnapshot();
                if (heapSnapshot.isPresent()) {
                    ArkMemoryService arkMemoryService = this.creatArkMemoryService(sessionId);
                    arkMemoryService.setStartRecordTimeMap(service.getTid(), service.getPluginStartTime());
                    heapSnapshot.get().setStartTime(arkMemoryService.getStartRecordTime(service.getTid()));
                    boolean res = arkMemoryService.parseArkHeapTimeline(sessionId, service.getTid(), heapSnapshot.get(), false);
                    service.cleanCache();
                    return res;
                }
                return false;
            }
            case HEAP_USAGE_START: {
                return service.startArkHeapUsageTimer();
            }
            case HEAP_USAGE_STOP: {
                return service.stopArkHeapUsageTimerAndSaveData(this.currentSession, params.getLong("startRecordTime"));
            }
        }
        LOGGER.warn("Unmatched action in executeTask.");
        return false;
    }

    private static boolean isTrackAllocations(JSONObject params) {
        boolean isTrackAllocations = false;
        if (params.containsKey("trackAllocations")) {
            isTrackAllocations = params.getBoolean("trackAllocations");
        }
        return isTrackAllocations;
    }

    private boolean isResultValid(List<Future<Boolean>> futureList) {
        return futureList.stream().allMatch(future -> {
            try {
                return (Boolean)future.get(60L, TimeUnit.SECONDS);
            }
            catch (InterruptedException | ExecutionException | TimeoutException e) {
                LOGGER.warn("Failed to validate result, exception is {}", e.getMessage());
                return false;
            }
        });
    }

    public void clearInstanceInfo(int pid) {
        this.instanceMap.remove(pid);
        this.arkRecordServiceMap.clear();
    }

    private boolean recoverArkMemoryService(String sessionId) {
        ArkMemoryService arkMemoryService = this.creatArkMemoryService(sessionId);
        List<TraceFile> traceFiles = JsTraceFileService.getInstance().getTraceFile(sessionId);
        if (CollectionUtils.isEmpty(traceFiles)) {
            return false;
        }
        for (TraceFile traceFile : traceFiles) {
            RawHeapSnapshot rawHeapSnapshot = arkMemoryService.handlerTraceFile(traceFile.getPath());
            int tid = JSTraceParser.getTidFromProfilePath(traceFile.getPath());
            arkMemoryService.setStartRecordTimeMap(tid, rawHeapSnapshot.getStartTime());
            arkMemoryService.parseArkHeapTimeline(sessionId, tid, rawHeapSnapshot, true);
        }
        return true;
    }

    @Generated
    public Map<Integer, ArkRecordService> getArkRecordServiceMap() {
        return this.arkRecordServiceMap;
    }

    @Generated
    public Map<String, ArkCpuService> getArkCpuServiceMap() {
        return this.arkCpuServiceMap;
    }

    @Generated
    public LruCache<String, ArkMemoryService> getArkMemoryServiceMap() {
        return this.arkMemoryServiceMap;
    }

    @Generated
    public Map<Integer, Set<Integer>> getInstanceMap() {
        return this.instanceMap;
    }

    @Generated
    public Map<String, Set<Integer>> getSessionInstanceMap() {
        return this.sessionInstanceMap;
    }

    @Generated
    public ArkExecuteType getCurrentMode() {
        return this.currentMode;
    }

    @Generated
    public String getCurrentSession() {
        return this.currentSession;
    }

    @Generated
    public void setCurrentMode(ArkExecuteType currentMode) {
        this.currentMode = currentMode;
    }

    @Generated
    public void setCurrentSession(String currentSession) {
        this.currentSession = currentSession;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ArkRecordManager)) {
            return false;
        }
        ArkRecordManager other = (ArkRecordManager)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Map<Integer, ArkRecordService> this$arkRecordServiceMap = this.getArkRecordServiceMap();
        Map<Integer, ArkRecordService> other$arkRecordServiceMap = other.getArkRecordServiceMap();
        if (this$arkRecordServiceMap == null ? other$arkRecordServiceMap != null : !((Object)this$arkRecordServiceMap).equals(other$arkRecordServiceMap)) {
            return false;
        }
        Map<String, ArkCpuService> this$arkCpuServiceMap = this.getArkCpuServiceMap();
        Map<String, ArkCpuService> other$arkCpuServiceMap = other.getArkCpuServiceMap();
        if (this$arkCpuServiceMap == null ? other$arkCpuServiceMap != null : !((Object)this$arkCpuServiceMap).equals(other$arkCpuServiceMap)) {
            return false;
        }
        LruCache<String, ArkMemoryService> this$arkMemoryServiceMap = this.getArkMemoryServiceMap();
        LruCache<String, ArkMemoryService> other$arkMemoryServiceMap = other.getArkMemoryServiceMap();
        if (this$arkMemoryServiceMap == null ? other$arkMemoryServiceMap != null : !((Object)this$arkMemoryServiceMap).equals(other$arkMemoryServiceMap)) {
            return false;
        }
        Map<Integer, Set<Integer>> this$instanceMap = this.getInstanceMap();
        Map<Integer, Set<Integer>> other$instanceMap = other.getInstanceMap();
        if (this$instanceMap == null ? other$instanceMap != null : !((Object)this$instanceMap).equals(other$instanceMap)) {
            return false;
        }
        Map<String, Set<Integer>> this$sessionInstanceMap = this.getSessionInstanceMap();
        Map<String, Set<Integer>> other$sessionInstanceMap = other.getSessionInstanceMap();
        if (this$sessionInstanceMap == null ? other$sessionInstanceMap != null : !((Object)this$sessionInstanceMap).equals(other$sessionInstanceMap)) {
            return false;
        }
        ArkExecuteType this$currentMode = this.getCurrentMode();
        ArkExecuteType other$currentMode = other.getCurrentMode();
        if (this$currentMode == null ? other$currentMode != null : !((Object)((Object)this$currentMode)).equals((Object)other$currentMode)) {
            return false;
        }
        String this$currentSession = this.getCurrentSession();
        String other$currentSession = other.getCurrentSession();
        return !(this$currentSession == null ? other$currentSession != null : !this$currentSession.equals(other$currentSession));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ArkRecordManager;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Map<Integer, ArkRecordService> $arkRecordServiceMap = this.getArkRecordServiceMap();
        result = result * 59 + ($arkRecordServiceMap == null ? 43 : ((Object)$arkRecordServiceMap).hashCode());
        Map<String, ArkCpuService> $arkCpuServiceMap = this.getArkCpuServiceMap();
        result = result * 59 + ($arkCpuServiceMap == null ? 43 : ((Object)$arkCpuServiceMap).hashCode());
        LruCache<String, ArkMemoryService> $arkMemoryServiceMap = this.getArkMemoryServiceMap();
        result = result * 59 + ($arkMemoryServiceMap == null ? 43 : ((Object)$arkMemoryServiceMap).hashCode());
        Map<Integer, Set<Integer>> $instanceMap = this.getInstanceMap();
        result = result * 59 + ($instanceMap == null ? 43 : ((Object)$instanceMap).hashCode());
        Map<String, Set<Integer>> $sessionInstanceMap = this.getSessionInstanceMap();
        result = result * 59 + ($sessionInstanceMap == null ? 43 : ((Object)$sessionInstanceMap).hashCode());
        ArkExecuteType $currentMode = this.getCurrentMode();
        result = result * 59 + ($currentMode == null ? 43 : ((Object)((Object)$currentMode)).hashCode());
        String $currentSession = this.getCurrentSession();
        result = result * 59 + ($currentSession == null ? 43 : $currentSession.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "ArkRecordManager(arkRecordServiceMap=" + String.valueOf(this.getArkRecordServiceMap()) + ", arkCpuServiceMap=" + String.valueOf(this.getArkCpuServiceMap()) + ", arkMemoryServiceMap=" + String.valueOf(this.getArkMemoryServiceMap()) + ", instanceMap=" + String.valueOf(this.getInstanceMap()) + ", sessionInstanceMap=" + String.valueOf(this.getSessionInstanceMap()) + ", currentMode=" + String.valueOf((Object)this.getCurrentMode()) + ", currentSession=" + this.getCurrentSession() + ")";
    }
}

