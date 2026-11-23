/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  io.grpc.Channel
 *  io.grpc.ManagedChannel
 */
package com.huawei.deveco.insight.ohos.ability.grpc.client;

import com.huawei.deveco.insight.ohos.ability.grpc.client.IGrpcClient;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.IProfilerServiceGrpc;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import io.grpc.Channel;
import io.grpc.ManagedChannel;
import java.util.concurrent.ConcurrentHashMap;

public class ProfilerGrpcClient
implements IGrpcClient<IProfilerServiceGrpc.IProfilerServiceStub, IProfilerServiceGrpc.IProfilerServiceBlockingStub, IProfilerServiceGrpc.IProfilerServiceFutureStub> {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(ProfilerGrpcClient.class);
    private static final ConcurrentHashMap<ManagedChannel, ProfilerGrpcClient> PROFILER_CLIENT_MAP = new ConcurrentHashMap();
    private final ManagedChannel channel;
    private final IProfilerServiceGrpc.IProfilerServiceStub asyncClient;
    private final IProfilerServiceGrpc.IProfilerServiceBlockingStub blockClient;
    private final IProfilerServiceGrpc.IProfilerServiceFutureStub futureClient;

    private ProfilerGrpcClient(ManagedChannel channel) {
        LOGGER.info("New profiler grpc client. service: {}", new Object[]{"IProfilerService"});
        this.channel = channel;
        this.asyncClient = IProfilerServiceGrpc.newStub((Channel)this.channel);
        this.blockClient = IProfilerServiceGrpc.newBlockingStub((Channel)this.channel);
        this.futureClient = IProfilerServiceGrpc.newFutureStub((Channel)this.channel);
    }

    public static ProfilerGrpcClient getInstance(ManagedChannel channel) {
        return PROFILER_CLIENT_MAP.computeIfAbsent(channel, ProfilerGrpcClient::new);
    }

    @Override
    public ManagedChannel getChannel() {
        return this.channel;
    }

    @Override
    public IProfilerServiceGrpc.IProfilerServiceStub async() {
        return this.asyncClient;
    }

    @Override
    public IProfilerServiceGrpc.IProfilerServiceBlockingStub block() {
        return this.blockClient;
    }

    @Override
    public IProfilerServiceGrpc.IProfilerServiceFutureStub future() {
        return this.futureClient;
    }

    @Override
    public void shutdown() {
        PROFILER_CLIENT_MAP.remove(this.channel);
    }
}

