/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.HidumpPluginConfig;

public class FpsPluginConfigurator
extends PluginConfigurator {
    public FpsPluginConfigurator() {
        this.pluginName = "hidump-plugin";
        this.pluginSha256 = "";
        this.sampleInterval = 500;
        this.isProtobufSerialize = false;
    }

    @Override
    public CommonTypes.ProfilerPluginConfig build() {
        HidumpPluginConfig.HidumpConfig config = HidumpPluginConfig.HidumpConfig.newBuilder().setReportFps(true).setSections(10).build();
        LOGGER.info("fps plugin config. {}", new Object[]{config});
        return super.buildConfig(config.toByteString());
    }
}

