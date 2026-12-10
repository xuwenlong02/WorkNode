/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.util.concurrent.ListenableFuture
 *  com.google.protobuf.Descriptors$FileDescriptor
 *  com.google.protobuf.Descriptors$MethodDescriptor
 *  com.google.protobuf.Descriptors$ServiceDescriptor
 *  com.google.protobuf.Message
 *  io.grpc.BindableService
 *  io.grpc.CallOptions
 *  io.grpc.Channel
 *  io.grpc.ClientCall
 *  io.grpc.ManagedChannel
 *  io.grpc.MethodDescriptor
 *  io.grpc.MethodDescriptor$MethodType
 *  io.grpc.ServerServiceDefinition
 *  io.grpc.ServiceDescriptor
 *  io.grpc.protobuf.ProtoFileDescriptorSupplier
 *  io.grpc.protobuf.ProtoMethodDescriptorSupplier
 *  io.grpc.protobuf.ProtoServiceDescriptorSupplier
 *  io.grpc.protobuf.ProtoUtils
 *  io.grpc.stub.AbstractAsyncStub
 *  io.grpc.stub.AbstractBlockingStub
 *  io.grpc.stub.AbstractFutureStub
 *  io.grpc.stub.AbstractStub
 *  io.grpc.stub.AbstractStub$StubFactory
 *  io.grpc.stub.ClientCalls
 *  io.grpc.stub.ServerCalls
 *  io.grpc.stub.ServerCalls$BidiStreamingMethod
 *  io.grpc.stub.ServerCalls$ClientStreamingMethod
 *  io.grpc.stub.ServerCalls$ServerStreamingMethod
 *  io.grpc.stub.ServerCalls$UnaryMethod
 *  io.grpc.stub.StreamObserver
 *  io.grpc.stub.annotations.RpcMethod
 */
package com.huawei.hosscrcpy.protocol;

import com.google.common.util.concurrent.ListenableFuture;
import com.google.protobuf.Descriptors;
import com.google.protobuf.Message;
import com.huawei.hosscrcpy.protocol.Scrcpy;
import com.huawei.hosscrcpy.protocol.h;
import io.grpc.BindableService;
import io.grpc.CallOptions;
import io.grpc.Channel;
import io.grpc.ClientCall;
import io.grpc.ManagedChannel;
import io.grpc.MethodDescriptor;
import io.grpc.ServerServiceDefinition;
import io.grpc.ServiceDescriptor;
import io.grpc.protobuf.ProtoFileDescriptorSupplier;
import io.grpc.protobuf.ProtoMethodDescriptorSupplier;
import io.grpc.protobuf.ProtoServiceDescriptorSupplier;
import io.grpc.protobuf.ProtoUtils;
import io.grpc.stub.AbstractAsyncStub;
import io.grpc.stub.AbstractBlockingStub;
import io.grpc.stub.AbstractFutureStub;
import io.grpc.stub.AbstractStub;
import io.grpc.stub.ClientCalls;
import io.grpc.stub.ServerCalls;
import io.grpc.stub.StreamObserver;
import io.grpc.stub.annotations.RpcMethod;
import java.util.Iterator;

public final class ScrcpyServiceGrpc {
    private static String a = "ScrcpyService";
    private static volatile MethodDescriptor<Scrcpy.Empty, Scrcpy.ReplyMessage> b;
    private static volatile MethodDescriptor<Scrcpy.Empty, Scrcpy.ReplyEndMessage> c;
    private static volatile MethodDescriptor<Scrcpy.Empty, Scrcpy.ReplyEndMessage> d;
    private static final int e = 0;
    private static final int f = 1;
    private static final int g = 2;
    private static volatile ServiceDescriptor h;

    private ScrcpyServiceGrpc() {
    }

    /*
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="ScrcpyService/onStart", requestType=Scrcpy.Empty.class, responseType=Scrcpy.ReplyMessage.class, methodType=MethodDescriptor.MethodType.SERVER_STREAMING)
    public static MethodDescriptor<Scrcpy.Empty, Scrcpy.ReplyMessage> a() {
        MethodDescriptor methodDescriptor = b;
        if (methodDescriptor != null) return methodDescriptor;
        Class<ScrcpyServiceGrpc> clazz = ScrcpyServiceGrpc.class;
        synchronized (ScrcpyServiceGrpc.class) {
            methodDescriptor = b;
            if (methodDescriptor != null) return methodDescriptor;
            b = methodDescriptor = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.SERVER_STREAMING).setFullMethodName(MethodDescriptor.generateFullMethodName((String)"ScrcpyService", (String)"onStart")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)Scrcpy.Empty.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)Scrcpy.ReplyMessage.getDefaultInstance())).setSchemaDescriptor((Object)new f("onStart")).build();
            // ** MonitorExit[var1_2] (shouldn't be in output)
            return methodDescriptor;
        }
    }

    /*
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="ScrcpyService/onEnd", requestType=Scrcpy.Empty.class, responseType=Scrcpy.ReplyEndMessage.class, methodType=MethodDescriptor.MethodType.UNARY)
    public static MethodDescriptor<Scrcpy.Empty, Scrcpy.ReplyEndMessage> b() {
        MethodDescriptor methodDescriptor = c;
        if (methodDescriptor != null) return methodDescriptor;
        Class<ScrcpyServiceGrpc> clazz = ScrcpyServiceGrpc.class;
        synchronized (ScrcpyServiceGrpc.class) {
            methodDescriptor = c;
            if (methodDescriptor != null) return methodDescriptor;
            c = methodDescriptor = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.UNARY).setFullMethodName(MethodDescriptor.generateFullMethodName((String)"ScrcpyService", (String)"onEnd")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)Scrcpy.Empty.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)Scrcpy.ReplyEndMessage.getDefaultInstance())).setSchemaDescriptor((Object)new f("onEnd")).build();
            // ** MonitorExit[var1_2] (shouldn't be in output)
            return methodDescriptor;
        }
    }

    /*
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="ScrcpyService/onRequestIDRFrame", requestType=Scrcpy.Empty.class, responseType=Scrcpy.ReplyEndMessage.class, methodType=MethodDescriptor.MethodType.UNARY)
    public static MethodDescriptor<Scrcpy.Empty, Scrcpy.ReplyEndMessage> c() {
        MethodDescriptor methodDescriptor = d;
        if (methodDescriptor != null) return methodDescriptor;
        Class<ScrcpyServiceGrpc> clazz = ScrcpyServiceGrpc.class;
        synchronized (ScrcpyServiceGrpc.class) {
            methodDescriptor = d;
            if (methodDescriptor != null) return methodDescriptor;
            d = methodDescriptor = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.UNARY).setFullMethodName(MethodDescriptor.generateFullMethodName((String)"ScrcpyService", (String)"onRequestIDRFrame")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)Scrcpy.Empty.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)Scrcpy.ReplyEndMessage.getDefaultInstance())).setSchemaDescriptor((Object)new f("onRequestIDRFrame")).build();
            // ** MonitorExit[var1_2] (shouldn't be in output)
            return methodDescriptor;
        }
    }

    private static g a(Channel channel) {
        com.huawei.hosscrcpy.protocol.f f2 = new com.huawei.hosscrcpy.protocol.f();
        return (g)com.huawei.hosscrcpy.protocol.ScrcpyServiceGrpc$g.newStub((AbstractStub.StubFactory)f2, (Channel)channel);
    }

    public static c a(ManagedChannel managedChannel) {
        com.huawei.hosscrcpy.protocol.g g2 = new com.huawei.hosscrcpy.protocol.g();
        return (c)com.huawei.hosscrcpy.protocol.ScrcpyServiceGrpc$c.newStub((AbstractStub.StubFactory)g2, (Channel)managedChannel);
    }

    private static e b(Channel channel) {
        h h2 = new h();
        return (e)com.huawei.hosscrcpy.protocol.ScrcpyServiceGrpc$e.newStub((AbstractStub.StubFactory)h2, (Channel)channel);
    }

    /*
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static ServiceDescriptor d() {
        ServiceDescriptor serviceDescriptor = h;
        if (serviceDescriptor != null) return serviceDescriptor;
        Class<ScrcpyServiceGrpc> clazz = ScrcpyServiceGrpc.class;
        synchronized (ScrcpyServiceGrpc.class) {
            serviceDescriptor = h;
            if (serviceDescriptor != null) return serviceDescriptor;
            h = serviceDescriptor = ServiceDescriptor.newBuilder((String)"ScrcpyService").setSchemaDescriptor((Object)new d()).addMethod(ScrcpyServiceGrpc.a()).addMethod(ScrcpyServiceGrpc.b()).addMethod(ScrcpyServiceGrpc.c()).build();
            // ** MonitorExit[var1_2] (shouldn't be in output)
            return serviceDescriptor;
        }
    }

    private static final class f
    extends b
    implements ProtoMethodDescriptorSupplier {
        private final String a;

        f(String string) {
            this.a = string;
        }

        public final Descriptors.MethodDescriptor getMethodDescriptor() {
            return this.getServiceDescriptor().findMethodByName(this.a);
        }
    }

    private static final class d
    extends b {
        d() {
        }
    }

    private static abstract class b
    implements ProtoFileDescriptorSupplier,
    ProtoServiceDescriptorSupplier {
        b() {
        }

        public Descriptors.FileDescriptor getFileDescriptor() {
            return Scrcpy.a();
        }

        public Descriptors.ServiceDescriptor getServiceDescriptor() {
            return this.getFileDescriptor().findServiceByName("ScrcpyService");
        }
    }

    private static final class a<Req, Resp>
    implements ServerCalls.BidiStreamingMethod<Req, Resp>,
    ServerCalls.ClientStreamingMethod<Req, Resp>,
    ServerCalls.ServerStreamingMethod<Req, Resp>,
    ServerCalls.UnaryMethod<Req, Resp> {
        private final ScrcpyServiceImplBase a;
        private final int b;

        a(ScrcpyServiceImplBase scrcpyServiceImplBase, int n2) {
            this.a = scrcpyServiceImplBase;
            this.b = n2;
        }

        public final void invoke(Req Req, StreamObserver<Resp> streamObserver) {
            switch (this.b) {
                case 0: {
                    this.a.onStart((Scrcpy.Empty)Req, streamObserver);
                    return;
                }
                case 1: {
                    this.a.onEnd((Scrcpy.Empty)Req, streamObserver);
                    return;
                }
                case 2: {
                    this.a.onRequestIDRFrame((Scrcpy.Empty)Req, streamObserver);
                    return;
                }
            }
            throw new AssertionError();
        }

        public final StreamObserver<Req> invoke(StreamObserver<Resp> streamObserver) {
            throw new AssertionError();
        }
    }

    public static final class e
    extends AbstractFutureStub<e> {
        private e(Channel channel, CallOptions callOptions) {
            super(channel, callOptions);
        }

        private static e a(Channel channel, CallOptions callOptions) {
            return new e(channel, callOptions);
        }

        private ListenableFuture<Scrcpy.ReplyEndMessage> a(Scrcpy.Empty empty) {
            return ClientCalls.futureUnaryCall((ClientCall)this.getChannel().newCall(ScrcpyServiceGrpc.b(), this.getCallOptions()), (Object)empty);
        }

        private ListenableFuture<Scrcpy.ReplyEndMessage> b(Scrcpy.Empty empty) {
            return ClientCalls.futureUnaryCall((ClientCall)this.getChannel().newCall(ScrcpyServiceGrpc.c(), this.getCallOptions()), (Object)empty);
        }

        protected final /* synthetic */ AbstractStub build(Channel channel, CallOptions callOptions) {
            return new e(channel, callOptions);
        }

        /* synthetic */ e(Channel channel, CallOptions callOptions, byte by) {
            this(channel, callOptions);
        }
    }

    public static final class c
    extends AbstractBlockingStub<c> {
        private c(Channel channel, CallOptions callOptions) {
            super(channel, callOptions);
        }

        private static c a(Channel channel, CallOptions callOptions) {
            return new c(channel, callOptions);
        }

        public final Iterator<Scrcpy.ReplyMessage> a(Scrcpy.Empty empty) {
            return ClientCalls.blockingServerStreamingCall((Channel)this.getChannel(), ScrcpyServiceGrpc.a(), (CallOptions)this.getCallOptions(), (Object)empty);
        }

        private Scrcpy.ReplyEndMessage c(Scrcpy.Empty empty) {
            return (Scrcpy.ReplyEndMessage)ClientCalls.blockingUnaryCall((Channel)this.getChannel(), ScrcpyServiceGrpc.b(), (CallOptions)this.getCallOptions(), (Object)empty);
        }

        public final Scrcpy.ReplyEndMessage b(Scrcpy.Empty empty) {
            return (Scrcpy.ReplyEndMessage)ClientCalls.blockingUnaryCall((Channel)this.getChannel(), ScrcpyServiceGrpc.c(), (CallOptions)this.getCallOptions(), (Object)empty);
        }

        protected final /* synthetic */ AbstractStub build(Channel channel, CallOptions callOptions) {
            return new c(channel, callOptions);
        }

        /* synthetic */ c(Channel channel, CallOptions callOptions, byte by) {
            this(channel, callOptions);
        }
    }

    public static final class g
    extends AbstractAsyncStub<g> {
        private g(Channel channel, CallOptions callOptions) {
            super(channel, callOptions);
        }

        private static g a(Channel channel, CallOptions callOptions) {
            return new g(channel, callOptions);
        }

        private void a(Scrcpy.Empty empty, StreamObserver<Scrcpy.ReplyMessage> streamObserver) {
            ClientCalls.asyncServerStreamingCall((ClientCall)this.getChannel().newCall(ScrcpyServiceGrpc.a(), this.getCallOptions()), (Object)empty, streamObserver);
        }

        private void b(Scrcpy.Empty empty, StreamObserver<Scrcpy.ReplyEndMessage> streamObserver) {
            ClientCalls.asyncUnaryCall((ClientCall)this.getChannel().newCall(ScrcpyServiceGrpc.b(), this.getCallOptions()), (Object)empty, streamObserver);
        }

        private void c(Scrcpy.Empty empty, StreamObserver<Scrcpy.ReplyEndMessage> streamObserver) {
            ClientCalls.asyncUnaryCall((ClientCall)this.getChannel().newCall(ScrcpyServiceGrpc.c(), this.getCallOptions()), (Object)empty, streamObserver);
        }

        protected final /* synthetic */ AbstractStub build(Channel channel, CallOptions callOptions) {
            return new g(channel, callOptions);
        }

        /* synthetic */ g(Channel channel, CallOptions callOptions, byte by) {
            this(channel, callOptions);
        }
    }

    public static abstract class ScrcpyServiceImplBase
    implements BindableService {
        public void onStart(Scrcpy.Empty empty, StreamObserver<Scrcpy.ReplyMessage> streamObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(ScrcpyServiceGrpc.a(), streamObserver);
        }

        public void onEnd(Scrcpy.Empty empty, StreamObserver<Scrcpy.ReplyEndMessage> streamObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(ScrcpyServiceGrpc.b(), streamObserver);
        }

        public void onRequestIDRFrame(Scrcpy.Empty empty, StreamObserver<Scrcpy.ReplyEndMessage> streamObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(ScrcpyServiceGrpc.c(), streamObserver);
        }

        public final ServerServiceDefinition bindService() {
            return ServerServiceDefinition.builder((ServiceDescriptor)ScrcpyServiceGrpc.d()).addMethod(ScrcpyServiceGrpc.a(), ServerCalls.asyncServerStreamingCall(new a(this, 0))).addMethod(ScrcpyServiceGrpc.b(), ServerCalls.asyncUnaryCall(new a(this, 1))).addMethod(ScrcpyServiceGrpc.c(), ServerCalls.asyncUnaryCall(new a(this, 2))).build();
        }
    }
}

