/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.GpuPluginConfig;

public class GpuPluginConfigurator
extends PluginConfigurator {
    public GpuPluginConfigurator() {
        this.pluginName = "gpu-plugin";
        this.pluginSha256 = "";
        this.sampleInterval = 500;
        this.isProtobufSerialize = true;
    }

    @Override
    public CommonTypes.ProfilerPluginConfig build() {
        GpuPluginConfig.GpuConfig config = GpuPluginConfig.GpuConfig.newBuilder().setReportGpuInfo(true).setReportGpuDataArray(true).build();
        LOGGER.info("gpu plugin config. {}", new Object[]{config});
        return super.buildConfig(config.toByteString());
    }
}

