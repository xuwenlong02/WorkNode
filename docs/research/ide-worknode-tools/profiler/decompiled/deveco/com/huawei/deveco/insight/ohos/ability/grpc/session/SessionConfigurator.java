/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.utils.AssertUtil
 */
package com.huawei.deveco.insight.ohos.ability.grpc.session;

import com.huawei.deveco.insight.ohos.ability.grpc.TraceFilePathManager;
import com.huawei.deveco.insight.ohos.ability.grpc.common.GrpcConstants;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.ProfilerServiceTypes;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;

public class SessionConfigurator {
    private GrpcConstants.SessionMode mode;
    private String sessionId;

    public ProfilerServiceTypes.ProfilerSessionConfig build() {
        AssertUtil.notNull((Object)((Object)this.mode), (String)"mode in session config must not be null.");
        AssertUtil.notNull((Object)this.sessionId, (String)"session id in session config must not be null.");
        if (GrpcConstants.SessionMode.ONLINE.equals((Object)this.mode)) {
            return this.createOnlineConfig();
        }
        return this.createOfflineConfig();
    }

    public SessionConfigurator setSessionMode(GrpcConstants.SessionMode mode) {
        this.mode = mode;
        return this;
    }

    public SessionConfigurator setFrontendSessionId(String sessionId) {
        this.sessionId = sessionId;
        return this;
    }

    private ProfilerServiceTypes.ProfilerSessionConfig createOnlineConfig() {
        return ProfilerServiceTypes.ProfilerSessionConfig.newBuilder().setKeepAliveTime(60000).setSessionMode(ProfilerServiceTypes.ProfilerSessionConfig.Mode.ONLINE).setDiscardCacheData(true).addBuffers(ProfilerServiceTypes.ProfilerSessionConfig.BufferConfig.newBuilder().setPages(16384).setPolicy(ProfilerServiceTypes.ProfilerSessionConfig.BufferConfig.Policy.RECYCLE).build()).build();
    }

    private ProfilerServiceTypes.ProfilerSessionConfig createOfflineConfig() {
        String file = TraceFilePathManager.getInstance().creatTraceFilePath(this.sessionId);
        return ProfilerServiceTypes.ProfilerSessionConfig.newBuilder().setKeepAliveTime(60000).setSessionMode(ProfilerServiceTypes.ProfilerSessionConfig.Mode.OFFLINE).setResultFile(file).addBuffers(ProfilerServiceTypes.ProfilerSessionConfig.BufferConfig.newBuilder().setPages(16384).build()).build();
    }
}

