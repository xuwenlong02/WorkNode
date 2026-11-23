/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.utils.AssertUtil
 *  com.huawei.deveco.insight.ohos.utils.StringUtil
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.NetworkProfilerConfigOuterClass;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import java.util.Optional;

public class NetworkProfilerConfigurator
extends PluginConfigurator {
    public NetworkProfilerConfigurator() {
        this.pluginName = "network-profiler";
        this.pluginSha256 = "";
        this.sampleInterval = 1000;
        this.isProtobufSerialize = false;
    }

    @Override
    public CommonTypes.ProfilerPluginConfig build() {
        this.checkParams();
        NetworkProfilerConfigOuterClass.NetworkProfilerConfig.Builder configBuilder = NetworkProfilerConfigOuterClass.NetworkProfilerConfig.newBuilder().setClockId(NetworkProfilerConfigOuterClass.NetworkProfilerConfig.ClockId.BOOTTIME).setSmbPages(16384).setFlushInterval(5).setBlock(true);
        NetworkProfilerConfigOuterClass.NetworkProfilerConfig.Builder copyConfigBuilder = NetworkProfilerConfigOuterClass.NetworkProfilerConfig.newBuilder().setClockId(NetworkProfilerConfigOuterClass.NetworkProfilerConfig.ClockId.BOOTTIME).setSmbPages(16384).setFlushInterval(5).setBlock(true);
        if (this.params.getIsLaunchMode() == null || !this.params.getIsLaunchMode().booleanValue()) {
            configBuilder.addPid(Optional.ofNullable(this.params.getPid()).orElse(0).intValue());
            copyConfigBuilder.addPid(Optional.ofNullable(this.params.getPid()).orElse(0).intValue());
        } else if (this.params.getPid() != null && this.params.getPid() == 0) {
            configBuilder.addStartupProcessName(this.params.getBundleName());
            copyConfigBuilder.addStartupProcessName(StringUtil.anonymousString((String)this.params.getBundleName()));
        } else {
            configBuilder.addRestartProcessName(this.params.getBundleName());
            copyConfigBuilder.addRestartProcessName(StringUtil.anonymousString((String)this.params.getBundleName()));
        }
        NetworkProfilerConfigOuterClass.NetworkProfilerConfig config = configBuilder.build();
        LOGGER.info("network profiler config. {}", new Object[]{copyConfigBuilder.build().toString()});
        return super.buildConfig(config.toByteString());
    }

    private void checkParams() {
        AssertUtil.notNull((Object)this.params, (String)"param in network profiler must not be null.");
    }
}

