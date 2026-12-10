/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.google.protobuf.InvalidProtocolBufferException
 *  com.huawei.deveco.insight.ohos.dao.NativeHookDao
 *  com.huawei.deveco.insight.ohos.model.dto.Time
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.insight.ohos.service.trace;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.google.protobuf.InvalidProtocolBufferException;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.NativeHookConfigOuterClass;
import com.huawei.deveco.insight.ohos.ability.trace.TraceFileParser;
import com.huawei.deveco.insight.ohos.dao.NativeHookDao;
import com.huawei.deveco.insight.ohos.model.bo.trace.TraceFileHeader;
import com.huawei.deveco.insight.ohos.model.dto.Time;
import com.huawei.deveco.insight.ohos.model.dto.request.grpc.NativeConfig;
import com.huawei.deveco.insight.ohos.model.dto.response.allocation.TraceFileInfo;
import java.io.IOException;
import java.util.Objects;
import java.util.Optional;
import java.util.concurrent.TimeUnit;
import java.util.function.Function;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class TraceFileParseService {
    @Generated
    private static final Logger LOGGER = LoggerFactory.getLogger(TraceFileParseService.class);
    private static final String NATIVE_HOOK_CONFIG_PLUGIN_NAME = "nativehook_config";
    private static volatile TraceFileParseService traceFileParseService = null;
    private static final Long REMAIN_SUFFIX = 1000000L;

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static TraceFileParseService getInstance() {
        if (traceFileParseService != null) return traceFileParseService;
        Class<TraceFileParseService> clazz = TraceFileParseService.class;
        synchronized (TraceFileParseService.class) {
            if (traceFileParseService != null) return traceFileParseService;
            traceFileParseService = new TraceFileParseService();
            // ** MonitorExit[var0] (shouldn't be in output)
            return traceFileParseService;
        }
    }

    public TraceFileInfo parseTraceFile(String filePath, Function<CommonTypes.ProfilerPluginData, Boolean> consumer) throws IOException {
        TraceFileInfo traceFileInfo = null;
        try (TraceFileParser parser = TraceFileParser.open(filePath);){
            Optional<TraceFileHeader> optionalHeader;
            while ((optionalHeader = parser.nextPluginHeader()).isPresent()) {
                Optional<CommonTypes.ProfilerPluginData> optionalPluginData;
                TraceFileHeader header = optionalHeader.get();
                if (header.getDataType() != 0) continue;
                while ((optionalPluginData = parser.nextSegmentData()).isPresent()) {
                    Optional<NativeConfig> optionalConfig;
                    if (consumer.apply(optionalPluginData.get()).booleanValue() || (optionalConfig = this.parseNativeConfig(optionalPluginData.get())).isEmpty()) continue;
                    traceFileInfo = TraceFileInfo.builder().time(new Time(header.getRealtime(), header.getDurationNs())).config(optionalConfig.get()).build();
                    LOGGER.info("Parse trace file info: {}.", (Object)traceFileInfo);
                }
            }
            TraceFileInfo traceFileInfo2 = traceFileInfo;
            return traceFileInfo2;
        }
    }

    private Optional<NativeConfig> parseNativeConfig(CommonTypes.ProfilerPluginData pluginData) throws InvalidProtocolBufferException {
        if (!Objects.equals(pluginData.getName(), NATIVE_HOOK_CONFIG_PLUGIN_NAME)) {
            LOGGER.warn("Unknown plugin data. name: {}", (Object)pluginData.getName());
            return Optional.empty();
        }
        NativeHookConfigOuterClass.NativeHookConfig nativeHookConfig = NativeHookConfigOuterClass.NativeHookConfig.parseFrom(pluginData.getData());
        return Optional.of(NativeConfig.from(nativeHookConfig));
    }

    public void updateNativeDuration(String sessionId, TraceFileInfo info) {
        Time time;
        if (Objects.isNull(info)) {
            return;
        }
        Long traceMaxTime = NativeHookDao.getInstance().queryNativeHookStatisticsEventMaxTimestamp(sessionId);
        Long traceMinTime = NativeHookDao.getInstance().queryNativeHookStatisticsEventMinTimestamp(sessionId);
        if (traceMaxTime == null || traceMinTime == null) {
            return;
        }
        int statisticsInterval = 0;
        NativeConfig nativeConfig = (NativeConfig)JSONObject.parseObject((String)JSON.toJSONString((Object)info.getConfig()), NativeConfig.class);
        if (nativeConfig != null) {
            statisticsInterval = nativeConfig.getStatisticsInterval();
        }
        if ((time = info.getTime()).getStart() == 0L) {
            time.setStart(traceMinTime - TimeUnit.SECONDS.toNanos(statisticsInterval));
        }
        Long parseStartTime = time.getStart();
        Long parseDuration = time.getDuration();
        Long remainStartTime = parseStartTime % REMAIN_SUFFIX;
        if (traceMaxTime > parseStartTime + parseDuration) {
            info.setTime(new Time(parseStartTime - remainStartTime, traceMaxTime - (parseStartTime - remainStartTime)));
        }
    }
}

