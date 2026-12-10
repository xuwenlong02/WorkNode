/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.ability.arkcpu.parser.JSTraceParser
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.entity.ArkUIComponentSnapshot
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.entity.ArkUIComponentSnapshotDetail
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.entity.RawHeapSnapshot
 *  com.huawei.deveco.insight.ohos.ability.database.manager.DatabaseManager
 *  com.huawei.deveco.insight.ohos.common.enums.DatabaseType
 *  com.huawei.deveco.insight.ohos.common.enums.UnitKey
 *  com.huawei.deveco.insight.ohos.dao.ArkVmProfilerDao
 *  com.huawei.deveco.insight.ohos.manager.TimeManager
 *  com.huawei.deveco.insight.ohos.model.dto.DataStructure
 *  com.huawei.deveco.insight.ohos.model.dto.DataStructure$ArkUISnapshotFileData
 *  com.huawei.deveco.insight.ohos.model.dto.request.ImportDataDto
 *  com.huawei.deveco.insight.ohos.model.dto.response.ImportFileInfo
 *  com.huawei.deveco.insight.ohos.service.ark.ArkCpuService
 *  com.huawei.deveco.insight.ohos.service.ark.ArkMemoryService
 *  com.huawei.deveco.insight.ohos.service.ark.ArkRecordManager
 *  com.huawei.deveco.insight.ohos.service.ark.ArkUiStateVariableService
 *  com.huawei.deveco.insight.ohos.service.arkui.ArkUISnapshotService
 *  com.huawei.deveco.insight.ohos.service.file.JsTraceFileService
 *  com.huawei.deveco.insight.ohos.utils.DocumentUtils
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  com.huawei.deveco.sdkmanager.hos.idea.util.CollectionUtil
 *  org.apache.commons.io.FileUtils
 */
package com.huawei.deveco.insight.ohos.service.file;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.ability.arkcpu.parser.JSTraceParser;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.ArkUIComponentSnapshot;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.ArkUIComponentSnapshotDetail;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.RawHeapSnapshot;
import com.huawei.deveco.insight.ohos.ability.database.manager.DatabaseManager;
import com.huawei.deveco.insight.ohos.common.enums.DatabaseType;
import com.huawei.deveco.insight.ohos.common.enums.UnitKey;
import com.huawei.deveco.insight.ohos.dao.ArkVmProfilerDao;
import com.huawei.deveco.insight.ohos.manager.TimeManager;
import com.huawei.deveco.insight.ohos.model.dto.DataStructure;
import com.huawei.deveco.insight.ohos.model.dto.request.ImportDataDto;
import com.huawei.deveco.insight.ohos.model.dto.response.ImportFileInfo;
import com.huawei.deveco.insight.ohos.service.ark.ArkCpuService;
import com.huawei.deveco.insight.ohos.service.ark.ArkMemoryService;
import com.huawei.deveco.insight.ohos.service.ark.ArkRecordManager;
import com.huawei.deveco.insight.ohos.service.ark.ArkUiStateVariableService;
import com.huawei.deveco.insight.ohos.service.arkui.ArkUISnapshotService;
import com.huawei.deveco.insight.ohos.service.cpu.CpuQueryService;
import com.huawei.deveco.insight.ohos.service.file.JsTraceFileService;
import com.huawei.deveco.insight.ohos.service.grpc.MemoryPluginService;
import com.huawei.deveco.insight.ohos.service.grpc.nativehook.NativeHookPluginService;
import com.huawei.deveco.insight.ohos.utils.CangjieExtManager;
import com.huawei.deveco.insight.ohos.utils.DocumentUtils;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.sdkmanager.hos.idea.util.CollectionUtil;
import java.io.File;
import java.io.IOException;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Collection;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.BiFunction;
import org.apache.commons.io.FileUtils;

public class ImportService {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(ImportService.class);
    private static final String CJ_HEAP_TIME_LINE = ".cjheaptimeline";
    private static final String HEAP_TIME_LINE = ".heaptimeline";
    private static volatile ImportService importService = null;
    private final Map<UnitKey, BiFunction<ImportDataDto, UnitKey, Boolean>> importFuncMap = new LinkedHashMap<UnitKey, BiFunction<ImportDataDto, UnitKey, Boolean>>(){
        {
            this.put(UnitKey.TIME_INFO, ImportService.this::importTimeInfo);
            this.put(UnitKey.CPU_PROFILE, ImportService.this::importCpuProfile);
            this.put(UnitKey.HEAP_STATS, ImportService.this::importHeapStats);
            this.put(UnitKey.HEAP_TIMELINE, ImportService.this::importHeapTimeLine);
            this.put(UnitKey.HEAP_USAGE, ImportService.this::importHeapUsage);
            this.put(UnitKey.HEAP_SNAPSHOT, ImportService.this::importHeapSnapshot);
            this.put(UnitKey.USER_TRACE, ImportService.this::importFile);
            this.put(UnitKey.CPU_TRACE, ImportService.this::importFile);
            this.put(UnitKey.FRAME, ImportService.this::importFile);
            this.put(UnitKey.HIPERF_THREADS, ImportService.this::importFile);
            this.put(UnitKey.PERF_DATA, ImportService.this::importFile);
            this.put(UnitKey.ABILITY_DATA, ImportService.this::importFile);
            this.put(UnitKey.NATIVE_HOOK, ImportService.this::importNativeHook);
            this.put(UnitKey.ENERGY, ImportService.this::importEnergy);
            this.put(UnitKey.ANIMATION, ImportService.this::importFile);
            this.put(UnitKey.CPU, ImportService.this::importCpu);
            this.put(UnitKey.MEMORY, ImportService.this::importMemory);
            this.put(UnitKey.FPS, ImportService.this::importFps);
            this.put(UnitKey.GPU, ImportService.this::importGpu);
            this.put(UnitKey.ARKUI_STATE_VARIABLE, ImportService.this::importArkUIState);
            this.put(UnitKey.NETWORK_PROFILER, ImportService.this::importNetwork);
            this.put(UnitKey.ETS_REDUNDANT_DATA, ImportService.this::importFile);
            this.put(UnitKey.GPU_COUNTERS, ImportService.this::importFile);
            this.put(UnitKey.OFFLINE_SYMBOLS, ImportService.this::importFile);
            this.put(UnitKey.RS_NODE, ImportService.this::importFile);
            this.put(UnitKey.CJ_HEAP_SNAPSHOT, ImportService.this::importCjHeapSnapshot);
            this.put(UnitKey.CJ_HEAP_TIMELINE, ImportService.this::importCjHeapTimeLine);
            this.put(UnitKey.ARKUI_SNAPSHOT, ImportService.this::importArkUISnapshot);
        }
    };

    private ImportService() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static ImportService getInstance() {
        if (importService != null) return importService;
        Class<ImportService> clazz = ImportService.class;
        synchronized (ImportService.class) {
            if (importService != null) return importService;
            importService = new ImportService();
            // ** MonitorExit[var0] (shouldn't be in output)
            return importService;
        }
    }

    public boolean analyzeDataSource(ImportDataDto importDataDto) {
        importDataDto.setImportFileInfo(new ImportFileInfo());
        AtomicBoolean result = new AtomicBoolean(true);
        this.importFuncMap.forEach((unitKey, importFunc) -> {
            if ((unitKey.getMask() & importDataDto.getDataMask()) == 0) {
                return;
            }
            List dataStructures = (List)importDataDto.getData().get(unitKey.getField());
            if (CollectionUtil.isEmpty((Collection)dataStructures)) {
                LOGGER.warn("Don't need to import {}, data structure array is empty", new Object[]{unitKey.getType()});
                return;
            }
            importDataDto.setDataStructure((List)importDataDto.getData().get(unitKey.getField()));
            result.set(result.get() & (Boolean)importFunc.apply(importDataDto, unitKey));
        });
        return result.get();
    }

    public boolean importTimeInfo(ImportDataDto importDataDto, UnitKey unitKey) {
        return this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.TIME_SNAPSHOT);
    }

    public boolean importCpuProfile(ImportDataDto importDataDto, UnitKey unitKey) {
        String sessionId = importDataDto.getSessionId();
        long diffTime = TimeManager.getInstance().getDiffMonoTime(sessionId, importDataDto.getDeviceKey(), TimeUnit.MICROSECONDS);
        ArkCpuService arkCpuService = ArkRecordManager.getInstance().creatArkCpuService(sessionId);
        HashSet<Integer> tidSet = new HashSet<Integer>();
        for (DataStructure dataStructure : importDataDto.getDataStructure()) {
            if (dataStructure == null || dataStructure.getFile() == null) {
                LOGGER.warn("Don't need to import {}, file information is empty", new Object[]{unitKey.getType()});
                return true;
            }
            String filePath = dataStructure.getFile().getPath();
            int tid = JSTraceParser.getTidFromProfilePath((String)filePath);
            tid = tid <= 0 ? importDataDto.getPid() : tid;
            tidSet.add(tid);
            JsTraceFileService.getInstance().saveTraceFile(sessionId, UnitKey.CPU_PROFILE.getType(), filePath, System.currentTimeMillis());
            if (arkCpuService.readAndParseCpuProfile(sessionId, tid, filePath, diffTime)) continue;
            LOGGER.warn("Failed to read cpu profiler file. path:{}", new Object[]{DocumentUtils.getRelativePath((String)filePath)});
            return false;
        }
        ArkRecordManager.getInstance().addArkInstance(importDataDto.getSessionId(), tidSet);
        return true;
    }

    public boolean importHeapUsage(ImportDataDto importDataDto, UnitKey unitKey) {
        if (!this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.TIME_SNAPSHOT)) {
            return false;
        }
        if (!ArkVmProfilerDao.getInstance().hasTidOnArkHeapUsage(importDataDto.getSessionId())) {
            return ArkVmProfilerDao.getInstance().addTidOnArkHeapUsage(importDataDto.getSessionId(), importDataDto.getPid());
        }
        return true;
    }

    public boolean importHeapStats(ImportDataDto importDataDto, UnitKey unitKey) {
        if (!this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.TIME_SNAPSHOT)) {
            return false;
        }
        if (!ArkVmProfilerDao.getInstance().hasTidOnArkHeapStats(importDataDto.getSessionId())) {
            return ArkVmProfilerDao.getInstance().addTidOnArkHeapStats(importDataDto.getSessionId(), importDataDto.getPid());
        }
        return true;
    }

    public boolean importEnergy(ImportDataDto importDataDto, UnitKey unitKey) {
        return this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.ENERGY);
    }

    public boolean importHeapTimeLine(ImportDataDto importDataDto, UnitKey unitKey) {
        String sessionId = importDataDto.getSessionId();
        ArkMemoryService service = ArkRecordManager.getInstance().creatArkMemoryService(sessionId);
        HashSet<Integer> tidSet = new HashSet<Integer>();
        for (DataStructure dataStructure : importDataDto.getDataStructure()) {
            if (dataStructure == null || dataStructure.getFile() == null) {
                LOGGER.warn("Don't need to import {}, file information is empty", new Object[]{unitKey.getType()});
                return true;
            }
            String filePath = dataStructure.getFile().getPath();
            if (!filePath.endsWith(HEAP_TIME_LINE)) continue;
            RawHeapSnapshot rawHeapSnapshot = service.handlerTraceFile(filePath);
            if (!this.saveTraceFile(filePath, rawHeapSnapshot, sessionId, unitKey)) {
                return false;
            }
            int tid = JSTraceParser.getTidFromProfilePath((String)filePath);
            tid = tid <= 0 ? importDataDto.getPid() : tid;
            service.setStartRecordTimeMap(tid, rawHeapSnapshot.getStartTime().longValue());
            service.parseArkHeapTimeline(sessionId, tid, rawHeapSnapshot, false);
            tidSet.add(tid);
        }
        ArkRecordManager.getInstance().addArkInstance(importDataDto.getSessionId(), tidSet);
        ArkRecordManager.getInstance().getArkMemoryService(sessionId).calculateTotalSize();
        return true;
    }

    public boolean importHeapSnapshot(ImportDataDto importDataDto, UnitKey unitKey) {
        String sessionId = importDataDto.getSessionId();
        ArkMemoryService service = ArkRecordManager.getInstance().creatArkMemoryService(sessionId);
        for (DataStructure dataStructure : importDataDto.getDataStructure()) {
            if (dataStructure == null) {
                LOGGER.warn("Don't need to import {}, dataStructure is empty", new Object[]{unitKey.getType()});
                return true;
            }
            if (dataStructure.getFile() != null) {
                RawHeapSnapshot rawHeapSnapshot;
                String filePath = dataStructure.getFile().getPath();
                if (!this.saveTraceFile(filePath, rawHeapSnapshot = service.handlerTraceFile(filePath), sessionId, unitKey)) {
                    return false;
                }
                service.saveHeapSnapshotToRootMap(rawHeapSnapshot);
                continue;
            }
            if (dataStructure.getDatabase() != null) {
                if (this.dealDbData(dataStructure, sessionId, DatabaseType.TIME_SNAPSHOT)) continue;
                return false;
            }
            LOGGER.warn("The imported information is incorrect.");
        }
        return true;
    }

    public boolean importArkUISnapshot(ImportDataDto importDataDto, UnitKey unitKey) {
        String sessionId = importDataDto.getSessionId();
        if (ArkUISnapshotService.existArkUISnapshotService((String)sessionId)) {
            LOGGER.warn("Session {} data exist", new Object[]{sessionId});
            return true;
        }
        ArkUISnapshotService service = ArkUISnapshotService.creatArkUISnapshotService((String)sessionId);
        for (DataStructure dataStructure : importDataDto.getDataStructure()) {
            if (dataStructure == null) {
                LOGGER.warn("Don't need to import {}, dataStructure is empty", new Object[]{unitKey.getType()});
                return true;
            }
            DataStructure.ArkUISnapshotFileData data = dataStructure.getArkuiSnapshot();
            if (data == null) {
                LOGGER.warn("The arkuiSnapshot imported information is incorrect.");
                return false;
            }
            String content = "";
            String pixelMap = "";
            try {
                String treePath = data.getTreePath();
                Path normalizedTreePath = Paths.get(treePath, new String[0]).normalize();
                if (normalizedTreePath.toString().contains("..")) {
                    LOGGER.warn("Blocked path traversal attempt in treePath: {}", new Object[]{treePath});
                    throw new SecurityException("Path traversal detected in treePath");
                }
                content = FileUtils.readFileToString((File)normalizedTreePath.toFile(), (Charset)StandardCharsets.UTF_8);
                String imagePath = data.getImagePath();
                Path normalizedImagePath = Paths.get(imagePath, new String[0]).normalize();
                if (normalizedImagePath.toString().contains("..")) {
                    LOGGER.warn("Blocked path traversal attempt in imagePath: {}", new Object[]{imagePath});
                    throw new SecurityException("Invalid path traversal sequence in imagePath");
                }
                pixelMap = DocumentUtils.readImageToString((String)normalizedImagePath.toString(), (String)"png");
            }
            catch (IOException e) {
                return false;
            }
            ArkUIComponentSnapshotDetail arkUISnapshot = new ArkUIComponentSnapshotDetail(JSONObject.parseObject((String)content), pixelMap);
            ArkUIComponentSnapshot savedSnapshot = new ArkUIComponentSnapshot(dataStructure.getArkuiSnapshot().getId(), dataStructure.getArkuiSnapshot().getTimestampNanos(), dataStructure.getArkuiSnapshot().getStartMillisTime(), dataStructure.getArkuiSnapshot().getEndMillisTime(), dataStructure.getArkuiSnapshot().getDurationNanos(), dataStructure.getArkuiSnapshot().isImport(), data.getTreePath(), data.getImagePath());
            service.saveArkUISnapshot(savedSnapshot, arkUISnapshot);
        }
        return true;
    }

    public boolean importCjHeapSnapshot(ImportDataDto importDataDto, UnitKey unitKey) {
        return CangjieExtManager.invokeImportCjHeapSnapshot(importDataDto, unitKey);
    }

    public boolean importCjHeapTimeLine(ImportDataDto importDataDto, UnitKey unitKey) {
        return CangjieExtManager.invokeImportCjHeapTimeLine(importDataDto, unitKey);
    }

    public boolean importNativeHook(ImportDataDto importDataDto, UnitKey unitKey) {
        String sessionId = importDataDto.getSessionId();
        boolean hasImport = this.importDb(sessionId, importDataDto.getDataStructure(), DatabaseType.NATIVE_HOOK);
        NativeHookPluginService.getOrNewPluginService(sessionId).importHistoricalData(sessionId);
        return hasImport;
    }

    public boolean importCpu(ImportDataDto importDataDto, UnitKey unitKey) {
        boolean hasImport = this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.CPU);
        CpuQueryService.getInstance().importHistoricalData(importDataDto.getSessionId());
        return hasImport;
    }

    public boolean importMemory(ImportDataDto importDataDto, UnitKey unitKey) {
        boolean hasImport = this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.MEMORY);
        String sessionId = importDataDto.getSessionId();
        MemoryPluginService.getOrNewMemoryPluginService(sessionId).importHistoricalData(sessionId);
        return hasImport;
    }

    public boolean importFps(ImportDataDto importDataDto, UnitKey unitKey) {
        return this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.FPS);
    }

    public boolean importGpu(ImportDataDto importDataDto, UnitKey unitKey) {
        return this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.GPU);
    }

    public boolean importArkUIState(ImportDataDto importDataDto, UnitKey unitKey) {
        if (!this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.ARKUI_STATE_VARIABLE)) {
            return false;
        }
        if (ArkUiStateVariableService.getInstance().checkAndAddEffectComponentCountColumn(importDataDto.getSessionId())) {
            ArkUiStateVariableService.getInstance().updateEffectComponentCount(importDataDto.getSessionId());
        }
        ArkUiStateVariableService.getInstance().checkAndAddArkUIStateV2Columns(importDataDto.getSessionId());
        return true;
    }

    public boolean importNetwork(ImportDataDto importDataDto, UnitKey unitKey) {
        return this.importDb(importDataDto.getSessionId(), importDataDto.getDataStructure(), DatabaseType.NETWORK);
    }

    public boolean importFile(ImportDataDto importDataDto, UnitKey unitKey) {
        List dataStructures = importDataDto.getDataStructure();
        DataStructure dataStructure = (DataStructure)dataStructures.get(0);
        if (dataStructure != null && dataStructure.getFile() != null) {
            this.dealFilePath(unitKey, dataStructure.getFile().getPath(), importDataDto.getImportFileInfo());
            return true;
        }
        LOGGER.warn("Don't need to import {}, file information is empty", new Object[]{unitKey.getType()});
        return true;
    }

    private boolean saveTraceFile(String filePath, RawHeapSnapshot rawHeapSnapshot, String sessionId, UnitKey unitKey) {
        if (rawHeapSnapshot == null) {
            LOGGER.warn("Failed to handler trace file.");
            return false;
        }
        JsTraceFileService.getInstance().saveTraceFile(sessionId, unitKey.getType(), filePath, rawHeapSnapshot.getStartTime().longValue());
        return true;
    }

    private boolean importDb(String sessionId, List<DataStructure> dataStructures, DatabaseType databaseType) {
        for (DataStructure dataStructure : dataStructures) {
            if (this.dealDbData(dataStructure, sessionId, databaseType)) continue;
            return false;
        }
        return true;
    }

    private boolean dealDbData(DataStructure dataStructure, String sessionId, DatabaseType databaseType) {
        if (dataStructure == null || dataStructure.getDatabase() == null) {
            LOGGER.warn("Don't need to import {}, database information is empty", new Object[]{databaseType});
            return true;
        }
        String dbPath = dataStructure.getDatabase().getPath();
        DatabaseManager.getInstance().connectDatabase(sessionId, dbPath, databaseType);
        return true;
    }

    private void dealFilePath(UnitKey unitKey, String filePath, ImportFileInfo importFileInfo) {
        switch (unitKey) {
            case USER_TRACE: 
            case CPU_TRACE: {
                importFileInfo.setCpuTraceFilePath(filePath);
                break;
            }
            case FRAME: {
                importFileInfo.setGpuDataJsonPath(filePath);
                break;
            }
            case HIPERF_THREADS: {
                importFileInfo.setHiPerfThreadsJsonPath(filePath);
                break;
            }
            case PERF_DATA: {
                importFileInfo.setPerfDataFilePath(filePath);
                break;
            }
            case ABILITY_DATA: {
                importFileInfo.setAbilityDataJsonPath(filePath);
                break;
            }
            case ANIMATION: {
                importFileInfo.setAnimationDataJsonPath(filePath);
                break;
            }
            case ETS_REDUNDANT_DATA: {
                importFileInfo.setEtsRedundantFilePath(filePath);
                break;
            }
            case GPU_COUNTERS: {
                importFileInfo.setGpuCountersFilePath(filePath);
                break;
            }
            case OFFLINE_SYMBOLS: {
                importFileInfo.setOfflineSymbolsDataJsonPath(filePath);
                break;
            }
            case RS_NODE: {
                importFileInfo.setRsNodeJsonPath(filePath);
                break;
            }
            default: {
                LOGGER.warn("The unitKey is incorrect.");
            }
        }
    }
}

