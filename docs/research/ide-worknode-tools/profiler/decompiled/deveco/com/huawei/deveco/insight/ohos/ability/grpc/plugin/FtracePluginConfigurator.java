/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.utils.AssertUtil
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.TracePluginConfigOuterClass;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;

public class FtracePluginConfigurator
extends PluginConfigurator {
    public FtracePluginConfigurator() {
        this.pluginName = "ftrace-plugin";
        this.pluginSha256 = "";
        this.sampleInterval = 1000;
        this.isProtobufSerialize = false;
    }

    @Override
    public CommonTypes.ProfilerPluginConfig build() {
        this.checkParams();
        TracePluginConfigOuterClass.TracePluginConfig.Builder builder = TracePluginConfigOuterClass.TracePluginConfig.newBuilder().addAllFtraceEvents(this.params.getFtraceConfig().getEvents()).addAllHitraceCategories(this.params.getFtraceConfig().getCategories()).setBufferSizeKb(204800).setFlushIntervalMs(1000).setFlushThresholdKb(4096).setParseKsyms(true).setClock("boot").setTracePeriodMs(200).setDebugOn(false);
        if (this.params.getFtraceConfig().isLiteMode()) {
            builder.addHitraceApps(this.params.getBundleName());
            builder.addHitraceApps("render_service");
            builder.addHitraceApps("com.ohos.sceneboard");
        }
        TracePluginConfigOuterClass.TracePluginConfig config = builder.build();
        LOGGER.info("ftrace plugin config. {}", new Object[]{config});
        return super.buildConfig(config.toByteString());
    }

    private void checkParams() {
        AssertUtil.notNull((Object)this.params, (String)"param in ftrace plugin must not be null.");
        AssertUtil.notNull((Object)this.params.getFtraceConfig(), (String)"config in ftrace plugin param must not be null.");
        AssertUtil.notEmpty(this.params.getFtraceConfig().getCategories(), (String)"ftrace category in ftrace plugin param must not be null.");
    }
}

