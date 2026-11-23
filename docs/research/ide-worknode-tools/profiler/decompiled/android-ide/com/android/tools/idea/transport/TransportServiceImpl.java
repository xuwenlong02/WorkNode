/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.tools.datastore.DataStoreService
 *  com.android.tools.datastore.LogService
 *  com.android.tools.idea.io.grpc.ManagedChannel
 *  com.android.tools.idea.io.grpc.inprocess.InProcessChannelBuilder
 *  com.android.tools.profiler.proto.Common$Stream
 *  com.android.tools.profiler.proto.Common$Stream$Type
 *  com.google.common.annotations.VisibleForTesting
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.util.messages.MessageBus
 *  kotlin.Metadata
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.idea.transport;

import com.android.tools.datastore.DataStoreService;
import com.android.tools.datastore.LogService;
import com.android.tools.idea.diagnostics.crash.exception.NoPiiException;
import com.android.tools.idea.io.grpc.ManagedChannel;
import com.android.tools.idea.io.grpc.inprocess.InProcessChannelBuilder;
import com.android.tools.idea.transport.EventStreamServer;
import com.android.tools.idea.transport.IntellijLogService;
import com.android.tools.idea.transport.TransportDeviceManager;
import com.android.tools.idea.transport.TransportService;
import com.android.tools.profiler.proto.Common;
import com.google.common.annotations.VisibleForTesting;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.util.messages.MessageBus;
import java.io.File;
import java.nio.file.Paths;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import kotlin.Metadata;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000T\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010%\n\u0002\u0010\t\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\u0018\u0000  2\u00020\u0001:\u0001 B\t\b\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\b\u0010\u0017\u001a\u00020\u0018H\u0016J\u0018\u0010\u0019\u001a\u00020\u001a2\u0006\u0010\u001b\u001a\u00020\u001c2\u0006\u0010\u001d\u001a\u00020\rH\u0016J\u0010\u0010\u001e\u001a\u00020\u00182\u0006\u0010\u001f\u001a\u00020\fH\u0016R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\b\u001a\u00020\tX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010\n\u001a\u000e\u0012\u0004\u0012\u00020\f\u0012\u0004\u0012\u00020\r0\u000bX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u000e\u001a\u00020\u000fX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\u0011R\u0019\u0010\u0012\u001a\u00070\u0013\u00a2\u0006\u0002\b\u0014X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0015\u0010\u0016\u00a8\u0006!"}, d2={"Lcom/android/tools/idea/transport/TransportServiceImpl;", "Lcom/android/tools/idea/transport/TransportService;", "<init>", "()V", "dataStoreService", "Lcom/android/tools/datastore/DataStoreService;", "deviceManager", "Lcom/android/tools/idea/transport/TransportDeviceManager;", "customStreamId", "Ljava/util/concurrent/atomic/AtomicInteger;", "streamIdToServerMap", "", "", "Lcom/android/tools/idea/transport/EventStreamServer;", "logService", "Lcom/android/tools/idea/transport/IntellijLogService;", "getLogService", "()Lcom/android/tools/idea/transport/IntellijLogService;", "messageBus", "Lcom/intellij/util/messages/MessageBus;", "Lorg/jetbrains/annotations/NotNull;", "getMessageBus", "()Lcom/intellij/util/messages/MessageBus;", "dispose", "", "registerStreamServer", "Lcom/android/tools/profiler/proto/Common$Stream;", "streamType", "Lcom/android/tools/profiler/proto/Common$Stream$Type;", "streamServer", "unregisterStreamServer", "streamId", "Companion", "intellij.android.transport"})
@SourceDebugExtension(value={"SMAP\nTransportServiceImpl.kt\nKotlin\n*S Kotlin\n*F\n+ 1 TransportServiceImpl.kt\ncom/android/tools/idea/transport/TransportServiceImpl\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,83:1\n1915#2,2:84\n*S KotlinDebug\n*F\n+ 1 TransportServiceImpl.kt\ncom/android/tools/idea/transport/TransportServiceImpl\n*L\n45#1:84,2\n*E\n"})
public final class TransportServiceImpl
implements TransportService {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final DataStoreService dataStoreService;
    @NotNull
    private final TransportDeviceManager deviceManager;
    @NotNull
    private final AtomicInteger customStreamId = new AtomicInteger();
    @NotNull
    private final Map<Long, EventStreamServer> streamIdToServerMap = new HashMap();
    @NotNull
    private final IntellijLogService logService = new IntellijLogService();
    @NotNull
    private final MessageBus messageBus;
    @NotNull
    private static final Logger logger;

    @VisibleForTesting
    public TransportServiceImpl() {
        MessageBus messageBus = ApplicationManager.getApplication().getMessageBus();
        Intrinsics.checkNotNullExpressionValue((Object)messageBus, (String)"getMessageBus(...)");
        this.messageBus = messageBus;
        String[] stringArray = new String[]{".android"};
        String datastoreDirectory = Paths.get(PathManager.getSystemPath(), stringArray) + File.separator;
        this.dataStoreService = new DataStoreService(TransportService.Companion.getChannelName(), datastoreDirectory, TransportServiceImpl::_init_$lambda$0, (LogService)this.getLogService());
        this.dataStoreService.setNoPiiExceptionHandler(TransportServiceImpl::_init_$lambda$1);
        this.deviceManager = new TransportDeviceManager(this.dataStoreService, this.getMessageBus(), this);
    }

    @Override
    @NotNull
    public IntellijLogService getLogService() {
        return this.logService;
    }

    @Override
    @NotNull
    public MessageBus getMessageBus() {
        return this.messageBus;
    }

    public void dispose() {
        Iterable $this$forEach$iv = this.streamIdToServerMap.values();
        boolean $i$f$forEach = false;
        for (Object element$iv : $this$forEach$iv) {
            EventStreamServer p0 = (EventStreamServer)element$iv;
            boolean bl = false;
            p0.stop();
        }
        this.streamIdToServerMap.clear();
        this.dataStoreService.shutdown();
    }

    @Override
    @NotNull
    public Common.Stream registerStreamServer(@NotNull Common.Stream.Type streamType, @NotNull EventStreamServer streamServer) {
        Intrinsics.checkNotNullParameter((Object)streamType, (String)"streamType");
        Intrinsics.checkNotNullParameter((Object)streamServer, (String)"streamServer");
        Common.Stream stream = Common.Stream.newBuilder().setStreamId((long)this.customStreamId.incrementAndGet()).setType(streamType).build();
        ManagedChannel channel = ((InProcessChannelBuilder)InProcessChannelBuilder.forName((String)streamServer.getServerName()).usePlaintext().directExecutor()).build();
        this.dataStoreService.connect(stream, channel);
        this.streamIdToServerMap.put(stream.getStreamId(), streamServer);
        Intrinsics.checkNotNull((Object)stream);
        return stream;
    }

    @Override
    public void unregisterStreamServer(long streamId) {
        block0: {
            EventStreamServer eventStreamServer = this.streamIdToServerMap.get(streamId);
            if (eventStreamServer == null) break block0;
            EventStreamServer it = eventStreamServer;
            boolean bl = false;
            it.stop();
            this.dataStoreService.disconnect(streamId);
            this.streamIdToServerMap.remove(streamId);
        }
    }

    private static final void _init_$lambda$0(Runnable runnable2) {
        ApplicationManager.getApplication().executeOnPooledThread(runnable2);
    }

    private static final void _init_$lambda$1(Throwable t) {
        logger.error((Throwable)new NoPiiException(t));
    }

    static {
        Logger logger = Logger.getInstance(TransportServiceImpl.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        TransportServiceImpl.logger = logger;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u0013\u0010\u0004\u001a\u00070\u0005\u00a2\u0006\u0002\b\u0006X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0007"}, d2={"Lcom/android/tools/idea/transport/TransportServiceImpl$Companion;", "", "<init>", "()V", "logger", "Lcom/intellij/openapi/diagnostic/Logger;", "Lorg/jetbrains/annotations/NotNull;", "intellij.android.transport"})
    public static final class Companion {
        private Companion() {
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}

