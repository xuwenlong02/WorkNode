/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.ace.debug.connectserver.PandaDapServerManager
 *  com.huawei.deveco.panda.PandaDAPServer
 *  com.huawei.deveco.panda.message.DevToolsServiceWrapper
 *  com.huawei.deveco.panda.websocket.protocol.types.profiler.Profile
 *  com.huawei.deveco.panda.websocket.protocol.types.runtime.HeapUsage
 *  com.huawei.deveco.panda.websocket.services.PandaDevToolsService
 *  com.huawei.deveco.panda.websocket.services.exceptions.PandaDevToolsInvocationException
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.project.Project
 */
package com.huawei.deveco.insight.ohos.service.ark;

import com.huawei.deveco.ace.debug.connectserver.PandaDapServerManager;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.HeapUsages;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.RawHeapSnapshot;
import com.huawei.deveco.insight.ohos.ability.arkmemory.parser.HeapSnapshotParser;
import com.huawei.deveco.insight.ohos.ability.connect.devtools.DevToolsServiceWrapperManager;
import com.huawei.deveco.insight.ohos.ability.schedule.ScheduledTaskManager;
import com.huawei.deveco.insight.ohos.common.NotificationError;
import com.huawei.deveco.insight.ohos.common.ProjectContext;
import com.huawei.deveco.insight.ohos.common.enums.ArkCpuSamplingInterval;
import com.huawei.deveco.insight.ohos.dao.ArkVmProfilerDao;
import com.huawei.deveco.insight.ohos.model.dto.request.common.CommonExecuteRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.common.CommonQueryRequest;
import com.huawei.deveco.insight.ohos.service.ark.ArkMemoryService;
import com.huawei.deveco.insight.ohos.service.ark.ArkRecordManager;
import com.huawei.deveco.insight.ohos.service.ark.RecordServiceBase;
import com.huawei.deveco.insight.ohos.service.config.CustomConfigService;
import com.huawei.deveco.insight.ohos.utils.BalloonNotification;
import com.huawei.deveco.insight.ohos.utils.ConfigBundle;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.panda.PandaDAPServer;
import com.huawei.deveco.panda.message.DevToolsServiceWrapper;
import com.huawei.deveco.panda.websocket.protocol.types.profiler.Profile;
import com.huawei.deveco.panda.websocket.protocol.types.runtime.HeapUsage;
import com.huawei.deveco.panda.websocket.services.PandaDevToolsService;
import com.huawei.deveco.panda.websocket.services.exceptions.PandaDevToolsInvocationException;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.project.Project;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.locks.ReadWriteLock;
import java.util.concurrent.locks.ReentrantReadWriteLock;
import java.util.stream.Collectors;

public class ArkRecordService
extends RecordServiceBase {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(ArkRecordService.class);
    private static final ReadWriteLock JS_HEAP_USAGE_LOCK = new ReentrantReadWriteLock();
    private static final ReadWriteLock JS_HEAP_STATS_LOCK = new ReentrantReadWriteLock();
    private Profile profile = null;
    private volatile boolean isMemoryRunning = false;
    private final ScheduledTaskManager scheduledTaskManager = ScheduledTaskManager.getInstance();

    public ArkRecordService(int pid, int tid) {
        super(pid, tid);
    }

    public boolean startArkCpuProfiler(boolean isLaunchMode) {
        if (isLaunchMode && this.pid == this.currentTid) {
            LOGGER.info("LaunchMode, cpuProfiler is started by ark. Tid is {}.", this.currentTid);
            return true;
        }
        Optional<PandaDevToolsService> service = this.getDevToolsService();
        if (service.isEmpty() || service.get().isSessionClosed()) {
            LOGGER.warn("Failed to start ark cpu profiler, cause the connection doesn't exist. Tid is {}.", this.currentTid);
            return false;
        }
        try {
            LOGGER.info("Start ark cpu profiler. Tid is {}.", this.currentTid);
            service.get().getProfiler().stop();
            service.get().getRuntime().enable();
            service.get().getProfiler().setSamplingInterval(Integer.valueOf(this.getSamplingInterval()));
            service.get().getProfiler().start();
            service.get().getDebugger().disable();
            service.get().getDebugger().onPaused(paused -> ((PandaDevToolsService)service.get()).getDebugger().resume());
            LOGGER.info("Start ark cpu profiler done. Tid is {}.", this.currentTid);
        }
        catch (PandaDevToolsInvocationException e) {
            LOGGER.warn("Failed to start ark cpu profiler, cause: {}. Tid is {}.", e.getMessage(), this.currentTid);
            return false;
        }
        return true;
    }

    public boolean stopArkCpuProfiler() {
        Optional<PandaDevToolsService> service = this.getDevToolsService();
        if (service.isPresent() && !service.get().isSessionClosed()) {
            try {
                LOGGER.info("Stop ark cpu profiler. Tid is {}.", this.currentTid);
                CompletableFuture<Profile> profileFuture = CompletableFuture.supplyAsync(() -> ((PandaDevToolsService)service.get()).getProfiler().stop());
                this.profile = profileFuture.get(60L, TimeUnit.SECONDS);
                LOGGER.info("Receive cdp profile. Tid is {}.", this.currentTid);
                return true;
            }
            catch (PandaDevToolsInvocationException | InterruptedException | ExecutionException | TimeoutException e) {
                LOGGER.warn("Failed to stop ark cpu profiler, cause: {}. Tid is {}.", e.getMessage(), this.currentTid);
                return false;
            }
        }
        LOGGER.info("Failed to stop ark cpu profiler, cause connect error. Tid is {}.", this.currentTid);
        return true;
    }

    private CompletableFuture<RawHeapSnapshot> startTakeHeapSnapshot(boolean isFilterNumber, Integer needNodeIdMap) {
        if (this.context != null) {
            this.context = null;
            LOGGER.warn("The method 'takeHeapSnapshot' is running");
        }
        this.enableEventHeapProfiler();
        this.handleRawHeapSnapshot();
        this.getDevToolsService().ifPresent(service -> service.getHeapProfiler().takeHeapSnapshot(Boolean.valueOf(isFilterNumber), needNodeIdMap));
        return this.future;
    }

    public boolean startArkHeapTimeLine(boolean isTrackAllocations) {
        Optional<PandaDevToolsService> devToolsService;
        this.isTrackAllocations = isTrackAllocations;
        this.pluginStartTime = 0L;
        if (this.isMemoryProfiling()) {
            LOGGER.warn("The ark heap profiler is running. Tid is {}.", this.currentTid);
        }
        this.isMemoryRunning = true;
        if (this.context != null) {
            this.context = null;
            LOGGER.warn("The method 'takeHeapSnapshot' is running.");
        }
        if ((devToolsService = this.getDevToolsService()).isEmpty() || devToolsService.get().isSessionClosed()) {
            LOGGER.warn("Failed to start ark heapTimeline, cause the connection doesn't exist. Tid is {}.", this.currentTid);
            return false;
        }
        try {
            devToolsService.get().getRuntime().enable();
            this.enableEventHeapProfiler();
            this.enableEventHeapStatsUpdate();
            this.handleRawHeapSnapshot();
            devToolsService.get().getHeapProfiler().startTrackingHeapObjects(Boolean.valueOf(isTrackAllocations));
            devToolsService.get().getDebugger().disable();
            return true;
        }
        catch (PandaDevToolsInvocationException e) {
            this.isMemoryRunning = false;
            LOGGER.warn("Failed to start ark heap timeline, cause: {}. Tid is {}.", e.getMessage(), this.currentTid);
            return false;
        }
    }

    @Override
    protected RecordServiceBase.CustomThread createHandleSnapshotThread() {
        return new RecordServiceBase.CustomThread("handleRawHeapSnapshot", () -> {
            try {
                RawHeapSnapshot rawHeapSnapshot = new HeapSnapshotParser().parseJson(this.context);
                this.future.complete(rawHeapSnapshot);
            }
            catch (IllegalStateException e) {
                this.future.completeExceptionally(e);
            }
            finally {
                this.context = null;
            }
        });
    }

    public boolean stopArkHeapTimeLine(String sessionId, long startRecordTime) {
        if (this.isMemoryProfiling()) {
            this.isMemoryRunning = false;
            this.handleAllHeapStats(sessionId, startRecordTime);
            Optional<PandaDevToolsService> service = this.getDevToolsService();
            if (service.isEmpty() || service.get().isSessionClosed()) {
                LOGGER.warn("Failed to stop ark heapTimeline, cause the connection doesn't exist. Tid is {}.", this.currentTid);
                return true;
            }
            try {
                service.get().getHeapProfiler().stopTrackingHeapObjects();
                this.future.get(60L, TimeUnit.SECONDS);
                return true;
            }
            catch (PandaDevToolsInvocationException | InterruptedException | ExecutionException | TimeoutException e) {
                LOGGER.warn("Failed to stop ark heapTimeLine, cause: {}. Tid is {}.", e.getMessage(), this.currentTid);
                return false;
            }
        }
        LOGGER.warn("The ark memory profiler is not enabled.");
        return false;
    }

    public void cleanCache() {
        this.context = null;
        this.future = null;
        this.profile = null;
    }

    private boolean isMemoryProfiling() {
        return this.isMemoryRunning;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public List<HeapUsages> queryArkHeapUsages(CommonQueryRequest request) {
        if (!this.isInsertHeapUsage && !this.heapUsagesList.isEmpty()) {
            List<HeapUsages> usagesList;
            long startRecordTime = request.getStartRecordTime();
            long startTime = TimeUnit.NANOSECONDS.toMillis(request.getStartTime()) + startRecordTime;
            long endTime = TimeUnit.NANOSECONDS.toMillis(request.getEndTime()) + startRecordTime;
            JS_HEAP_USAGE_LOCK.writeLock().lock();
            try {
                usagesList = this.heapUsagesList.stream().filter(object -> object.getTimestamp() >= startTime && object.getTimestamp() <= endTime).map(item -> new HeapUsages(item.getUsedSize(), item.getTotalSize(), TimeUnit.MILLISECONDS.toNanos(item.getTimestamp() - startRecordTime))).collect(Collectors.toList());
            }
            finally {
                JS_HEAP_USAGE_LOCK.writeLock().unlock();
            }
            return usagesList;
        }
        return ArkVmProfilerDao.getInstance().selectArkHeapUsages(request.getSessionId(), request.getTid(), request.getStartTime(), request.getEndTime());
    }

    public synchronized boolean startArkHeapUsageTimer() {
        this.stopArkHeapUsageTimer();
        LOGGER.info("Start ark heapUsage timer, tid is {}.", this.currentTid);
        this.isInsertHeapUsage = false;
        Optional<Runnable> task = this.createHeapUsageRunnable();
        if (task.isEmpty()) {
            LOGGER.warn("Failed to start ark heap usage timer, cause the connection doesn't exist. Tid is {}.", this.currentTid);
            return false;
        }
        String taskKey = String.format(Locale.ENGLISH, "%s_%d", "ark.heap.usage", this.currentTid);
        this.scheduledTaskManager.addTask(taskKey, task.get());
        this.scheduledTaskManager.scheduleTaskAtFixedRate(taskKey, 100L, TimeUnit.MILLISECONDS);
        return true;
    }

    private Optional<Runnable> createHeapUsageRunnable() {
        if (this.getDevToolsService().isEmpty()) {
            LOGGER.warn("Failed to start heap usage timer, cause the connection doesn't exist. Tid is {}.", this.currentTid);
            return Optional.empty();
        }
        Runnable runnable = () -> {
            try {
                CompletableFuture<HeapUsage> heapUsageCompletableFuture = CompletableFuture.supplyAsync(() -> this.getDevToolsService().get().getRuntime().getHeapUsage());
                HeapUsage usage = heapUsageCompletableFuture.get(100L, TimeUnit.MILLISECONDS);
                if (usage == null) {
                    this.addPreUsage();
                } else {
                    HeapUsages usages = new HeapUsages();
                    usages.setTotalSize(usage.getTotalSize());
                    usages.setUsedSize(usage.getUsedSize());
                    usages.setTimestamp(System.currentTimeMillis());
                    this.addHeapUsage(usages);
                }
            }
            catch (InterruptedException | ExecutionException | TimeoutException ex) {
                this.addPreUsage();
            }
        };
        return Optional.of(runnable);
    }

    private void addPreUsage() {
        if (!this.heapUsagesList.isEmpty()) {
            HeapUsages preUsages = (HeapUsages)this.heapUsagesList.get(this.heapUsagesList.size() - 1);
            HeapUsages usages = new HeapUsages(preUsages.getUsedSize(), preUsages.getTotalSize(), System.currentTimeMillis());
            this.addHeapUsage(usages);
        } else {
            HeapUsages usages = new HeapUsages(0.0, 0.0, System.currentTimeMillis());
            this.addHeapUsage(usages);
        }
    }

    private void addHeapUsage(HeapUsages usages) {
        this.getHeapUsageLock().writeLock().lock();
        try {
            this.heapUsagesList.add(usages);
        }
        finally {
            this.getHeapUsageLock().writeLock().unlock();
        }
    }

    public boolean stopArkHeapUsageTimerAndSaveData(String sessionId, long startRecordTime) {
        this.stopArkHeapUsageTimer();
        return this.handleAllHeapUsage(sessionId, startRecordTime);
    }

    public synchronized void stopArkHeapUsageTimer() {
        LOGGER.info("Stop ark heapUsage timer, tid is {}.", this.currentTid);
        String taskKey = String.format(Locale.ENGLISH, "%s_%d", "ark.heap.usage", this.currentTid);
        if (this.scheduledTaskManager.checkExecutorService(taskKey).isPresent()) {
            this.scheduledTaskManager.shutdownNow(taskKey);
            this.scheduledTaskManager.removeTask(taskKey);
        }
    }

    public Optional<PandaDevToolsService> getDebugService() {
        DevToolsServiceWrapper devToolsServiceWrapper;
        PandaDAPServer server;
        if (ProjectContext.getProject() == null) {
            return Optional.empty();
        }
        PandaDAPServer pandaDAPServer = server = this.pid != this.currentTid ? PandaDapServerManager.getDapServer((Project)ProjectContext.getProject(), (String)String.valueOf(this.currentTid)) : PandaDapServerManager.getDapServer((Project)ProjectContext.getProject(), (String)"");
        if (server != null && (devToolsServiceWrapper = server.getServiceWrapper()) != null) {
            PandaDevToolsService service = devToolsServiceWrapper.getService();
            return Optional.of(service);
        }
        return Optional.empty();
    }

    @Override
    public Optional<PandaDevToolsService> getDevToolsService() {
        Optional<PandaDevToolsService> service = this.getDebugService();
        if (service.isPresent()) {
            return service;
        }
        Optional<com.huawei.deveco.insight.ohos.ability.connect.devtools.DevToolsServiceWrapper> devToolsServiceWrapper = DevToolsServiceWrapperManager.getInstance().getDevToolsServiceWrapper(this.currentTid);
        return devToolsServiceWrapper.map(com.huawei.deveco.insight.ohos.ability.connect.devtools.DevToolsServiceWrapper::getService);
    }

    public synchronized boolean takeHeapSnapshot(CommonExecuteRequest request) {
        try {
            if (this.getDevToolsService().isEmpty()) {
                LOGGER.warn("Failed to task heapSnapshot, cause ark connection doesn't exist. Tid is {}.", this.currentTid);
                return false;
            }
            long startTime = System.currentTimeMillis();
            CompletableFuture<RawHeapSnapshot> completableFuture = this.startTakeHeapSnapshot(request.getIsFilterNumber(), request.getNeedNodeIdMap());
            RawHeapSnapshot rawHeapSnapshot = completableFuture.get(15L, TimeUnit.SECONDS);
            rawHeapSnapshot.setStartTime(startTime);
            ArkMemoryService arkMemoryService = ArkRecordManager.getInstance().creatArkMemoryService(request.getSessionId());
            arkMemoryService.parseArkHeapSnapshot(request.getSessionId(), request.getPid(), rawHeapSnapshot, request.getIsFilterNumber());
            return true;
        }
        catch (TimeoutException e) {
            LOGGER.warn("Failed to take heapSnapshot, cause: {}. Tid is {}.", e.getMessage(), this.currentTid);
            BalloonNotification.show(ConfigBundle.getInstance().getBundleMessage("ark.snapshot.timeout"), NotificationType.WARNING);
            return false;
        }
        catch (PandaDevToolsInvocationException | InterruptedException | ExecutionException e) {
            LOGGER.warn("Failed to take heapSnapshot, cause: {}. Tid is {}.", e.getMessage(), this.currentTid);
            return false;
        }
        catch (OutOfMemoryError e) {
            LOGGER.warn("Failed to take heapSnapshot, cause: {}. Tid is {}.", e.getMessage(), this.currentTid);
            BalloonNotification.show("Low Memory", NotificationError.SNAPSHOT_OUT_OF_MEMORY_ERROR.getContent(), NotificationType.ERROR);
            return false;
        }
    }

    public Profile getCpuProfile() {
        return this.profile;
    }

    @Override
    protected ReadWriteLock getHeapUsageLock() {
        return JS_HEAP_USAGE_LOCK;
    }

    @Override
    protected ReadWriteLock getHeapStatsLock() {
        return JS_HEAP_STATS_LOCK;
    }

    public boolean enableSerializationTimeoutCheck(int threshold) {
        Optional<PandaDevToolsService> devToolsService = this.getDevToolsService();
        if (devToolsService.isEmpty() || devToolsService.get().isSessionClosed()) {
            LOGGER.warn("Failed to enable serialization timeout check, cause the ark connection doesn't exist.");
            return false;
        }
        try {
            devToolsService.get().getProfiler().enableSerializationTimeoutCheck(Integer.valueOf(threshold));
            return true;
        }
        catch (PandaDevToolsInvocationException e) {
            LOGGER.warn("Failed to enable serialization timeout check, cause: {}.", e.getMessage());
            return false;
        }
    }

    public boolean disableSerializationTimeoutCheck() {
        Optional<PandaDevToolsService> devToolsService = this.getDevToolsService();
        if (devToolsService.isEmpty() || devToolsService.get().isSessionClosed()) {
            LOGGER.warn("Failed to disable serialization timeout check, cause the ark connection doesn't exist.");
            return true;
        }
        try {
            devToolsService.get().getProfiler().disableSerializationTimeoutCheck();
            return true;
        }
        catch (PandaDevToolsInvocationException e) {
            LOGGER.warn("Failed to disable serialization timeout check, cause: {}.", e.getMessage());
            return false;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private boolean handleAllHeapUsage(String sessionId, long startRecordTime) {
        JS_HEAP_USAGE_LOCK.writeLock().lock();
        try {
            this.heapUsagesList.forEach(heapUsages -> {
                if (heapUsages.getTimestamp() >= startRecordTime && heapUsages.getTimestamp() <= System.currentTimeMillis()) {
                    heapUsages.setTimestamp(TimeUnit.MILLISECONDS.toNanos(heapUsages.getTimestamp() - startRecordTime));
                }
            });
        }
        finally {
            JS_HEAP_USAGE_LOCK.writeLock().unlock();
        }
        if (!this.insertHeapUsages(sessionId)) {
            LOGGER.warn("Failed to insert ark heapUsages to database. Tid is {}.", this.currentTid);
            return false;
        }
        this.isInsertHeapUsage = true;
        this.heapUsagesList.clear();
        return true;
    }

    private int getSamplingInterval() {
        int arkCpuFrequency = CustomConfigService.getInstance().getArkCpuFrequency();
        if (arkCpuFrequency != 0) {
            return arkCpuFrequency;
        }
        return ArkCpuSamplingInterval.DEFAULT.getValue();
    }

    @Override
    protected boolean insertHeapStats(String sessionId) {
        return ArkVmProfilerDao.getInstance().insertArkHeapStats(sessionId, this.pid, this.heapStatsMap, JS_HEAP_STATS_LOCK);
    }

    @Override
    protected boolean insertHeapUsages(String sessionId) {
        return ArkVmProfilerDao.getInstance().insertArkHeapUsages(sessionId, this.pid, this.heapUsagesList, JS_HEAP_USAGE_LOCK);
    }
}

