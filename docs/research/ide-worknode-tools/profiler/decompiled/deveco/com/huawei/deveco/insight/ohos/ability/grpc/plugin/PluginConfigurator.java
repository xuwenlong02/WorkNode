/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.protobuf.ByteString
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.google.protobuf.ByteString;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.model.dto.request.grpc.GrpcParams;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;

public abstract class PluginConfigurator {
    protected static final LogPrinter LOGGER = LogPrinter.createLogger(PluginConfigurator.class);
    protected String pluginName;
    protected String pluginSha256;
    protected int sampleInterval;
    protected boolean isProtobufSerialize;
    protected GrpcParams params;

    public PluginConfigurator setGrpcParams(GrpcParams params) {
        this.params = params;
        return this;
    }

    public abstract CommonTypes.ProfilerPluginConfig build();

    protected CommonTypes.ProfilerPluginConfig buildConfig(ByteString configData) {
        return CommonTypes.ProfilerPluginConfig.newBuilder().setName(this.pluginName).setPluginSha256(this.pluginSha256).setSampleInterval(this.sampleInterval).setIsProtobufSerialize(this.isProtobufSerialize).setConfigData(configData).build();
    }
}

