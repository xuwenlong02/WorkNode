/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.utils.AssertUtil
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.MemoryPluginCommon;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.MemoryPluginConfig;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;
import java.util.ArrayList;
import java.util.List;

public class MemoryPluginConfigurator
extends PluginConfigurator {
    private final List<MemoryPluginCommon.SysMeminfoType> systemMemoryInfo = new ArrayList<MemoryPluginCommon.SysMeminfoType>(){
        {
            this.add(MemoryPluginCommon.SysMeminfoType.PMEM_MEM_TOTAL);
            this.add(MemoryPluginCommon.SysMeminfoType.PMEM_MEM_FREE);
            this.add(MemoryPluginCommon.SysMeminfoType.PMEM_MEM_AVAILABLE);
            this.add(MemoryPluginCommon.SysMeminfoType.PMEM_KERNEL_RECLAIMABLE);
            this.add(MemoryPluginCommon.SysMeminfoType.PMEM_BUFFERS);
            this.add(MemoryPluginCommon.SysMeminfoType.PMEM_CACHED);
            this.add(MemoryPluginCommon.SysMeminfoType.PMEM_SLAB_RECLAIMABLE);
            this.add(MemoryPluginCommon.SysMeminfoType.PMEM_MAPPED);
        }
    };

    public MemoryPluginConfigurator() {
        this.pluginName = "memory-plugin";
        this.pluginSha256 = "";
        this.sampleInterval = 500;
        this.isProtobufSerialize = true;
    }

    @Override
    public CommonTypes.ProfilerPluginConfig build() {
        this.checkParams();
        MemoryPluginConfig.MemoryConfig config = MemoryPluginConfig.MemoryConfig.newBuilder().addPid(this.params.getPid()).setReportProcessTree(false).setReportProcessMemInfo(true).setReportAppMemInfo(false).setReportAppMemByMemoryService(false).setReportSmapsMemInfo(true).setReportGpuMemInfo(false).setReportGpuDumpInfo(false).setReportSysmemMemInfo(true).addAllSysMeminfoCounters(this.systemMemoryInfo).setParseSmapsRollup(this.params.getMemoryConfig().getParseSmapsRollup()).build();
        LOGGER.info("memory plugin config. {}", new Object[]{config});
        return super.buildConfig(config.toByteString());
    }

    private void checkParams() {
        AssertUtil.notNull((Object)this.params, (String)"params in memory plugin param must not be null.");
        AssertUtil.notNull((Object)this.params.getPid(), (String)"pid in memory plugin param must not be null.");
    }
}

