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
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.NetworkPluginConfig;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import java.util.Optional;

public class NetworkPluginConfigurator
extends PluginConfigurator {
    public NetworkPluginConfigurator() {
        this.pluginName = "network-plugin";
        this.pluginSha256 = "";
        this.sampleInterval = 1000;
        this.isProtobufSerialize = false;
    }

    @Override
    public CommonTypes.ProfilerPluginConfig build() {
        NetworkPluginConfig.NetworkConfig copyConfig;
        NetworkPluginConfig.NetworkConfig config;
        this.checkParams();
        if (this.params.getIsLaunchMode() == null || !this.params.getIsLaunchMode().booleanValue()) {
            config = NetworkPluginConfig.NetworkConfig.newBuilder().setSinglePid(Optional.ofNullable(this.params.getPid()).orElse(0)).build();
            copyConfig = NetworkPluginConfig.NetworkConfig.newBuilder().setSinglePid(Optional.ofNullable(this.params.getPid()).orElse(0)).build();
        } else if (this.params.getPid() != null && this.params.getPid() == 0) {
            config = NetworkPluginConfig.NetworkConfig.newBuilder().setStartupProcessName(this.params.getBundleName()).build();
            copyConfig = NetworkPluginConfig.NetworkConfig.newBuilder().setStartupProcessName(StringUtil.anonymousString((String)this.params.getBundleName())).build();
        } else {
            config = NetworkPluginConfig.NetworkConfig.newBuilder().setRestartProcessName(this.params.getBundleName()).build();
            copyConfig = NetworkPluginConfig.NetworkConfig.newBuilder().setRestartProcessName(StringUtil.anonymousString((String)this.params.getBundleName())).build();
        }
        LOGGER.info("network plugin config. {}", new Object[]{copyConfig});
        return super.buildConfig(config.toByteString());
    }

    private void checkParams() {
        AssertUtil.notNull((Object)this.params, (String)"param in network plugin must not be null.");
    }
}

