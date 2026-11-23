/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.utils.AssertUtil
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CpuPluginConfig;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;

public class CpuPluginConfigurator
extends PluginConfigurator {
    public CpuPluginConfigurator() {
        this.pluginName = "cpu-plugin";
        this.pluginSha256 = "";
        this.sampleInterval = 500;
        this.isProtobufSerialize = true;
    }

    @Override
    public CommonTypes.ProfilerPluginConfig build() {
        this.checkParams();
        CpuPluginConfig.CpuConfig config = CpuPluginConfig.CpuConfig.newBuilder().setPid(this.params.getPid()).setReportProcessInfo(false).build();
        LOGGER.info("cpu plugin config. {}", new Object[]{config});
        return super.buildConfig(config.toByteString());
    }

    private void checkParams() {
        AssertUtil.notNull((Object)this.params, (String)"param in cpu plugin must not be null.");
        AssertUtil.notNull((Object)this.params.getPid(), (String)"pid in cpu plugin param must not be null.");
    }
}

