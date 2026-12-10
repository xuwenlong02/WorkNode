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
 *  io.grpc.stub.AbstractStub$StubFactory
 *  io.grpc.stub.ClientCalls
 *  io.grpc.stub.ServerCalls
 *  io.grpc.stub.ServerCalls$BidiStreamingMethod
 *  io.grpc.stub.ServerCalls$ClientStreamingMethod
 *  io.grpc.stub.ServerCalls$ServerStreamingMethod
 *  io.grpc.stub.ServerCalls$UnaryMethod
 *  io.grpc.stub.StreamObserver
 *  io.grpc.stub.annotations.GrpcGenerated
 *  io.grpc.stub.annotations.RpcMethod
 */
package com.huawei.deveco.insight.ohos.ability.grpc.protocol;

import com.google.common.util.concurrent.ListenableFuture;
import com.google.protobuf.Descriptors;
import com.google.protobuf.Message;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.ProfilerService;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.ProfilerServiceTypes;
import io.grpc.BindableService;
import io.grpc.CallOptions;
import io.grpc.Channel;
import io.grpc.ClientCall;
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
import io.grpc.stub.annotations.GrpcGenerated;
import io.grpc.stub.annotations.RpcMethod;
import java.util.Iterator;

@GrpcGenerated
public final class IProfilerServiceGrpc {
    public static final String SERVICE_NAME = "IProfilerService";
    private static volatile MethodDescriptor<ProfilerServiceTypes.GetCapabilitiesRequest, ProfilerServiceTypes.GetCapabilitiesResponse> getGetCapabilitiesMethod;
    private static volatile MethodDescriptor<ProfilerServiceTypes.CreateSessionRequest, ProfilerServiceTypes.CreateSessionResponse> getCreateSessionMethod;
    private static volatile MethodDescriptor<ProfilerServiceTypes.StartSessionRequest, ProfilerServiceTypes.StartSessionResponse> getStartSessionMethod;
    private static volatile MethodDescriptor<ProfilerServiceTypes.FetchDataRequest, ProfilerServiceTypes.FetchDataResponse> getFetchDataMethod;
    private static volatile MethodDescriptor<ProfilerServiceTypes.StopSessionRequest, ProfilerServiceTypes.StopSessionResponse> getStopSessionMethod;
    private static volatile MethodDescriptor<ProfilerServiceTypes.DestroySessionRequest, ProfilerServiceTypes.DestroySessionResponse> getDestroySessionMethod;
    private static volatile MethodDescriptor<ProfilerServiceTypes.KeepSessionRequest, ProfilerServiceTypes.KeepSessionResponse> getKeepSessionMethod;
    private static volatile MethodDescriptor<ProfilerServiceTypes.SubscribeProfilerEvtRequest, ProfilerServiceTypes.SubscribeProfilerEvtResponse> getSubscribeProfilerEvtMethod;
    private static final int METHODID_GET_CAPABILITIES = 0;
    private static final int METHODID_CREATE_SESSION = 1;
    private static final int METHODID_START_SESSION = 2;
    private static final int METHODID_FETCH_DATA = 3;
    private static final int METHODID_STOP_SESSION = 4;
    private static final int METHODID_DESTROY_SESSION = 5;
    private static final int METHODID_KEEP_SESSION = 6;
    private static final int METHODID_SUBSCRIBE_PROFILER_EVT = 7;
    private static volatile ServiceDescriptor serviceDescriptor;

    private IProfilerServiceGrpc() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="IProfilerService/GetCapabilities", requestType=ProfilerServiceTypes.GetCapabilitiesRequest.class, responseType=ProfilerServiceTypes.GetCapabilitiesResponse.class, methodType=MethodDescriptor.MethodType.UNARY)
    public static MethodDescriptor<ProfilerServiceTypes.GetCapabilitiesRequest, ProfilerServiceTypes.GetCapabilitiesResponse> getGetCapabilitiesMethod() {
        MethodDescriptor getGetCapabilitiesMethod = IProfilerServiceGrpc.getGetCapabilitiesMethod;
        if (getGetCapabilitiesMethod != null) return getGetCapabilitiesMethod;
        Class<IProfilerServiceGrpc> clazz = IProfilerServiceGrpc.class;
        synchronized (IProfilerServiceGrpc.class) {
            getGetCapabilitiesMethod = IProfilerServiceGrpc.getGetCapabilitiesMethod;
            if (getGetCapabilitiesMethod != null) return getGetCapabilitiesMethod;
            IProfilerServiceGrpc.getGetCapabilitiesMethod = getGetCapabilitiesMethod = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.UNARY).setFullMethodName(MethodDescriptor.generateFullMethodName((String)SERVICE_NAME, (String)"GetCapabilities")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.GetCapabilitiesRequest.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.GetCapabilitiesResponse.getDefaultInstance())).setSchemaDescriptor((Object)new IProfilerServiceMethodDescriptorSupplier("GetCapabilities")).build();
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return getGetCapabilitiesMethod;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="IProfilerService/CreateSession", requestType=ProfilerServiceTypes.CreateSessionRequest.class, responseType=ProfilerServiceTypes.CreateSessionResponse.class, methodType=MethodDescriptor.MethodType.UNARY)
    public static MethodDescriptor<ProfilerServiceTypes.CreateSessionRequest, ProfilerServiceTypes.CreateSessionResponse> getCreateSessionMethod() {
        MethodDescriptor getCreateSessionMethod = IProfilerServiceGrpc.getCreateSessionMethod;
        if (getCreateSessionMethod != null) return getCreateSessionMethod;
        Class<IProfilerServiceGrpc> clazz = IProfilerServiceGrpc.class;
        synchronized (IProfilerServiceGrpc.class) {
            getCreateSessionMethod = IProfilerServiceGrpc.getCreateSessionMethod;
            if (getCreateSessionMethod != null) return getCreateSessionMethod;
            IProfilerServiceGrpc.getCreateSessionMethod = getCreateSessionMethod = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.UNARY).setFullMethodName(MethodDescriptor.generateFullMethodName((String)SERVICE_NAME, (String)"CreateSession")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.CreateSessionRequest.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.CreateSessionResponse.getDefaultInstance())).setSchemaDescriptor((Object)new IProfilerServiceMethodDescriptorSupplier("CreateSession")).build();
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return getCreateSessionMethod;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="IProfilerService/StartSession", requestType=ProfilerServiceTypes.StartSessionRequest.class, responseType=ProfilerServiceTypes.StartSessionResponse.class, methodType=MethodDescriptor.MethodType.UNARY)
    public static MethodDescriptor<ProfilerServiceTypes.StartSessionRequest, ProfilerServiceTypes.StartSessionResponse> getStartSessionMethod() {
        MethodDescriptor getStartSessionMethod = IProfilerServiceGrpc.getStartSessionMethod;
        if (getStartSessionMethod != null) return getStartSessionMethod;
        Class<IProfilerServiceGrpc> clazz = IProfilerServiceGrpc.class;
        synchronized (IProfilerServiceGrpc.class) {
            getStartSessionMethod = IProfilerServiceGrpc.getStartSessionMethod;
            if (getStartSessionMethod != null) return getStartSessionMethod;
            IProfilerServiceGrpc.getStartSessionMethod = getStartSessionMethod = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.UNARY).setFullMethodName(MethodDescriptor.generateFullMethodName((String)SERVICE_NAME, (String)"StartSession")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.StartSessionRequest.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.StartSessionResponse.getDefaultInstance())).setSchemaDescriptor((Object)new IProfilerServiceMethodDescriptorSupplier("StartSession")).build();
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return getStartSessionMethod;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="IProfilerService/FetchData", requestType=ProfilerServiceTypes.FetchDataRequest.class, responseType=ProfilerServiceTypes.FetchDataResponse.class, methodType=MethodDescriptor.MethodType.SERVER_STREAMING)
    public static MethodDescriptor<ProfilerServiceTypes.FetchDataRequest, ProfilerServiceTypes.FetchDataResponse> getFetchDataMethod() {
        MethodDescriptor getFetchDataMethod = IProfilerServiceGrpc.getFetchDataMethod;
        if (getFetchDataMethod != null) return getFetchDataMethod;
        Class<IProfilerServiceGrpc> clazz = IProfilerServiceGrpc.class;
        synchronized (IProfilerServiceGrpc.class) {
            getFetchDataMethod = IProfilerServiceGrpc.getFetchDataMethod;
            if (getFetchDataMethod != null) return getFetchDataMethod;
            IProfilerServiceGrpc.getFetchDataMethod = getFetchDataMethod = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.SERVER_STREAMING).setFullMethodName(MethodDescriptor.generateFullMethodName((String)SERVICE_NAME, (String)"FetchData")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.FetchDataRequest.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.FetchDataResponse.getDefaultInstance())).setSchemaDescriptor((Object)new IProfilerServiceMethodDescriptorSupplier("FetchData")).build();
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return getFetchDataMethod;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="IProfilerService/StopSession", requestType=ProfilerServiceTypes.StopSessionRequest.class, responseType=ProfilerServiceTypes.StopSessionResponse.class, methodType=MethodDescriptor.MethodType.UNARY)
    public static MethodDescriptor<ProfilerServiceTypes.StopSessionRequest, ProfilerServiceTypes.StopSessionResponse> getStopSessionMethod() {
        MethodDescriptor getStopSessionMethod = IProfilerServiceGrpc.getStopSessionMethod;
        if (getStopSessionMethod != null) return getStopSessionMethod;
        Class<IProfilerServiceGrpc> clazz = IProfilerServiceGrpc.class;
        synchronized (IProfilerServiceGrpc.class) {
            getStopSessionMethod = IProfilerServiceGrpc.getStopSessionMethod;
            if (getStopSessionMethod != null) return getStopSessionMethod;
            IProfilerServiceGrpc.getStopSessionMethod = getStopSessionMethod = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.UNARY).setFullMethodName(MethodDescriptor.generateFullMethodName((String)SERVICE_NAME, (String)"StopSession")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.StopSessionRequest.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.StopSessionResponse.getDefaultInstance())).setSchemaDescriptor((Object)new IProfilerServiceMethodDescriptorSupplier("StopSession")).build();
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return getStopSessionMethod;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="IProfilerService/DestroySession", requestType=ProfilerServiceTypes.DestroySessionRequest.class, responseType=ProfilerServiceTypes.DestroySessionResponse.class, methodType=MethodDescriptor.MethodType.UNARY)
    public static MethodDescriptor<ProfilerServiceTypes.DestroySessionRequest, ProfilerServiceTypes.DestroySessionResponse> getDestroySessionMethod() {
        MethodDescriptor getDestroySessionMethod = IProfilerServiceGrpc.getDestroySessionMethod;
        if (getDestroySessionMethod != null) return getDestroySessionMethod;
        Class<IProfilerServiceGrpc> clazz = IProfilerServiceGrpc.class;
        synchronized (IProfilerServiceGrpc.class) {
            getDestroySessionMethod = IProfilerServiceGrpc.getDestroySessionMethod;
            if (getDestroySessionMethod != null) return getDestroySessionMethod;
            IProfilerServiceGrpc.getDestroySessionMethod = getDestroySessionMethod = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.UNARY).setFullMethodName(MethodDescriptor.generateFullMethodName((String)SERVICE_NAME, (String)"DestroySession")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.DestroySessionRequest.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.DestroySessionResponse.getDefaultInstance())).setSchemaDescriptor((Object)new IProfilerServiceMethodDescriptorSupplier("DestroySession")).build();
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return getDestroySessionMethod;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="IProfilerService/KeepSession", requestType=ProfilerServiceTypes.KeepSessionRequest.class, responseType=ProfilerServiceTypes.KeepSessionResponse.class, methodType=MethodDescriptor.MethodType.UNARY)
    public static MethodDescriptor<ProfilerServiceTypes.KeepSessionRequest, ProfilerServiceTypes.KeepSessionResponse> getKeepSessionMethod() {
        MethodDescriptor getKeepSessionMethod = IProfilerServiceGrpc.getKeepSessionMethod;
        if (getKeepSessionMethod != null) return getKeepSessionMethod;
        Class<IProfilerServiceGrpc> clazz = IProfilerServiceGrpc.class;
        synchronized (IProfilerServiceGrpc.class) {
            getKeepSessionMethod = IProfilerServiceGrpc.getKeepSessionMethod;
            if (getKeepSessionMethod != null) return getKeepSessionMethod;
            IProfilerServiceGrpc.getKeepSessionMethod = getKeepSessionMethod = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.UNARY).setFullMethodName(MethodDescriptor.generateFullMethodName((String)SERVICE_NAME, (String)"KeepSession")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.KeepSessionRequest.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.KeepSessionResponse.getDefaultInstance())).setSchemaDescriptor((Object)new IProfilerServiceMethodDescriptorSupplier("KeepSession")).build();
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return getKeepSessionMethod;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @RpcMethod(fullMethodName="IProfilerService/SubscribeProfilerEvt", requestType=ProfilerServiceTypes.SubscribeProfilerEvtRequest.class, responseType=ProfilerServiceTypes.SubscribeProfilerEvtResponse.class, methodType=MethodDescriptor.MethodType.SERVER_STREAMING)
    public static MethodDescriptor<ProfilerServiceTypes.SubscribeProfilerEvtRequest, ProfilerServiceTypes.SubscribeProfilerEvtResponse> getSubscribeProfilerEvtMethod() {
        MethodDescriptor getSubscribeProfilerEvtMethod = IProfilerServiceGrpc.getSubscribeProfilerEvtMethod;
        if (getSubscribeProfilerEvtMethod != null) return getSubscribeProfilerEvtMethod;
        Class<IProfilerServiceGrpc> clazz = IProfilerServiceGrpc.class;
        synchronized (IProfilerServiceGrpc.class) {
            getSubscribeProfilerEvtMethod = IProfilerServiceGrpc.getSubscribeProfilerEvtMethod;
            if (getSubscribeProfilerEvtMethod != null) return getSubscribeProfilerEvtMethod;
            IProfilerServiceGrpc.getSubscribeProfilerEvtMethod = getSubscribeProfilerEvtMethod = MethodDescriptor.newBuilder().setType(MethodDescriptor.MethodType.SERVER_STREAMING).setFullMethodName(MethodDescriptor.generateFullMethodName((String)SERVICE_NAME, (String)"SubscribeProfilerEvt")).setSampledToLocalTracing(true).setRequestMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.SubscribeProfilerEvtRequest.getDefaultInstance())).setResponseMarshaller(ProtoUtils.marshaller((Message)ProfilerServiceTypes.SubscribeProfilerEvtResponse.getDefaultInstance())).setSchemaDescriptor((Object)new IProfilerServiceMethodDescriptorSupplier("SubscribeProfilerEvt")).build();
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return getSubscribeProfilerEvtMethod;
        }
    }

    public static IProfilerServiceStub newStub(Channel channel) {
        AbstractStub.StubFactory<IProfilerServiceStub> factory = new AbstractStub.StubFactory<IProfilerServiceStub>(){

            public IProfilerServiceStub newStub(Channel channel, CallOptions callOptions) {
                return new IProfilerServiceStub(channel, callOptions);
            }
        };
        return (IProfilerServiceStub)IProfilerServiceStub.newStub((AbstractStub.StubFactory)factory, (Channel)channel);
    }

    public static IProfilerServiceBlockingStub newBlockingStub(Channel channel) {
        AbstractStub.StubFactory<IProfilerServiceBlockingStub> factory = new AbstractStub.StubFactory<IProfilerServiceBlockingStub>(){

            public IProfilerServiceBlockingStub newStub(Channel channel, CallOptions callOptions) {
                return new IProfilerServiceBlockingStub(channel, callOptions);
            }
        };
        return (IProfilerServiceBlockingStub)IProfilerServiceBlockingStub.newStub((AbstractStub.StubFactory)factory, (Channel)channel);
    }

    public static IProfilerServiceFutureStub newFutureStub(Channel channel) {
        AbstractStub.StubFactory<IProfilerServiceFutureStub> factory = new AbstractStub.StubFactory<IProfilerServiceFutureStub>(){

            public IProfilerServiceFutureStub newStub(Channel channel, CallOptions callOptions) {
                return new IProfilerServiceFutureStub(channel, callOptions);
            }
        };
        return (IProfilerServiceFutureStub)IProfilerServiceFutureStub.newStub((AbstractStub.StubFactory)factory, (Channel)channel);
    }

    public static final ServerServiceDefinition bindService(AsyncService service) {
        return ServerServiceDefinition.builder((ServiceDescriptor)IProfilerServiceGrpc.getServiceDescriptor()).addMethod(IProfilerServiceGrpc.getGetCapabilitiesMethod(), ServerCalls.asyncUnaryCall(new MethodHandlers(service, 0))).addMethod(IProfilerServiceGrpc.getCreateSessionMethod(), ServerCalls.asyncUnaryCall(new MethodHandlers(service, 1))).addMethod(IProfilerServiceGrpc.getStartSessionMethod(), ServerCalls.asyncUnaryCall(new MethodHandlers(service, 2))).addMethod(IProfilerServiceGrpc.getFetchDataMethod(), ServerCalls.asyncServerStreamingCall(new MethodHandlers(service, 3))).addMethod(IProfilerServiceGrpc.getStopSessionMethod(), ServerCalls.asyncUnaryCall(new MethodHandlers(service, 4))).addMethod(IProfilerServiceGrpc.getDestroySessionMethod(), ServerCalls.asyncUnaryCall(new MethodHandlers(service, 5))).addMethod(IProfilerServiceGrpc.getKeepSessionMethod(), ServerCalls.asyncUnaryCall(new MethodHandlers(service, 6))).addMethod(IProfilerServiceGrpc.getSubscribeProfilerEvtMethod(), ServerCalls.asyncServerStreamingCall(new MethodHandlers(service, 7))).build();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static ServiceDescriptor getServiceDescriptor() {
        ServiceDescriptor result = serviceDescriptor;
        if (result != null) return result;
        Class<IProfilerServiceGrpc> clazz = IProfilerServiceGrpc.class;
        synchronized (IProfilerServiceGrpc.class) {
            result = serviceDescriptor;
            if (result != null) return result;
            serviceDescriptor = result = ServiceDescriptor.newBuilder((String)SERVICE_NAME).setSchemaDescriptor((Object)new IProfilerServiceFileDescriptorSupplier()).addMethod(IProfilerServiceGrpc.getGetCapabilitiesMethod()).addMethod(IProfilerServiceGrpc.getCreateSessionMethod()).addMethod(IProfilerServiceGrpc.getStartSessionMethod()).addMethod(IProfilerServiceGrpc.getFetchDataMethod()).addMethod(IProfilerServiceGrpc.getStopSessionMethod()).addMethod(IProfilerServiceGrpc.getDestroySessionMethod()).addMethod(IProfilerServiceGrpc.getKeepSessionMethod()).addMethod(IProfilerServiceGrpc.getSubscribeProfilerEvtMethod()).build();
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return result;
        }
    }

    private static final class IProfilerServiceMethodDescriptorSupplier
    extends IProfilerServiceBaseDescriptorSupplier
    implements ProtoMethodDescriptorSupplier {
        private final String methodName;

        IProfilerServiceMethodDescriptorSupplier(String methodName) {
            this.methodName = methodName;
        }

        public Descriptors.MethodDescriptor getMethodDescriptor() {
            return this.getServiceDescriptor().findMethodByName(this.methodName);
        }
    }

    public static final class IProfilerServiceStub
    extends AbstractAsyncStub<IProfilerServiceStub> {
        private IProfilerServiceStub(Channel channel, CallOptions callOptions) {
            super(channel, callOptions);
        }

        protected IProfilerServiceStub build(Channel channel, CallOptions callOptions) {
            return new IProfilerServiceStub(channel, callOptions);
        }

        public void getCapabilities(ProfilerServiceTypes.GetCapabilitiesRequest request, StreamObserver<ProfilerServiceTypes.GetCapabilitiesResponse> responseObserver) {
            ClientCalls.asyncUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getGetCapabilitiesMethod(), this.getCallOptions()), (Object)request, responseObserver);
        }

        public void createSession(ProfilerServiceTypes.CreateSessionRequest request, StreamObserver<ProfilerServiceTypes.CreateSessionResponse> responseObserver) {
            ClientCalls.asyncUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getCreateSessionMethod(), this.getCallOptions()), (Object)request, responseObserver);
        }

        public void startSession(ProfilerServiceTypes.StartSessionRequest request, StreamObserver<ProfilerServiceTypes.StartSessionResponse> responseObserver) {
            ClientCalls.asyncUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getStartSessionMethod(), this.getCallOptions()), (Object)request, responseObserver);
        }

        public void fetchData(ProfilerServiceTypes.FetchDataRequest request, StreamObserver<ProfilerServiceTypes.FetchDataResponse> responseObserver) {
            ClientCalls.asyncServerStreamingCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getFetchDataMethod(), this.getCallOptions()), (Object)request, responseObserver);
        }

        public void stopSession(ProfilerServiceTypes.StopSessionRequest request, StreamObserver<ProfilerServiceTypes.StopSessionResponse> responseObserver) {
            ClientCalls.asyncUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getStopSessionMethod(), this.getCallOptions()), (Object)request, responseObserver);
        }

        public void destroySession(ProfilerServiceTypes.DestroySessionRequest request, StreamObserver<ProfilerServiceTypes.DestroySessionResponse> responseObserver) {
            ClientCalls.asyncUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getDestroySessionMethod(), this.getCallOptions()), (Object)request, responseObserver);
        }

        public void keepSession(ProfilerServiceTypes.KeepSessionRequest request, StreamObserver<ProfilerServiceTypes.KeepSessionResponse> responseObserver) {
            ClientCalls.asyncUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getKeepSessionMethod(), this.getCallOptions()), (Object)request, responseObserver);
        }

        public void subscribeProfilerEvt(ProfilerServiceTypes.SubscribeProfilerEvtRequest request, StreamObserver<ProfilerServiceTypes.SubscribeProfilerEvtResponse> responseObserver) {
            ClientCalls.asyncServerStreamingCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getSubscribeProfilerEvtMethod(), this.getCallOptions()), (Object)request, responseObserver);
        }
    }

    public static final class IProfilerServiceBlockingStub
    extends AbstractBlockingStub<IProfilerServiceBlockingStub> {
        private IProfilerServiceBlockingStub(Channel channel, CallOptions callOptions) {
            super(channel, callOptions);
        }

        protected IProfilerServiceBlockingStub build(Channel channel, CallOptions callOptions) {
            return new IProfilerServiceBlockingStub(channel, callOptions);
        }

        public ProfilerServiceTypes.GetCapabilitiesResponse getCapabilities(ProfilerServiceTypes.GetCapabilitiesRequest request) {
            return (ProfilerServiceTypes.GetCapabilitiesResponse)ClientCalls.blockingUnaryCall((Channel)this.getChannel(), IProfilerServiceGrpc.getGetCapabilitiesMethod(), (CallOptions)this.getCallOptions(), (Object)request);
        }

        public ProfilerServiceTypes.CreateSessionResponse createSession(ProfilerServiceTypes.CreateSessionRequest request) {
            return (ProfilerServiceTypes.CreateSessionResponse)ClientCalls.blockingUnaryCall((Channel)this.getChannel(), IProfilerServiceGrpc.getCreateSessionMethod(), (CallOptions)this.getCallOptions(), (Object)request);
        }

        public ProfilerServiceTypes.StartSessionResponse startSession(ProfilerServiceTypes.StartSessionRequest request) {
            return (ProfilerServiceTypes.StartSessionResponse)ClientCalls.blockingUnaryCall((Channel)this.getChannel(), IProfilerServiceGrpc.getStartSessionMethod(), (CallOptions)this.getCallOptions(), (Object)request);
        }

        public Iterator<ProfilerServiceTypes.FetchDataResponse> fetchData(ProfilerServiceTypes.FetchDataRequest request) {
            return ClientCalls.blockingServerStreamingCall((Channel)this.getChannel(), IProfilerServiceGrpc.getFetchDataMethod(), (CallOptions)this.getCallOptions(), (Object)request);
        }

        public ProfilerServiceTypes.StopSessionResponse stopSession(ProfilerServiceTypes.StopSessionRequest request) {
            return (ProfilerServiceTypes.StopSessionResponse)ClientCalls.blockingUnaryCall((Channel)this.getChannel(), IProfilerServiceGrpc.getStopSessionMethod(), (CallOptions)this.getCallOptions(), (Object)request);
        }

        public ProfilerServiceTypes.DestroySessionResponse destroySession(ProfilerServiceTypes.DestroySessionRequest request) {
            return (ProfilerServiceTypes.DestroySessionResponse)ClientCalls.blockingUnaryCall((Channel)this.getChannel(), IProfilerServiceGrpc.getDestroySessionMethod(), (CallOptions)this.getCallOptions(), (Object)request);
        }

        public ProfilerServiceTypes.KeepSessionResponse keepSession(ProfilerServiceTypes.KeepSessionRequest request) {
            return (ProfilerServiceTypes.KeepSessionResponse)ClientCalls.blockingUnaryCall((Channel)this.getChannel(), IProfilerServiceGrpc.getKeepSessionMethod(), (CallOptions)this.getCallOptions(), (Object)request);
        }

        public Iterator<ProfilerServiceTypes.SubscribeProfilerEvtResponse> subscribeProfilerEvt(ProfilerServiceTypes.SubscribeProfilerEvtRequest request) {
            return ClientCalls.blockingServerStreamingCall((Channel)this.getChannel(), IProfilerServiceGrpc.getSubscribeProfilerEvtMethod(), (CallOptions)this.getCallOptions(), (Object)request);
        }
    }

    public static final class IProfilerServiceFutureStub
    extends AbstractFutureStub<IProfilerServiceFutureStub> {
        private IProfilerServiceFutureStub(Channel channel, CallOptions callOptions) {
            super(channel, callOptions);
        }

        protected IProfilerServiceFutureStub build(Channel channel, CallOptions callOptions) {
            return new IProfilerServiceFutureStub(channel, callOptions);
        }

        public ListenableFuture<ProfilerServiceTypes.GetCapabilitiesResponse> getCapabilities(ProfilerServiceTypes.GetCapabilitiesRequest request) {
            return ClientCalls.futureUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getGetCapabilitiesMethod(), this.getCallOptions()), (Object)request);
        }

        public ListenableFuture<ProfilerServiceTypes.CreateSessionResponse> createSession(ProfilerServiceTypes.CreateSessionRequest request) {
            return ClientCalls.futureUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getCreateSessionMethod(), this.getCallOptions()), (Object)request);
        }

        public ListenableFuture<ProfilerServiceTypes.StartSessionResponse> startSession(ProfilerServiceTypes.StartSessionRequest request) {
            return ClientCalls.futureUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getStartSessionMethod(), this.getCallOptions()), (Object)request);
        }

        public ListenableFuture<ProfilerServiceTypes.StopSessionResponse> stopSession(ProfilerServiceTypes.StopSessionRequest request) {
            return ClientCalls.futureUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getStopSessionMethod(), this.getCallOptions()), (Object)request);
        }

        public ListenableFuture<ProfilerServiceTypes.DestroySessionResponse> destroySession(ProfilerServiceTypes.DestroySessionRequest request) {
            return ClientCalls.futureUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getDestroySessionMethod(), this.getCallOptions()), (Object)request);
        }

        public ListenableFuture<ProfilerServiceTypes.KeepSessionResponse> keepSession(ProfilerServiceTypes.KeepSessionRequest request) {
            return ClientCalls.futureUnaryCall((ClientCall)this.getChannel().newCall(IProfilerServiceGrpc.getKeepSessionMethod(), this.getCallOptions()), (Object)request);
        }
    }

    private static final class MethodHandlers<Req, Resp>
    implements ServerCalls.UnaryMethod<Req, Resp>,
    ServerCalls.ServerStreamingMethod<Req, Resp>,
    ServerCalls.ClientStreamingMethod<Req, Resp>,
    ServerCalls.BidiStreamingMethod<Req, Resp> {
        private final AsyncService serviceImpl;
        private final int methodId;

        MethodHandlers(AsyncService serviceImpl, int methodId) {
            this.serviceImpl = serviceImpl;
            this.methodId = methodId;
        }

        public void invoke(Req request, StreamObserver<Resp> responseObserver) {
            switch (this.methodId) {
                case 0: {
                    this.serviceImpl.getCapabilities((ProfilerServiceTypes.GetCapabilitiesRequest)request, responseObserver);
                    break;
                }
                case 1: {
                    this.serviceImpl.createSession((ProfilerServiceTypes.CreateSessionRequest)request, responseObserver);
                    break;
                }
                case 2: {
                    this.serviceImpl.startSession((ProfilerServiceTypes.StartSessionRequest)request, responseObserver);
                    break;
                }
                case 3: {
                    this.serviceImpl.fetchData((ProfilerServiceTypes.FetchDataRequest)request, responseObserver);
                    break;
                }
                case 4: {
                    this.serviceImpl.stopSession((ProfilerServiceTypes.StopSessionRequest)request, responseObserver);
                    break;
                }
                case 5: {
                    this.serviceImpl.destroySession((ProfilerServiceTypes.DestroySessionRequest)request, responseObserver);
                    break;
                }
                case 6: {
                    this.serviceImpl.keepSession((ProfilerServiceTypes.KeepSessionRequest)request, responseObserver);
                    break;
                }
                case 7: {
                    this.serviceImpl.subscribeProfilerEvt((ProfilerServiceTypes.SubscribeProfilerEvtRequest)request, responseObserver);
                    break;
                }
                default: {
                    throw new AssertionError();
                }
            }
        }

        public StreamObserver<Req> invoke(StreamObserver<Resp> responseObserver) {
            switch (this.methodId) {
                default: 
            }
            throw new AssertionError();
        }
    }

    public static interface AsyncService {
        default public void getCapabilities(ProfilerServiceTypes.GetCapabilitiesRequest request, StreamObserver<ProfilerServiceTypes.GetCapabilitiesResponse> responseObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(IProfilerServiceGrpc.getGetCapabilitiesMethod(), responseObserver);
        }

        default public void createSession(ProfilerServiceTypes.CreateSessionRequest request, StreamObserver<ProfilerServiceTypes.CreateSessionResponse> responseObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(IProfilerServiceGrpc.getCreateSessionMethod(), responseObserver);
        }

        default public void startSession(ProfilerServiceTypes.StartSessionRequest request, StreamObserver<ProfilerServiceTypes.StartSessionResponse> responseObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(IProfilerServiceGrpc.getStartSessionMethod(), responseObserver);
        }

        default public void fetchData(ProfilerServiceTypes.FetchDataRequest request, StreamObserver<ProfilerServiceTypes.FetchDataResponse> responseObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(IProfilerServiceGrpc.getFetchDataMethod(), responseObserver);
        }

        default public void stopSession(ProfilerServiceTypes.StopSessionRequest request, StreamObserver<ProfilerServiceTypes.StopSessionResponse> responseObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(IProfilerServiceGrpc.getStopSessionMethod(), responseObserver);
        }

        default public void destroySession(ProfilerServiceTypes.DestroySessionRequest request, StreamObserver<ProfilerServiceTypes.DestroySessionResponse> responseObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(IProfilerServiceGrpc.getDestroySessionMethod(), responseObserver);
        }

        default public void keepSession(ProfilerServiceTypes.KeepSessionRequest request, StreamObserver<ProfilerServiceTypes.KeepSessionResponse> responseObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(IProfilerServiceGrpc.getKeepSessionMethod(), responseObserver);
        }

        default public void subscribeProfilerEvt(ProfilerServiceTypes.SubscribeProfilerEvtRequest request, StreamObserver<ProfilerServiceTypes.SubscribeProfilerEvtResponse> responseObserver) {
            ServerCalls.asyncUnimplementedUnaryCall(IProfilerServiceGrpc.getSubscribeProfilerEvtMethod(), responseObserver);
        }
    }

    private static final class IProfilerServiceFileDescriptorSupplier
    extends IProfilerServiceBaseDescriptorSupplier {
        IProfilerServiceFileDescriptorSupplier() {
        }
    }

    private static abstract class IProfilerServiceBaseDescriptorSupplier
    implements ProtoFileDescriptorSupplier,
    ProtoServiceDescriptorSupplier {
        IProfilerServiceBaseDescriptorSupplier() {
        }

        public Descriptors.FileDescriptor getFileDescriptor() {
            return ProfilerService.getDescriptor();
        }

        public Descriptors.ServiceDescriptor getServiceDescriptor() {
            return this.getFileDescriptor().findServiceByName(IProfilerServiceGrpc.SERVICE_NAME);
        }
    }

    public static abstract class IProfilerServiceImplBase
    implements BindableService,
    AsyncService {
        public final ServerServiceDefinition bindService() {
            return IProfilerServiceGrpc.bindService(this);
        }
    }
}

