/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.utils.AssertUtil
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.XpowerPluginConfig;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;

public class EnergyPluginConfigurator
extends PluginConfigurator {
    public EnergyPluginConfigurator() {
        this.pluginName = "xpower-plugin";
        this.pluginSha256 = "";
        this.sampleInterval = 3000;
        this.isProtobufSerialize = true;
    }

    @Override
    public CommonTypes.ProfilerPluginConfig build() {
        this.checkParams();
        XpowerPluginConfig.XpowerConfig.Builder builder = XpowerPluginConfig.XpowerConfig.newBuilder().setBundleName(this.params.getBundleName() == null ? "" : this.params.getBundleName()).addMessageType(XpowerPluginConfig.XpowerMessageType.REAL_BATTERY).addMessageType(XpowerPluginConfig.XpowerMessageType.APP_STATISTIC).addMessageType(XpowerPluginConfig.XpowerMessageType.APP_DETAIL).addMessageType(XpowerPluginConfig.XpowerMessageType.COMPONENT_TOP).addMessageType(XpowerPluginConfig.XpowerMessageType.THERMAL_REPORT);
        if (!"HomePage".equals(this.params.getSessionId())) {
            builder.addMessageType(XpowerPluginConfig.XpowerMessageType.ABNORMAL_EVENTS);
        }
        XpowerPluginConfig.XpowerConfig config = builder.build();
        return super.buildConfig(config.toByteString());
    }

    private void checkParams() {
        AssertUtil.notNull((Object)this.params, (String)"param in energy plugin must not be null.");
    }
}

