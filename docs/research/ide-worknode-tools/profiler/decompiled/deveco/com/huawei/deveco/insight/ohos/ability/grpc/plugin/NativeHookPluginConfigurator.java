/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.utils.AssertUtil
 *  com.huawei.deveco.insight.ohos.utils.StringUtil
 *  com.huawei.deveco.insight.ohos.utils.trace.TraceUtils
 *  org.apache.commons.lang3.ObjectUtils
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.NativeHookConfigOuterClass;
import com.huawei.deveco.insight.ohos.model.dto.request.grpc.NativeConfig;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import com.huawei.deveco.insight.ohos.utils.trace.TraceUtils;
import java.util.ArrayList;
import java.util.List;
import org.apache.commons.lang3.ObjectUtils;

public class NativeHookPluginConfigurator
extends PluginConfigurator {
    private static final String ALL_HEAP_AND_ANONYMOUS_UNIT = "All Heap & Anonymous VM";
    private static final String ALL_HEAP_UNIT = "All Heap";
    private static final String ALL_ANONYMOUS_VM_UNIT = "All Anonymous VM";
    private static final String GRAPHIC_MEMORY_UNIT = "Graphic Memory";
    private static final String SYSTEM_RESOURCES_UNIT = "System Resources";
    private static final String NATIVE_SNAPSHOT_UNIT = "Native Snapshot";
    private static final String NATIVE_LEAKS = "Native Leaks";
    private static final String COM_MEMORY = "ComMemory";
    private static final List<String> HEAP_TAG_LIST = List.of("RES_ARKTS_HEAP_MASK", "RES_JS_HEAP_MASK", "RES_VMA_ARKWEB");
    private static final List<String> GLOBAL_TAG = List.of("RES_ARK_GLOBAL_HANDLE");
    private static final List<String> LOCAL_TAG = List.of("RES_ARK_LOCAL_HANDLE");
    private static final List<String> ANONYMOUS_TAG_LIST = List.of("RES_DMABUF_MASK", "RES_FD_ALL", "RES_KMP_HEAP_MASK", "RES_ASHMEM_MASK", "RES_SO_MASK");
    private static final List<String> GRAPHIC_TAG_LIST = List.of("RES_GPU_VK", "RES_GPU_GLES_IMAGE", "RES_GPU_GLES_BUFFER", "RES_GPU_CL_IMAGE", "RES_GPU_CL_BUFFER");
    private static final List<String> SYSRES_TAG_LIST = List.of("RES_FD_ALL", "RES_THREAD_ALL");
    private static final List<NativeHookConfigOuterClass.AsyncFlagType> ASYNC_FLAG_TYPE_LIST = List.of(NativeHookConfigOuterClass.AsyncFlagType.ALL_ASYNC_NESTED_TYPE);
    private static final int FILE_CACHE_BUFFER_SIZE = 32;

    public NativeHookPluginConfigurator() {
        this.pluginName = "nativehook";
        this.pluginSha256 = "";
        this.sampleInterval = 2000;
        this.isProtobufSerialize = true;
    }

    private void handleUnitsConfig(NativeHookConfigOuterClass.NativeHookConfig.Builder builder, NativeConfig nativeConfig, List<String> unitsNameList) {
        List<String> recordDataRangeOptions = nativeConfig.getRecordDataRangeOptions();
        if (unitsNameList.contains(ALL_HEAP_UNIT) || unitsNameList.contains(ALL_HEAP_AND_ANONYMOUS_UNIT)) {
            if (recordDataRangeOptions.contains("Malloc")) {
                builder.setMallocDisable(false);
            }
            List<String> runHeapList = this.getHeapList(recordDataRangeOptions);
            builder.addAllRestraceTag(runHeapList);
        }
        if (!nativeConfig.isSampling() && (unitsNameList.contains(NATIVE_SNAPSHOT_UNIT) || unitsNameList.contains(NATIVE_LEAKS))) {
            builder.setMallocDisable(false);
            builder.setNativeOrphansnapshotsEnable(true);
        }
        if (unitsNameList.contains(ALL_ANONYMOUS_VM_UNIT) || unitsNameList.contains(ALL_HEAP_AND_ANONYMOUS_UNIT)) {
            builder.setMmapDisable(false);
            builder.addAllRestraceTag(ANONYMOUS_TAG_LIST);
        }
        if (unitsNameList.contains(GRAPHIC_MEMORY_UNIT)) {
            builder.addAllRestraceTag(GRAPHIC_TAG_LIST);
        }
        if (unitsNameList.contains(SYSTEM_RESOURCES_UNIT)) {
            builder.addAllRestraceTag(SYSRES_TAG_LIST);
        }
    }

    @Override
    public CommonTypes.ProfilerPluginConfig build() {
        this.checkParams();
        NativeHookConfigOuterClass.NativeHookConfig.Builder builder = this.initConfig();
        NativeConfig nativeConfig = this.params.getNativeConfig();
        if (Boolean.TRUE.equals(nativeConfig.getIsLaunchMode())) {
            builder.setStartupMode(true).setProcessName(this.params.getBundleName());
        } else {
            builder.setPid(this.params.getPid());
        }
        builder.setFilterSize((Integer)ObjectUtils.defaultIfNull((Object)nativeConfig.getFilterSize(), (Object)1024)).setMaxStackDepth((Integer)ObjectUtils.defaultIfNull((Object)nativeConfig.getMaxStackDepth(), (Object)10)).setFpUnwind((Boolean)ObjectUtils.defaultIfNull((Object)nativeConfig.getIsFpUnwind(), (Object)true)).setSampleInterval((Integer)ObjectUtils.defaultIfNull((Object)nativeConfig.getSamplingSize(), (Object)4096)).setDiscardDestroyedTraces(nativeConfig.isDiscardDestroyedTraces()).setArkuiMemTraceEnable(COM_MEMORY.equals(this.params.getSessionName()));
        if (nativeConfig.isDiscardDestroyedTraces()) {
            builder.setFileCacheBufferSize(32);
            builder.setUseFileCacheMode(true);
        }
        this.handleUnitsConfig(builder, nativeConfig, nativeConfig.getUnitsNameList());
        if (nativeConfig.isSampling()) {
            builder.setStatisticsInterval(nativeConfig.getStatisticsInterval());
        }
        if (nativeConfig.isRecordJsStack()) {
            builder.setJsStackReport(1).setMaxJsStackDepth(nativeConfig.getJsStackDepth());
        }
        if (nativeConfig.isRecordAsyncStack()) {
            TraceUtils.trace((String)"RECORD_ASYNC_STACK", null);
            builder.setAsyncStackEnable(true);
            builder.addAllAsyncType(ASYNC_FLAG_TYPE_LIST);
            builder.setUniqueStackTableSize(256);
            builder.setNestedAsyncStackEnable(true);
            builder.setAsyncNestingDepth(nativeConfig.getAsyncNestingDepth());
            builder.setAsyncTaskStackDepth(nativeConfig.getAsyncBacktraceDepth());
        }
        if (StringUtil.isEmpty((String)builder.getProcessName())) {
            LOGGER.info("native hook plugin config. {}", new Object[]{builder.toString()});
        } else {
            builder.setProcessName(StringUtil.anonymousString((String)this.params.getBundleName()));
            LOGGER.info("native hook plugin config. {}", new Object[]{builder.toString()});
            builder.setProcessName(this.params.getBundleName());
        }
        NativeHookConfigOuterClass.NativeHookConfig config = builder.build();
        return super.buildConfig(config.toByteString());
    }

    private NativeHookConfigOuterClass.NativeHookConfig.Builder initConfig() {
        return NativeHookConfigOuterClass.NativeHookConfig.newBuilder().setSaveFile(false).setSmbPages(16384).setMallocDisable(true).setMmapDisable(true).setMemtraceEnable(true).setFreeStackReport(false).setMunmapStackReport(false).setMallocFreeMatchingInterval(0).setMallocFreeMatchingCnt(0).setStringCompressed(true).setBlocked(true).setRecordAccurately(true).setCallframeCompress(true).setOfflineSymbolization(false).setNativeOrphansnapshotsEnable(false);
    }

    private void checkParams() {
        AssertUtil.notNull((Object)this.params, (String)"param in native hook plugin must not be null.");
        AssertUtil.notNull((Object)this.params.getNativeConfig(), (String)"config in native hook param must not be null.");
        if (Boolean.TRUE.equals(this.params.getIsLaunchMode())) {
            AssertUtil.notNull((Object)this.params.getBundleName(), (String)"bundle name in native hook param must not be null.");
        } else {
            AssertUtil.notNull((Object)this.params.getPid(), (String)"pid in native hook param must not be null.");
        }
    }

    private List<String> getHeapList(List<String> recordDataRangeOptions) {
        ArrayList<String> runHeapList = new ArrayList<String>(HEAP_TAG_LIST);
        if (recordDataRangeOptions.contains("Global Handle")) {
            runHeapList.addAll(GLOBAL_TAG);
        }
        if (recordDataRangeOptions.contains("Local Handle")) {
            runHeapList.addAll(LOCAL_TAG);
        }
        return runHeapList;
    }
}

