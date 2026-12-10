/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  io.grpc.CallOptions
 *  io.grpc.Channel
 *  io.grpc.ClientCall
 *  io.grpc.ClientInterceptor
 *  io.grpc.ManagedChannel
 *  io.grpc.ManagedChannelBuilder
 *  io.grpc.MethodDescriptor
 *  io.grpc.MethodDescriptor$MethodType
 */
package com.huawei.deveco.insight.ohos.ability.grpc.factory;

import com.huawei.deveco.insight.ohos.ability.grpc.interceptor.AbstractBaseClientInterceptor;
import com.huawei.deveco.insight.ohos.ability.grpc.interceptor.GrpcClientInterceptorCenter;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import io.grpc.CallOptions;
import io.grpc.Channel;
import io.grpc.ClientCall;
import io.grpc.ClientInterceptor;
import io.grpc.ManagedChannel;
import io.grpc.ManagedChannelBuilder;
import io.grpc.MethodDescriptor;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;

public class GrpcChannelFactory {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(GrpcChannelFactory.class);
    private static final ConcurrentHashMap<String, ManagedChannel> CHANNEL_HASH_BASED_TABLE = new ConcurrentHashMap();
    private static final ClientInterceptor GRPC_CLIENT_INTERCEPTOR;

    private GrpcChannelFactory() {
    }

    public static ManagedChannel getChannel(String host, int port) {
        return GrpcChannelFactory.getChannel(host + ":" + port);
    }

    private static ManagedChannel getChannel(String target) {
        return CHANNEL_HASH_BASED_TABLE.computeIfAbsent(target, clKey -> ManagedChannelBuilder.forTarget((String)clKey).intercept(new ClientInterceptor[]{GRPC_CLIENT_INTERCEPTOR}).usePlaintext().maxInboundMessageSize(1048576000).build());
    }

    private static AbstractBaseClientInterceptor buildCallOptionInterceptor() {
        return new AbstractBaseClientInterceptor(){

            public <ReqT, RespT> ClientCall<ReqT, RespT> interceptCall(MethodDescriptor<ReqT, RespT> methodDescriptor, CallOptions callOptions, Channel channel) {
                CallOptions nwCallOptions = callOptions;
                if (MethodDescriptor.MethodType.UNARY.equals((Object)methodDescriptor.getType())) {
                    nwCallOptions = callOptions.withDeadlineAfter(30L, TimeUnit.SECONDS);
                }
                return channel.newCall(methodDescriptor, nwCallOptions);
            }

            @Override
            public int index() {
                return 1;
            }

            @Override
            public boolean filter(MethodDescriptor m) {
                return true;
            }
        };
    }

    public static void closeChannel(String host, int port) {
        GrpcChannelFactory.closeChannel(host + ":" + port);
    }

    public static void closeChannel(String target) {
        ManagedChannel removed = CHANNEL_HASH_BASED_TABLE.remove(target);
        if (removed == null) {
            LOGGER.warn("Close channel error, channel is null");
            return;
        }
        try {
            removed.shutdown().awaitTermination(1L, TimeUnit.SECONDS);
        }
        catch (InterruptedException exception) {
            LOGGER.warn("Close channel error. {}", new Object[]{exception.getMessage()});
        }
    }

    static {
        GrpcClientInterceptorCenter interceptorCenter = new GrpcClientInterceptorCenter();
        interceptorCenter.addInterceptor(GrpcChannelFactory.buildCallOptionInterceptor());
        GRPC_CLIENT_INTERCEPTOR = interceptorCenter;
    }
}

