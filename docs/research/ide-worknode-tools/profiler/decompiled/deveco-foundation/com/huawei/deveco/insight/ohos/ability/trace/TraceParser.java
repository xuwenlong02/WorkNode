/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.google.common.io.LineProcessor
 *  com.huawei.deveco.sdkmanager.hos.idea.util.CollectionUtil
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.util.SystemInfo
 */
package com.huawei.deveco.insight.ohos.ability.trace;

import com.alibaba.fastjson2.JSONObject;
import com.google.common.io.LineProcessor;
import com.huawei.deveco.insight.ohos.ability.database.TraceDatabase;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.ability.trace.TraceLineProcessor;
import com.huawei.deveco.insight.ohos.cache.AnimationEventCache;
import com.huawei.deveco.insight.ohos.cache.CacheManager;
import com.huawei.deveco.insight.ohos.common.NotificationError;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.Response;
import com.huawei.deveco.insight.ohos.common.constant.CpuConstants;
import com.huawei.deveco.insight.ohos.common.enums.UnitKey;
import com.huawei.deveco.insight.ohos.dao.ThreadTraceDao;
import com.huawei.deveco.insight.ohos.dao.TimeSnapshotDao;
import com.huawei.deveco.insight.ohos.dao.TraceRangeDao;
import com.huawei.deveco.insight.ohos.manager.SessionTraceFileManager;
import com.huawei.deveco.insight.ohos.model.bo.TimeInfo;
import com.huawei.deveco.insight.ohos.model.bo.TraceFile;
import com.huawei.deveco.insight.ohos.model.dto.request.trace.TraceParserRequest;
import com.huawei.deveco.insight.ohos.model.po.ClockSnapshotStartTimePo;
import com.huawei.deveco.insight.ohos.model.po.ThreadTraceDetailPo;
import com.huawei.deveco.insight.ohos.model.po.TimeSnapshot;
import com.huawei.deveco.insight.ohos.model.po.TraceRange;
import com.huawei.deveco.insight.ohos.model.po.frame.GpuSlicePo;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;
import com.huawei.deveco.insight.ohos.utils.BalloonNotification;
import com.huawei.deveco.insight.ohos.utils.DocumentUtils;
import com.huawei.deveco.insight.ohos.utils.ExecutableUtils;
import com.huawei.deveco.insight.ohos.utils.JsonUtil;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.SystemUtil;
import com.huawei.deveco.insight.ohos.utils.ValidateUtil;
import com.huawei.deveco.insight.ohos.utils.trace.TraceUtils;
import com.huawei.deveco.sdkmanager.hos.idea.util.CollectionUtil;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.util.SystemInfo;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.stream.Collectors;

public class TraceParser {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(TraceParser.class);
    private static final int MAX_TRACE_FILE_LENGTH = 524288000;
    private static final Long DEFAULT_ZERO = 0L;
    private static volatile TraceParser traceParser = null;
    private final HashMap<String, TraceFile> traceFileMap = new HashMap();

    private TraceParser() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static TraceParser getInstance() {
        if (traceParser != null) return traceParser;
        Class<TraceParser> clazz = TraceParser.class;
        synchronized (TraceParser.class) {
            if (traceParser != null) return traceParser;
            traceParser = new TraceParser();
            // ** MonitorExit[var0] (shouldn't be in output)
            return traceParser;
        }
    }

    public Response<?> traceParserWithFile(JSONObject params) {
        TraceParserRequest request = JsonUtil.parseObject(params, TraceParserRequest.class);
        ValidateUtil.validate(request);
        if (this.traceParser(request, CpuConstants.SyncTimeType.FILE)) {
            return Response.success();
        }
        TraceUtils.trace("FAIL_REASON", new JSONObject().fluentPut("REASON", (Object)"Failed to parse trace file.").fluentPut("TEMPLATE", (Object)request.getSessionName()));
        return Response.failure(ProfilerError.FILE_PARSING_ERROR);
    }

    public boolean traceParserWithDb(TraceParserRequest request) {
        return this.traceParser(request, CpuConstants.SyncTimeType.DB);
    }

    private boolean traceParser(TraceParserRequest request, CpuConstants.SyncTimeType type) {
        String deviceKey = request.getDeviceKey();
        String sessionId = request.getSessionId();
        String filePath = request.getFilePath();
        Optional<String> pcTraceFilePath = Optional.of(filePath);
        if (!DocumentUtils.checkExist(pcTraceFilePath.get())) {
            LOGGER.info("Parse trace file, start receive file {} from device.", filePath);
            AssertUtil.notNull((Object)deviceKey, "traceParser, device key is null when fetch file from device");
            Optional<IHarmonyDevice> harmonyDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
            if (harmonyDevice.isEmpty()) {
                LOGGER.warn("traceParser, HarmonyDeviceManager connectDevice failed");
                return false;
            }
            pcTraceFilePath = this.getPcTraceFilePath(filePath, sessionId);
            if (pcTraceFilePath.isEmpty()) {
                LOGGER.warn("traceParser, getPcTraceFilePath failed");
                return false;
            }
            if (!harmonyDevice.get().receiveFile(filePath, pcTraceFilePath.get()).booleanValue()) {
                LOGGER.warn("traceParser, Failed to receive trace file from device");
                return false;
            }
            harmonyDevice.get().deleteFile(filePath);
            SessionTraceFileManager.saveSessionTraceFileList(sessionId, pcTraceFilePath.get());
        }
        try {
            if (!this.parseTraceFile(sessionId, pcTraceFilePath.get())) {
                LOGGER.warn("Failed to parse user trace file");
                return false;
            }
            this.parseGpuSliceData(sessionId);
            Long startRecordTime = request.getStartRecordTime();
            if (startRecordTime == null) {
                this.syncImportTraceTime(sessionId);
            } else {
                this.syncTraceTime(sessionId, pcTraceFilePath.get(), deviceKey, startRecordTime, type);
                CacheManager.getInstance(AnimationEventCache.class).getCache(sessionId).ifPresent(cache -> cache.dealAnimationAbsoluteTime(sessionId, startRecordTime, deviceKey));
            }
        }
        catch (IOException e) {
            LOGGER.warn("An error occurred while parsing user trace file, IOException occurred");
        }
        return true;
    }

    private void parseGpuSliceData(String sessionId) {
        List<ThreadTraceDetailPo> acquireFenceList = ThreadTraceDao.getInstance().queryByThreadAndTraceName(sessionId, "RSUniRenderThre", "H:Acquire Fence%");
        if (CollectionUtil.isEmpty(acquireFenceList)) {
            LOGGER.warn("No Acquire Fence obtained in the RSUniRenderThre thread.");
            return;
        }
        List<ThreadTraceDetailPo> rsVsyncList = ThreadTraceDao.getInstance().queryByThreadAndTraceName(sessionId, "render_service", "H:ReceiveVsync %dataCount:%");
        List<ThreadTraceDetailPo> renderFrameList = ThreadTraceDao.getInstance().queryByThreadAndTraceName(sessionId, "RSUniRenderThre", "H:RenderFrame%");
        List<ThreadTraceDetailPo> waitingForAcquireFenceList = ThreadTraceDao.getInstance().queryByThreadAndTraceName(sessionId, "Acquire%", "H:Waiting for Acquire Fence%");
        if (CollectionUtil.isEmpty(rsVsyncList) || CollectionUtil.isEmpty(renderFrameList) || CollectionUtil.isEmpty(waitingForAcquireFenceList)) {
            LOGGER.warn("No enough data to parse gpu slice.");
            return;
        }
        HashMap waitingForAcquireFenceTimeMap = new HashMap();
        waitingForAcquireFenceList.forEach(traceDetailPo -> {
            String name = traceDetailPo.getName();
            waitingForAcquireFenceTimeMap.put(name.substring(name.lastIndexOf(" ") + 1), traceDetailPo.getDuration());
        });
        List<GpuSlicePo> frameSliceList = ThreadTraceDao.getInstance().queryActualFrameSlice(sessionId);
        Map<Integer, Integer> callStackIdMappingFrameRow = frameSliceList.stream().collect(Collectors.toMap(GpuSlicePo::getCallStackId, GpuSlicePo::getFrameRow));
        ArrayList<GpuSlicePo> gpuSliceList = new ArrayList<GpuSlicePo>();
        int j = 0;
        int k = 0;
        block0: for (int i = 0; i < rsVsyncList.size(); ++i) {
            ThreadTraceDetailPo rsVsyncDetail = rsVsyncList.get(i);
            while (j < renderFrameList.size()) {
                ThreadTraceDetailPo renderFrameDetail = renderFrameList.get(j);
                if (renderFrameDetail.getStartTime() >= rsVsyncDetail.getStartTime()) {
                    if (renderFrameDetail.getStartTime() > rsVsyncDetail.getStartTime() + rsVsyncDetail.getDuration()) continue block0;
                    while (k < acquireFenceList.size()) {
                        ThreadTraceDetailPo acquireFenceDetail = acquireFenceList.get(k);
                        if (acquireFenceDetail.getStartTime() >= renderFrameDetail.getStartTime()) {
                            if (acquireFenceDetail.getStartTime() > renderFrameDetail.getStartTime() + renderFrameDetail.getDuration()) continue block0;
                            String fenceId = acquireFenceDetail.getName().substring(acquireFenceDetail.getName().lastIndexOf(" ") + 1);
                            Integer callStackId = rsVsyncDetail.getId();
                            if (!waitingForAcquireFenceTimeMap.containsKey(fenceId) || !callStackIdMappingFrameRow.containsKey(callStackId)) continue block0;
                            gpuSliceList.add(new GpuSlicePo(callStackId, callStackIdMappingFrameRow.get(callStackId), (Long)waitingForAcquireFenceTimeMap.get(fenceId)));
                            continue block0;
                        }
                        ++k;
                    }
                }
                ++j;
            }
        }
        if (!gpuSliceList.isEmpty()) {
            ThreadTraceDao.getInstance().insertGpuSlice(sessionId, gpuSliceList);
        }
    }

    private void syncImportTraceTime(String sessionId) {
        try {
            TraceRange traceRange = TraceRangeDao.getInstance().getTraceRange(sessionId);
            long traceOffset = 0L;
            long absoluteOffset = traceRange.getStartTs();
            TraceDatabase.getInstance().setSessionAbsoluteOffset(sessionId, absoluteOffset);
            TraceDatabase.getInstance().setSessionTimeOffset(sessionId, traceOffset);
        }
        catch (ProfilerException e) {
            LOGGER.warn("An error occurred while syncImportTraceTime, {}", e.getErrorMessage());
        }
    }

    private boolean parseTraceFile(String sessionId, String traceFilePath) throws IOException {
        LOGGER.info("Parse trace file, path: {}", DocumentUtils.getRelativePath(traceFilePath));
        if (!DocumentUtils.checkExist(traceFilePath)) {
            LOGGER.warn("Parse trace file failed, {} does not exist.", traceFilePath);
            return false;
        }
        if (!SystemInfo.isWindows && !SystemInfo.isMac) {
            LOGGER.warn("Parse trace file failed, system not supported");
            return false;
        }
        if (!ValidateUtil.validateCommand(traceFilePath)) {
            return false;
        }
        String traceStreamerPath = ExecutableUtils.getTraceStreamerPath();
        if (!DocumentUtils.checkExist(traceStreamerPath)) {
            LOGGER.warn("Parse trace file failed, trace Streamer does not exist.");
            return false;
        }
        String traceName = sessionId + "_trace";
        String traceLogPath = DocumentUtils.getLogFilePath(traceName + ".log");
        String traceDbPath = DocumentUtils.getDbFilePath(traceName + ".db");
        ArrayList<String> processArgs = new ArrayList<String>();
        processArgs.add(traceStreamerPath);
        processArgs.add("-l");
        processArgs.add("I");
        processArgs.add(traceFilePath);
        processArgs.add("-e");
        processArgs.add(traceDbPath);
        LOGGER.info("TraceStreamer parseTraceFile begin.");
        if (!SystemUtil.execCommand(processArgs, true, traceLogPath).booleanValue()) {
            LOGGER.warn("Parse trace file failed, exec command error, log is " + traceLogPath);
            return false;
        }
        LOGGER.info("TraceStreamer parseTraceFile end.");
        if (!DocumentUtils.checkExist(traceDbPath)) {
            LOGGER.warn("Parse trace file failed, not found db, log is " + traceLogPath);
            long fileLength = new File(traceFilePath).length();
            if (fileLength > 524288000L) {
                LOGGER.info("Parse trace file failed, file size is: {}", fileLength);
                BalloonNotification.show(NotificationError.TRACE_PARSE_FAILED_ERROR.getContent(), NotificationType.ERROR);
            }
            return false;
        }
        if (!TraceDatabase.getInstance().attachDatabase(sessionId, traceDbPath)) {
            LOGGER.warn("Parse trace file failed, connect db failed, traceDbPath is " + traceDbPath);
            return false;
        }
        this.traceFileMap.put(sessionId, new TraceFile(sessionId, traceFilePath, System.currentTimeMillis(), UnitKey.CPU_TRACE.getType()));
        LOGGER.info("Parse trace file success, path: {}", DocumentUtils.getRelativePath(traceLogPath));
        return true;
    }

    private Optional<String> getPcTraceFilePath(String deviceTraceFilePath, String sessionId) {
        if (deviceTraceFilePath.lastIndexOf("\\") != -1) {
            return Optional.of(deviceTraceFilePath);
        }
        int lastSepIdx = deviceTraceFilePath.lastIndexOf("/");
        if (lastSepIdx < 0 || lastSepIdx == deviceTraceFilePath.length() - 1) {
            LOGGER.warn("Parse trace file failed, wrong trace file path");
            return Optional.empty();
        }
        String traceName = deviceTraceFilePath.substring(lastSepIdx + 1);
        String traceFilePath = DocumentUtils.getTraceFilePath(traceName);
        this.traceFileMap.put(sessionId, new TraceFile(sessionId, traceFilePath, System.currentTimeMillis(), UnitKey.CPU_TRACE.getType()));
        return Optional.of(traceFilePath);
    }

    private boolean syncTraceTime(String sessionId, String traceFilePath, String deviceKey, Long startRecordTime, CpuConstants.SyncTimeType type) {
        switch (type) {
            case FILE: {
                return this.syncTraceTimeFromFile(sessionId, traceFilePath, deviceKey, startRecordTime);
            }
            case DB: {
                return this.syncTraceTimeFromDb(sessionId, deviceKey, startRecordTime);
            }
        }
        LOGGER.warn("Sync trace time failed, not match sync time type.");
        return false;
    }

    private boolean syncTraceTimeFromDb(String sessionId, String deviceKey, Long startRecordTime) {
        Long deviceOffset;
        ClockSnapshotStartTimePo startPo;
        try {
            startPo = TraceRangeDao.getInstance().getStartTsClockSnapshot(sessionId);
        }
        catch (ProfilerException e) {
            LOGGER.warn("Failed to getStartTsClockSnapshot from db");
            return false;
        }
        if (startPo == null) {
            LOGGER.warn("Select clock snapshot start time from db is empty");
            return false;
        }
        Optional<TimeInfo> timeInfoOpt = this.getTimeSnapshotFromDb(deviceKey, sessionId);
        if (timeInfoOpt.isEmpty()) {
            LOGGER.warn("Select time info from db is empty");
            TraceDatabase.getInstance().setSessionAbsoluteOffset(sessionId, startPo.getStartTs());
            return false;
        }
        if (timeInfoOpt.get().isTimestamps()) {
            deviceOffset = startPo.getStartTs() - timeInfoOpt.get().getParentTs();
        } else {
            Long realtimeTs = startPo.getRealtimeTs() - startPo.getClockTs() + startPo.getStartTs();
            deviceOffset = realtimeTs - timeInfoOpt.get().getRealTimeTs();
        }
        Long traceOffset = this.calcTraceOffset(startRecordTime, deviceOffset, timeInfoOpt.get().getPcTs());
        Long absoluteOffset = traceOffset + startPo.getStartTs();
        LOGGER.info("Sync trace time from db, sessionId = {}, traceOffset = {}, isTimestamps = {}, absoluteOffset = {}", sessionId, traceOffset, timeInfoOpt.get().isTimestamps(), absoluteOffset);
        TraceDatabase.getInstance().setSessionAbsoluteOffset(sessionId, absoluteOffset);
        return TraceDatabase.getInstance().setSessionTimeOffset(sessionId, traceOffset);
    }

    private boolean syncTraceTimeFromFile(String sessionId, String traceFilePath, String deviceKey, Long startRecordTime) {
        TraceRange traceRange;
        try {
            traceRange = TraceRangeDao.getInstance().getTraceRange(sessionId);
        }
        catch (ProfilerException e) {
            LOGGER.warn("Failed to getTraceRange from db");
            return false;
        }
        if (traceRange == null) {
            LOGGER.warn("Get trace range from db is empty");
            return false;
        }
        Optional<TimeInfo> timeInfoOpt = this.getTimeSnapshotFromDb(deviceKey, sessionId);
        if (timeInfoOpt.isEmpty()) {
            LOGGER.warn("Select time info from db is empty");
            TraceDatabase.getInstance().setSessionAbsoluteOffset(sessionId, traceRange.getStartTs());
            return false;
        }
        Long deviceOffset = timeInfoOpt.get().isTimestamps() ? Long.valueOf(traceRange.getStartTs() - timeInfoOpt.get().getParentTs()) : Long.valueOf(this.calcTraceFileRealtime(traceFilePath, traceRange.getStartTs()) - timeInfoOpt.get().getRealTimeTs());
        Long traceOffset = this.calcTraceOffset(startRecordTime, deviceOffset, timeInfoOpt.get().getPcTs());
        Long absoluteOffset = traceOffset + traceRange.getStartTs();
        LOGGER.info("Sync trace time from file, sessionId = {}, traceOffset = {}, isTimestamps = {}, absoluteOffset = {}", sessionId, traceOffset, timeInfoOpt.get().isTimestamps(), absoluteOffset);
        TraceDatabase.getInstance().setSessionAbsoluteOffset(sessionId, absoluteOffset);
        return TraceDatabase.getInstance().setSessionTimeOffset(sessionId, traceOffset);
    }

    private Optional<TimeInfo> getTimeSnapshotFromDb(String deviceKey, String sessionId) {
        TimeSnapshot timeSnapshot;
        boolean isTimestamps = true;
        try {
            timeSnapshot = TimeSnapshotDao.getInstance().selectTimeSnapshotByDeviceKey(sessionId, deviceKey);
            if (DEFAULT_ZERO.equals(timeSnapshot.getRealTimeAlarm())) {
                isTimestamps = false;
            }
        }
        catch (ProfilerException e) {
            LOGGER.warn("Failed to selectTimeSnapshotByDeviceKey, ProfilerException occurred: {}", e.getErrorMessage());
            return Optional.empty();
        }
        TimeInfo timeInfo = new TimeInfo(timeSnapshot.getDeviceKey(), timeSnapshot.getRealTime(), timeSnapshot.getBootTime(), timeSnapshot.getPcTime(), timeSnapshot.getCategory(), isTimestamps);
        return Optional.of(timeInfo);
    }

    private Long calcTraceOffset(Long startRecordTime, Long deviceOffset, Long pcTs) {
        Long nsStartRecordTime = startRecordTime * 1000000L;
        Long pcOffset = nsStartRecordTime - pcTs;
        LOGGER.info("Calc trace offset, startRecordTime = {}, pcOffset = {}, deviceOffset = {}", nsStartRecordTime, pcOffset, deviceOffset);
        return pcOffset - deviceOffset;
    }

    private long calcTraceFileRealtime(String traceFilePath, Long startTs) {
        if (!DocumentUtils.checkExist(traceFilePath)) {
            LOGGER.warn("Sync trace time failed, {} does not exist.", traceFilePath);
            return 0L;
        }
        TraceLineProcessor traceLineProcessor = new TraceLineProcessor();
        List<Long> result = this.parseTraceLine(traceFilePath, traceLineProcessor);
        if (result == null || result.size() < 2) {
            LOGGER.warn("Parse trace line failed");
            return 0L;
        }
        return result.get(1) - result.get(0) + startTs;
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private List<Long> parseTraceLine(String filePath, LineProcessor<List<Long>> lineProcessor) {
        File file = new File(filePath);
        try (FileInputStream fis = new FileInputStream(file);
             BufferedReader br = new BufferedReader(new InputStreamReader((InputStream)fis, StandardCharsets.UTF_8));){
            String line = "";
            do {
                if ((line = br.readLine()) == null) return new ArrayList<Long>();
            } while (!lineProcessor.processLine(line));
            List list = (List)lineProcessor.getResult();
            return list;
        }
        catch (FileNotFoundException exception) {
            LOGGER.warn("Failed to parse trace line, file not found exception.");
            return new ArrayList<Long>();
        }
        catch (IOException exception) {
            LOGGER.warn("Failed to parse trace line, io exception");
        }
        return new ArrayList<Long>();
    }

    public HashMap<String, TraceFile> getTraceFileMap() {
        return this.traceFileMap;
    }
}

