/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.SdkConstants
 *  com.android.adblib.AdbDeviceServices
 *  com.android.adblib.AdbDeviceServicesKt
 *  com.android.adblib.AdbHostServices
 *  com.android.adblib.AdbHostServicesKt
 *  com.android.adblib.AdbSession
 *  com.android.adblib.DeviceSelector
 *  com.android.adblib.RemoteFileMode
 *  com.android.adblib.ShellCommandOutputElement
 *  com.android.adblib.ShellCommandOutputElement$ExitCode
 *  com.android.adblib.ShellCommandOutputElement$StderrLine
 *  com.android.adblib.ShellCommandOutputElement$StdoutLine
 *  com.android.adblib.SocketSpec
 *  com.android.sdklib.deviceprovisioner.DeviceType
 *  com.android.tools.analytics.UsageTracker
 *  com.android.tools.idea.concurrency.CoroutineUtilsKt
 *  com.android.tools.idea.flags.StudioFlags
 *  com.android.tools.idea.util.StudioPathManager
 *  com.google.wireless.android.sdk.stats.AndroidStudioEvent
 *  com.google.wireless.android.sdk.stats.AndroidStudioEvent$Builder
 *  com.google.wireless.android.sdk.stats.AndroidStudioEvent$EventKind
 *  com.google.wireless.android.sdk.stats.DeviceMirroringAbnormalAgentTermination
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.PluginPathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.module.Module
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.project.ProjectUtil
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.util.text.Strings
 *  com.intellij.util.containers.ContainerUtil
 *  it.unimi.dsi.fastutil.ints.Int2ObjectOpenHashMap
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.Pair
 *  kotlin.ResultKt
 *  kotlin.TuplesKt
 *  kotlin.Unit
 *  kotlin.collections.ArrayDeque
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.Boxing
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.enums.EnumEntries
 *  kotlin.enums.EnumEntriesKt
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.Ref$ObjectRef
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CompletableDeferred
 *  kotlinx.coroutines.CompletableDeferredKt
 *  kotlinx.coroutines.CoroutineDispatcher
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.CoroutineScopeKt
 *  kotlinx.coroutines.Deferred
 *  kotlinx.coroutines.Dispatchers
 *  kotlinx.coroutines.TimeoutCancellationException
 *  kotlinx.coroutines.TimeoutKt
 *  kotlinx.coroutines.flow.FlowCollector
 *  org.jetbrains.android.facet.AndroidFacet
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.tools.idea.streaming.device;

import com.android.SdkConstants;
import com.android.adblib.AdbDeviceServices;
import com.android.adblib.AdbDeviceServicesKt;
import com.android.adblib.AdbHostServices;
import com.android.adblib.AdbHostServicesKt;
import com.android.adblib.AdbSession;
import com.android.adblib.DeviceSelector;
import com.android.adblib.RemoteFileMode;
import com.android.adblib.ShellCommandOutputElement;
import com.android.adblib.SocketSpec;
import com.android.sdklib.deviceprovisioner.DeviceType;
import com.android.tools.analytics.UsageTracker;
import com.android.tools.idea.concurrency.CoroutineUtilsKt;
import com.android.tools.idea.diagnostics.crash.StudioCrashReporter;
import com.android.tools.idea.diagnostics.report.GenericReport;
import com.android.tools.idea.flags.StudioFlags;
import com.android.tools.idea.streaming.DeviceMirroringSettings;
import com.android.tools.idea.streaming.core.StreamingConstants;
import com.android.tools.idea.streaming.core.StreamingUtilsKt;
import com.android.tools.idea.streaming.device.AgentLogSaver;
import com.android.tools.idea.streaming.device.AudioDecoder;
import com.android.tools.idea.streaming.device.BitRateManager;
import com.android.tools.idea.streaming.device.DeviceClient;
import com.android.tools.idea.streaming.device.DeviceClientKt;
import com.android.tools.idea.streaming.device.DeviceConfiguration;
import com.android.tools.idea.streaming.device.DeviceController;
import com.android.tools.idea.streaming.device.DeviceStreamingSessionTracker;
import com.android.tools.idea.streaming.device.SetMaxVideoResolutionMessage;
import com.android.tools.idea.streaming.device.StartAudioStreamMessage;
import com.android.tools.idea.streaming.device.StartVideoStreamMessage;
import com.android.tools.idea.streaming.device.StopAudioStreamMessage;
import com.android.tools.idea.streaming.device.StopVideoStreamMessage;
import com.android.tools.idea.streaming.device.SuspendingCloseable;
import com.android.tools.idea.streaming.device.SuspendingServerSocketChannel;
import com.android.tools.idea.streaming.device.SuspendingSocketChannel;
import com.android.tools.idea.streaming.device.VideoDecoder;
import com.android.tools.idea.util.StudioPathManager;
import com.google.wireless.android.sdk.stats.AndroidStudioEvent;
import com.google.wireless.android.sdk.stats.DeviceMirroringAbnormalAgentTermination;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.PluginPathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.module.Module;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.project.ProjectUtil;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.util.text.Strings;
import com.intellij.util.containers.ContainerUtil;
import it.unimi.dsi.fastutil.ints.Int2ObjectOpenHashMap;
import java.awt.Dimension;
import java.io.EOFException;
import java.io.IOException;
import java.net.StandardSocketOptions;
import java.nio.ByteBuffer;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.attribute.PosixFilePermission;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CancellationException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicReference;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.Pair;
import kotlin.ResultKt;
import kotlin.TuplesKt;
import kotlin.Unit;
import kotlin.collections.ArrayDeque;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.enums.EnumEntries;
import kotlin.enums.EnumEntriesKt;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.Ref;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CompletableDeferred;
import kotlinx.coroutines.CompletableDeferredKt;
import kotlinx.coroutines.CoroutineDispatcher;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.CoroutineScopeKt;
import kotlinx.coroutines.Deferred;
import kotlinx.coroutines.Dispatchers;
import kotlinx.coroutines.TimeoutCancellationException;
import kotlinx.coroutines.TimeoutKt;
import kotlinx.coroutines.flow.FlowCollector;
import org.jetbrains.android.facet.AndroidFacet;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u00f8\u0001\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0002\b\n\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010!\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0010 \n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0002\b\u000b\n\u0002\u0010\u0000\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0010\u0005\n\u0002\b\u0002\n\u0002\u0010\t\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u000e\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0003\n\u0002\b\u000f\u0018\u00002\u00020\u0001:\u0012\u0088\u0001\u0089\u0001\u008a\u0001\u008b\u0001\u008c\u0001\u008d\u0001\u008e\u0001\u008f\u0001\u0090\u0001B\u001f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0007\u0010\bJ\u000e\u0010/\u001a\u0002002\u0006\u00101\u001a\u000202J.\u00103\u001a\u0002002\u0006\u00104\u001a\u0002052\u0006\u00106\u001a\u0002072\u0006\u00108\u001a\u00020%2\u0006\u00101\u001a\u000202H\u0086@\u00a2\u0006\u0002\u00109J\u000e\u0010:\u001a\u000200H\u0086@\u00a2\u0006\u0002\u0010;J6\u0010<\u001a\u0002002\u0006\u0010=\u001a\u00020\u00172\u0006\u00104\u001a\u0002052\u0006\u00106\u001a\u0002072\u0006\u00108\u001a\u00020%2\u0006\u00101\u001a\u000202H\u0082@\u00a2\u0006\u0002\u0010>J\u000e\u0010?\u001a\u0002002\u0006\u0010@\u001a\u00020(J\u000e\u0010A\u001a\u0002002\u0006\u0010@\u001a\u00020(J\u001e\u00108\u001a\u0002002\u0006\u0010B\u001a\u00020C2\u0006\u0010D\u001a\u0002072\u0006\u0010E\u001a\u000205J\u0016\u0010F\u001a\u0002002\u0006\u0010B\u001a\u00020C2\u0006\u0010D\u001a\u000207J\u001e\u0010G\u001a\u0002002\u0006\u0010B\u001a\u00020C2\u0006\u0010D\u001a\u0002072\u0006\u0010E\u001a\u000205J\u001e\u0010H\u001a\u00020I2\u0006\u0010=\u001a\u00020\u00012\u0006\u0010J\u001a\u00020KH\u0082@\u00a2\u0006\u0002\u0010LJ,\u0010M\u001a\u0014\u0012\u0010\u0012\u000e\u0012\u0004\u0012\u00020P\u0012\u0004\u0012\u00020Q0O0N*\u00020K2\u0006\u0010=\u001a\u00020\u0001H\u0082@\u00a2\u0006\u0002\u0010RJ\b\u0010S\u001a\u00020TH\u0002JM\u0010U\u001a\u0002HV\"\u0004\b\u0000\u0010V2\u0006\u0010W\u001a\u00020T2\u0006\u0010X\u001a\u00020\u00032'\u0010Y\u001a#\b\u0001\u0012\u0004\u0012\u00020\u0014\u0012\n\u0012\b\u0012\u0004\u0012\u0002HV0[\u0012\u0006\u0012\u0004\u0018\u00010C0Z\u00a2\u0006\u0002\b\\H\u0082@\u00a2\u0006\u0002\u0010]J\u0016\u0010^\u001a\u00020Q2\u0006\u0010_\u001a\u00020PH\u0082@\u00a2\u0006\u0002\u0010`J\b\u0010a\u001a\u000200H\u0016J&\u0010b\u001a\u0002002\u0006\u0010c\u001a\u00020d2\u0006\u0010e\u001a\u00020f2\u0006\u00101\u001a\u000202H\u0082@\u00a2\u0006\u0002\u0010gJ@\u0010i\u001a\u0002002\u0006\u0010=\u001a\u00020\u00172\u0006\u0010c\u001a\u00020d2\u0006\u0010e\u001a\u00020f2\u0006\u0010j\u001a\u00020\u00032\u0006\u00104\u001a\u0002052\u0006\u00106\u001a\u0002072\u0006\u00108\u001a\u00020%H\u0002J\b\u0010k\u001a\u000200H\u0002J\b\u0010l\u001a\u00020%H\u0002J\b\u0010m\u001a\u00020%H\u0002J\b\u0010n\u001a\u00020%H\u0002J\b\u0010o\u001a\u00020%H\u0002J\b\u0010p\u001a\u000207H\u0002J \u0010q\u001a\u0002002\u0006\u0010r\u001a\u0002072\u0006\u0010s\u001a\u00020T2\u0006\u0010t\u001a\u00020uH\u0002J\u0010\u0010v\u001a\u0002002\u0006\u0010=\u001a\u00020\u0017H\u0002J\n\u0010w\u001a\u00020\u0003H\u0096\u0080\u0004J2\u0010x\u001a\u000200*\u00020f2\u0006\u0010y\u001a\u00020d2\u0006\u0010z\u001a\u00020{2\u0006\u0010|\u001a\u00020\u00032\u0006\u0010}\u001a\u00020~H\u0082@\u00a2\u0006\u0002\u0010\u007fJ\u001e\u0010\u0080\u0001\u001a\u000200*\u00020f2\b\u0010\u0081\u0001\u001a\u00030\u0082\u0001H\u0082@\u00a2\u0006\u0003\u0010\u0083\u0001J\u0016\u0010\u0084\u0001\u001a\u0004\u0018\u00010%*\u00020fH\u0082@\u00a2\u0006\u0003\u0010\u0085\u0001J\u001c\u0010\u0086\u0001\u001a\u00020P*\u00020K2\u0007\u0010\u0087\u0001\u001a\u00020\u0001H\u0082@\u00a2\u0006\u0002\u0010RR\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\nR\u0011\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000b\u0010\fR\u000e\u0010\u0006\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0011\u0010\r\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\nR\u0014\u0010\u000f\u001a\u00020\u0010X\u0080\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0011\u0010\u0012R\u000e\u0010\u0013\u001a\u00020\u0014X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0015\u001a\b\u0012\u0004\u0012\u00020\u00170\u0016X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0016\u0010\u0018\u001a\u0004\u0018\u00010\u00198@X\u0080\u0004\u00a2\u0006\u0006\u001a\u0004\b\u001a\u0010\u001bR\u0013\u0010\u001c\u001a\u0004\u0018\u00010\u001d8F\u00a2\u0006\u0006\u001a\u0004\b\u001e\u0010\u001fR\u0016\u0010 \u001a\u0004\u0018\u00010!8BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b\"\u0010#R\u000e\u0010$\u001a\u00020%X\u0082\u000e\u00a2\u0006\u0002\n\u0000R:\u0010&\u001a.\u0012\f\u0012\n )*\u0004\u0018\u00010(0( )*\u0015\u0012\f\u0012\n )*\u0004\u0018\u00010(0(0+\u00a2\u0006\u0002\b*0'\u00a2\u0006\u0002\b*X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0018\u0010,\u001a\f\u0012\b\u0012\u00060.R\u00020\u00000-X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010h\u001a\u00020%X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0091\u0001"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient;", "Lcom/intellij/openapi/Disposable;", "deviceSerialNumber", "", "deviceConfig", "Lcom/android/tools/idea/streaming/device/DeviceConfiguration;", "deviceAbi", "<init>", "(Ljava/lang/String;Lcom/android/tools/idea/streaming/device/DeviceConfiguration;Ljava/lang/String;)V", "getDeviceSerialNumber", "()Ljava/lang/String;", "getDeviceConfig", "()Lcom/android/tools/idea/streaming/device/DeviceConfiguration;", "deviceName", "getDeviceName", "streamingSessionTracker", "Lcom/android/tools/idea/streaming/device/DeviceStreamingSessionTracker;", "getStreamingSessionTracker$intellij_android_streaming", "()Lcom/android/tools/idea/streaming/device/DeviceStreamingSessionTracker;", "clientScope", "Lkotlinx/coroutines/CoroutineScope;", "connectionHolder", "Ljava/util/concurrent/atomic/AtomicReference;", "Lcom/android/tools/idea/streaming/device/DeviceClient$Connection;", "deviceController", "Lcom/android/tools/idea/streaming/device/DeviceController;", "getDeviceController$intellij_android_streaming", "()Lcom/android/tools/idea/streaming/device/DeviceController;", "videoDecoder", "Lcom/android/tools/idea/streaming/device/VideoDecoder;", "getVideoDecoder", "()Lcom/android/tools/idea/streaming/device/VideoDecoder;", "audioDecoder", "Lcom/android/tools/idea/streaming/device/AudioDecoder;", "getAudioDecoder", "()Lcom/android/tools/idea/streaming/device/AudioDecoder;", "disposed", "", "agentTerminationListeners", "", "Lcom/android/tools/idea/streaming/device/DeviceClient$AgentTerminationListener;", "kotlin.jvm.PlatformType", "Lorg/jetbrains/annotations/NotNull;", "", "videoStreams", "Lit/unimi/dsi/fastutil/ints/Int2ObjectOpenHashMap;", "Lcom/android/tools/idea/streaming/device/DeviceClient$VideoStreamArbiter;", "establishAgentConnectionWithoutVideoStreamAsync", "", "project", "Lcom/intellij/openapi/project/Project;", "establishAgentConnection", "maxVideoSize", "Ljava/awt/Dimension;", "initialDisplayOrientation", "", "startVideoStream", "(Ljava/awt/Dimension;IZLcom/intellij/openapi/project/Project;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "waitUntilConnected", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "startAgentAndConnect", "connection", "(Lcom/android/tools/idea/streaming/device/DeviceClient$Connection;Ljava/awt/Dimension;IZLcom/intellij/openapi/project/Project;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "addAgentTerminationListener", "listener", "removeAgentTerminationListener", "requester", "", "displayId", "maxOutputSize", "stopVideoStream", "setMaxVideoResolution", "connectChannels", "Lcom/android/tools/idea/streaming/device/DeviceClient$Channels;", "serverSocketChannel", "Lcom/android/tools/idea/streaming/device/SuspendingServerSocketChannel;", "(Lcom/intellij/openapi/Disposable;Lcom/android/tools/idea/streaming/device/SuspendingServerSocketChannel;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "acceptAndReadMarker", "Lkotlinx/coroutines/Deferred;", "Lkotlin/Pair;", "Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;", "", "(Lcom/android/tools/idea/streaming/device/SuspendingServerSocketChannel;Lcom/intellij/openapi/Disposable;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "getConnectionTimeout", "", "withVerboseTimeout", "T", "timeMillis", "timeoutMessage", "block", "Lkotlin/Function2;", "Lkotlin/coroutines/Continuation;", "Lkotlin/ExtensionFunctionType;", "(JLjava/lang/String;Lkotlin/jvm/functions/Function2;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "readChannelMarker", "channel", "(Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "dispose", "pushAgent", "deviceSelector", "Lcom/android/adblib/DeviceSelector;", "adbSession", "Lcom/android/adblib/AdbSession;", "(Lcom/android/adblib/DeviceSelector;Lcom/android/adblib/AdbSession;Lcom/intellij/openapi/project/Project;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "isEmulator", "startAgent", "socketName", "updateAudioStreaming", "isAudioStreamingSupported", "isAudioStreamingEnabled", "shouldTurnOffDisplay", "isRemoteDevice", "calculateMaxBitRate", "recordAbnormalAgentTermination", "exitCode", "runDurationMillis", "errors", "Lcom/android/tools/idea/streaming/device/DeviceClient$OutputAccumulator;", "onDisconnection", "toString", "pushFile", "device", "file", "Ljava/nio/file/Path;", "remoteFilePath", "permissions", "Lcom/android/adblib/RemoteFileMode;", "(Lcom/android/adblib/AdbSession;Lcom/android/adblib/DeviceSelector;Ljava/nio/file/Path;Ljava/lang/String;Lcom/android/adblib/RemoteFileMode;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "throwIfCancellationOrDeviceDisconnected", "throwable", "", "(Lcom/android/adblib/AdbSession;Ljava/lang/Throwable;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "isDeviceConnected", "(Lcom/android/adblib/AdbSession;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "acceptAndEnsureClosing", "disposable", "Channels", "AgentTerminationListener", "AgentHandler", "OutputType", "DisposableCloser", "ClosableReverseForwarding", "OutputAccumulator", "VideoStreamArbiter", "Connection", "intellij.android.streaming"})
@SourceDebugExtension(value={"SMAP\nDeviceClient.kt\nKotlin\n*S Kotlin\n*F\n+ 1 DeviceClient.kt\ncom/android/tools/idea/streaming/device/DeviceClient\n+ 2 SuspendingCloseable.kt\ncom/android/tools/idea/streaming/device/SuspendingCloseableKt\n+ 3 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,827:1\n25#2,3:828\n25#2,15:831\n32#2,8:846\n28#2,3:854\n1#3:857\n*S KotlinDebug\n*F\n+ 1 DeviceClient.kt\ncom/android/tools/idea/streaming/device/DeviceClient\n*L\n216#1:828,3\n218#1:831,15\n216#1:846,8\n216#1:854,3\n*E\n"})
public final class DeviceClient
implements Disposable {
    @NotNull
    private final String deviceSerialNumber;
    @NotNull
    private final DeviceConfiguration deviceConfig;
    @NotNull
    private final String deviceAbi;
    @NotNull
    private final String deviceName;
    @NotNull
    private final DeviceStreamingSessionTracker streamingSessionTracker;
    @NotNull
    private final CoroutineScope clientScope;
    @NotNull
    private final AtomicReference<Connection> connectionHolder;
    private boolean disposed;
    @NotNull
    private final List<AgentTerminationListener> agentTerminationListeners;
    @NotNull
    private final Int2ObjectOpenHashMap<VideoStreamArbiter> videoStreams;
    private final boolean isEmulator;

    public DeviceClient(@NotNull String deviceSerialNumber, @NotNull DeviceConfiguration deviceConfig, @NotNull String deviceAbi) {
        Intrinsics.checkNotNullParameter((Object)deviceSerialNumber, (String)"deviceSerialNumber");
        Intrinsics.checkNotNullParameter((Object)deviceConfig, (String)"deviceConfig");
        Intrinsics.checkNotNullParameter((Object)deviceAbi, (String)"deviceAbi");
        this.deviceSerialNumber = deviceSerialNumber;
        this.deviceConfig = deviceConfig;
        this.deviceAbi = deviceAbi;
        this.deviceName = this.deviceConfig.getDeviceName();
        this.streamingSessionTracker = new DeviceStreamingSessionTracker(this.deviceConfig);
        this.clientScope = CoroutineUtilsKt.createCoroutineScope$default((Disposable)this, null, null, (int)3, null);
        this.connectionHolder = new AtomicReference();
        List list2 = ContainerUtil.createLockFreeCopyOnWriteList();
        Intrinsics.checkNotNullExpressionValue((Object)list2, (String)"createLockFreeCopyOnWriteList(...)");
        this.agentTerminationListeners = list2;
        this.videoStreams = new Int2ObjectOpenHashMap();
        this.isEmulator = StringsKt.startsWith$default((String)this.deviceSerialNumber, (String)"emulator-", (boolean)false, (int)2, null) || Intrinsics.areEqual((Object)this.deviceConfig.getDeviceProperties().isVirtual(), (Object)true);
    }

    @NotNull
    public final String getDeviceSerialNumber() {
        return this.deviceSerialNumber;
    }

    @NotNull
    public final DeviceConfiguration getDeviceConfig() {
        return this.deviceConfig;
    }

    @NotNull
    public final String getDeviceName() {
        return this.deviceName;
    }

    @NotNull
    public final DeviceStreamingSessionTracker getStreamingSessionTracker$intellij_android_streaming() {
        return this.streamingSessionTracker;
    }

    @Nullable
    public final DeviceController getDeviceController$intellij_android_streaming() {
        Connection connection2 = this.connectionHolder.get();
        return connection2 != null ? connection2.getDeviceController() : null;
    }

    @Nullable
    public final VideoDecoder getVideoDecoder() {
        Connection connection2 = this.connectionHolder.get();
        return connection2 != null ? connection2.getVideoDecoder() : null;
    }

    private final AudioDecoder getAudioDecoder() {
        Connection connection2 = this.connectionHolder.get();
        return connection2 != null ? connection2.getAudioDecoder() : null;
    }

    public final void establishAgentConnectionWithoutVideoStreamAsync(@NotNull Project project) {
        Intrinsics.checkNotNullParameter((Object)project, (String)"project");
        BuildersKt.launch$default((CoroutineScope)this.clientScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, project, null){
            int label;
            final /* synthetic */ DeviceClient this$0;
            final /* synthetic */ Project $project;
            {
                this.this$0 = $receiver;
                this.$project = $project;
                super(2, $completion);
            }

            /*
             * WARNING - void declaration
             * Enabled force condition propagation
             * Lifted jumps to return sites
             */
            public final Object invokeSuspend(Object object) {
                Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        this.label = 1;
                        Object object3 = this.this$0.establishAgentConnection(new Dimension(), -1, false, this.$project, (Continuation<? super Unit>)((Continuation)this));
                        if (object3 != object2) return Unit.INSTANCE;
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
    }

    /*
     * Exception decompiling
     */
    @Nullable
    public final Object establishAgentConnection(@NotNull Dimension var1_1, int var2_2, boolean var3_3, @NotNull Project var4_4, @NotNull Continuation<? super Unit> $completion) {
        /*
         * This method has failed to decompile.  When submitting a bug report, please provide this stack trace, and (if you hold appropriate legal rights) the relevant class file.
         * 
         * org.benf.cfr.reader.util.ConfusedCFRException: Tried to end blocks [6[SWITCH], 9[CASE]], but top level block is 4[TRYBLOCK]
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.processEndingBlocks(Op04StructuredStatement.java:435)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.buildNestedBlocks(Op04StructuredStatement.java:484)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op03SimpleStatement.createInitialStructuredBlock(Op03SimpleStatement.java:736)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisInner(CodeAnalyser.java:850)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisOrWrapFail(CodeAnalyser.java:278)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysis(CodeAnalyser.java:201)
         *     at org.benf.cfr.reader.entities.attributes.AttributeCode.analyse(AttributeCode.java:94)
         *     at org.benf.cfr.reader.entities.Method.analyse(Method.java:531)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseMid(ClassFile.java:1055)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseTop(ClassFile.java:942)
         *     at org.benf.cfr.reader.Driver.doJarVersionTypes(Driver.java:257)
         *     at org.benf.cfr.reader.Driver.doJar(Driver.java:139)
         *     at org.benf.cfr.reader.CfrDriverImpl.analyse(CfrDriverImpl.java:76)
         *     at org.benf.cfr.reader.Main.main(Main.java:54)
         */
        throw new IllegalStateException("Decompilation failed");
    }

    @Nullable
    public final Object waitUntilConnected(@NotNull Continuation<? super Unit> $completion) {
        CompletableDeferred<Unit> completableDeferred = this.connectionHolder.get();
        if (completableDeferred != null && (completableDeferred = completableDeferred.getEstablished()) != null) {
            Object object = completableDeferred.await($completion);
            if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                return object;
            }
            return Unit.INSTANCE;
        }
        return Unit.INSTANCE;
    }

    /*
     * Exception decompiling
     */
    private final Object startAgentAndConnect(Connection var1_1, Dimension var2_2, int var3_3, boolean var4_4, Project var5_5, Continuation<? super Unit> $completion) {
        /*
         * This method has failed to decompile.  When submitting a bug report, please provide this stack trace, and (if you hold appropriate legal rights) the relevant class file.
         * 
         * org.benf.cfr.reader.util.ConfusedCFRException: Tried to end blocks [27[CASE], 20[SWITCH]], but top level block is 7[TRYBLOCK]
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.processEndingBlocks(Op04StructuredStatement.java:435)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.buildNestedBlocks(Op04StructuredStatement.java:484)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op03SimpleStatement.createInitialStructuredBlock(Op03SimpleStatement.java:736)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisInner(CodeAnalyser.java:850)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisOrWrapFail(CodeAnalyser.java:278)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysis(CodeAnalyser.java:201)
         *     at org.benf.cfr.reader.entities.attributes.AttributeCode.analyse(AttributeCode.java:94)
         *     at org.benf.cfr.reader.entities.Method.analyse(Method.java:531)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseMid(ClassFile.java:1055)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseTop(ClassFile.java:942)
         *     at org.benf.cfr.reader.Driver.doJarVersionTypes(Driver.java:257)
         *     at org.benf.cfr.reader.Driver.doJar(Driver.java:139)
         *     at org.benf.cfr.reader.CfrDriverImpl.analyse(CfrDriverImpl.java:76)
         *     at org.benf.cfr.reader.Main.main(Main.java:54)
         */
        throw new IllegalStateException("Decompilation failed");
    }

    public final void addAgentTerminationListener(@NotNull AgentTerminationListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.agentTerminationListeners.add(listener2);
    }

    public final void removeAgentTerminationListener(@NotNull AgentTerminationListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.agentTerminationListeners.remove(listener2);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public final void startVideoStream(@NotNull Object requester, int displayId, @NotNull Dimension maxOutputSize) {
        Intrinsics.checkNotNullParameter((Object)requester, (String)"requester");
        Intrinsics.checkNotNullParameter((Object)maxOutputSize, (String)"maxOutputSize");
        Int2ObjectOpenHashMap<VideoStreamArbiter> int2ObjectOpenHashMap = this.videoStreams;
        synchronized (int2ObjectOpenHashMap) {
            boolean bl = false;
            VideoStreamArbiter arbiter = (VideoStreamArbiter)this.videoStreams.computeIfAbsent(displayId, arg_0 -> DeviceClient.startVideoStream$lambda$0$0(this, arg_0));
            arbiter.startVideoStream(requester, maxOutputSize);
            Unit unit = Unit.INSTANCE;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public final void stopVideoStream(@NotNull Object requester, int displayId) {
        Intrinsics.checkNotNullParameter((Object)requester, (String)"requester");
        Int2ObjectOpenHashMap<VideoStreamArbiter> int2ObjectOpenHashMap = this.videoStreams;
        synchronized (int2ObjectOpenHashMap) {
            Unit unit;
            boolean bl = false;
            VideoStreamArbiter videoStreamArbiter = (VideoStreamArbiter)this.videoStreams.get(displayId);
            if (videoStreamArbiter != null) {
                VideoStreamArbiter arbiter = videoStreamArbiter;
                boolean bl2 = false;
                arbiter.stopVideoStream(requester);
                if (arbiter.isEmpty()) {
                    this.videoStreams.remove(displayId);
                }
                unit = Unit.INSTANCE;
            } else {
                unit = null;
            }
            Unit unit2 = unit;
        }
    }

    public final void setMaxVideoResolution(@NotNull Object requester, int displayId, @NotNull Dimension maxOutputSize) {
        Intrinsics.checkNotNullParameter((Object)requester, (String)"requester");
        Intrinsics.checkNotNullParameter((Object)maxOutputSize, (String)"maxOutputSize");
        BuildersKt.launch$default((CoroutineScope)this.clientScope, (CoroutineContext)((CoroutineContext)CoroutineDispatcher.limitedParallelism$default((CoroutineDispatcher)Dispatchers.getIO(), (int)1, null, (int)2, null)), null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, displayId, requester, maxOutputSize, null){
            int label;
            final /* synthetic */ DeviceClient this$0;
            final /* synthetic */ int $displayId;
            final /* synthetic */ Object $requester;
            final /* synthetic */ Dimension $maxOutputSize;
            {
                this.this$0 = $receiver;
                this.$displayId = $displayId;
                this.$requester = $requester;
                this.$maxOutputSize = $maxOutputSize;
                super(2, $completion);
            }

            /*
             * WARNING - Removed try catching itself - possible behaviour change.
             */
            public final Object invokeSuspend(Object object) {
                IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        Int2ObjectOpenHashMap int2ObjectOpenHashMap = DeviceClient.access$getVideoStreams$p(this.this$0);
                        DeviceClient deviceClient = this.this$0;
                        int n = this.$displayId;
                        Object object2 = this.$requester;
                        Dimension dimension2 = this.$maxOutputSize;
                        Int2ObjectOpenHashMap int2ObjectOpenHashMap2 = int2ObjectOpenHashMap;
                        synchronized (int2ObjectOpenHashMap2) {
                            boolean bl = false;
                            VideoStreamArbiter videoStreamArbiter = (VideoStreamArbiter)DeviceClient.access$getVideoStreams$p(deviceClient).get(n);
                            if (videoStreamArbiter != null) {
                                videoStreamArbiter.setMaxVideoResolution(object2, dimension2);
                            }
                            Unit unit = Unit.INSTANCE;
                        }
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)2, null);
    }

    private final Object connectChannels(Disposable connection2, SuspendingServerSocketChannel serverSocketChannel, Continuation<? super Channels> $completion) {
        return this.withVerboseTimeout(this.getConnectionTimeout(), "Device agent is not responding", (Function2)new Function2<CoroutineScope, Continuation<? super Channels>, Object>(this, serverSocketChannel, connection2, null){
            int I$0;
            int I$1;
            int I$2;
            Object L$0;
            Object L$1;
            Object L$2;
            Object L$3;
            int label;
            final /* synthetic */ DeviceClient this$0;
            final /* synthetic */ SuspendingServerSocketChannel $serverSocketChannel;
            final /* synthetic */ Disposable $connection;
            {
                this.this$0 = $receiver;
                this.$serverSocketChannel = $serverSocketChannel;
                this.$connection = $connection;
                super(2, $completion);
            }

            /*
             * Unable to fully structure code
             */
            public final Object invokeSuspend(Object var1_1) {
                var17_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)var1_1);
                        videoChannel = null;
                        controlChannel = null;
                        audioChannel = null;
                        numChannels = DeviceClient.access$isAudioStreamingSupported(this.this$0) != false ? 3 : 2;
                        var7_7 = 0;
                        var8_8 = new Deferred[numChannels];
lbl11:
                        // 2 sources

                        while (var7_7 < numChannels) {
                            var15_13 = var9_10 = var7_7;
                            var14_12 = var8_8;
                            this.L$0 = var8_8;
                            this.L$1 = var14_12;
                            this.I$0 = numChannels;
                            this.I$1 = var7_7;
                            this.I$2 = var15_13;
                            this.label = 1;
                            v0 = DeviceClient.access$acceptAndReadMarker(this.this$0, this.$serverSocketChannel, this.$connection, (Continuation)this);
                            if (v0 == var17_2) {
                                return var17_2;
                            }
                            ** GOTO lbl36
                        }
                        break;
                    }
                    case 1: {
                        var15_13 = this.I$2;
                        var7_7 = this.I$1;
                        numChannels = this.I$0;
                        var14_12 = (Deferred[])this.L$1;
                        var8_8 = (Deferred[])this.L$0;
                        audioChannel = null;
                        controlChannel = null;
                        videoChannel = null;
                        ResultKt.throwOnFailure((Object)$result);
                        v0 = $result;
lbl36:
                        // 2 sources

                        var16_14 = v0;
                        var14_12[var15_13] = var16_14;
                        ++var7_7;
                        ** GOTO lbl11
                    }
                }
                deferredChannels = var8_8;
                var7_7 = 0;
                var8_9 = deferredChannels.length;
lbl43:
                // 2 sources

                while (var7_7 < var8_9) {
                    deferred = deferredChannels[var7_7];
                    this.L$0 = videoChannel;
                    this.L$1 = controlChannel;
                    this.L$2 = audioChannel;
                    this.L$3 = deferredChannels;
                    this.I$0 = numChannels;
                    this.I$1 = var7_7;
                    this.I$2 = var8_9;
                    this.label = 2;
                    v1 = deferred.await((Continuation)this);
                    if (v1 == var17_2) {
                        return var17_2;
                    }
                    ** GOTO lbl68
                }
                {
                    break;
                    case 2: {
                        var8_9 = this.I$2;
                        var7_7 = this.I$1;
                        numChannels = this.I$0;
                        deferredChannels = (Deferred[])this.L$3;
                        audioChannel = (SuspendingSocketChannel)this.L$2;
                        controlChannel = (SuspendingSocketChannel)this.L$1;
                        videoChannel = (SuspendingSocketChannel)this.L$0;
                        ResultKt.throwOnFailure((Object)$result);
                        v1 = $result;
lbl68:
                        // 2 sources

                        var10_16 = (Pair)v1;
                        channel = (SuspendingSocketChannel)var10_16.component1();
                        marker = ((Number)var10_16.component2()).byteValue();
                        var13_19 = marker;
                        if (var13_19 == 86) {
                            videoChannel = channel;
                        } else if (var13_19 == 65) {
                            audioChannel = channel;
                        } else if (var13_19 == 67) {
                            controlChannel = channel;
                        } else {
                            throw new RuntimeException("Unexpected channel marker: " + (byte)marker);
                        }
                        ++var7_7;
                        ** GOTO lbl43
                    }
                }
                if (videoChannel == null) {
                    throw new RuntimeException("Unable to establish the video channel");
                }
                if (audioChannel == null && numChannels == 3) {
                    throw new RuntimeException("Unable to establish the audio channel");
                }
                if (controlChannel == null) {
                    throw new RuntimeException("Unable to establish the control channel");
                }
                v2 = StandardSocketOptions.TCP_NODELAY;
                Intrinsics.checkNotNullExpressionValue(v2, (String)"TCP_NODELAY");
                this.L$0 = videoChannel;
                this.L$1 = controlChannel;
                this.L$2 = audioChannel;
                this.L$3 = null;
                this.label = 3;
                v3 = controlChannel.setOption(v2, Boxing.boxBoolean((boolean)true), (Continuation<Unit>)((Continuation)this));
                if (v3 == var17_2) {
                    return var17_2;
                }
                ** GOTO lbl107
                {
                    case 3: {
                        audioChannel = (SuspendingSocketChannel)this.L$2;
                        controlChannel = (SuspendingSocketChannel)this.L$1;
                        videoChannel = (SuspendingSocketChannel)this.L$0;
                        ResultKt.throwOnFailure((Object)$result);
                        v3 = $result;
lbl107:
                        // 2 sources

                        return new Channels(videoChannel, audioChannel, controlChannel);
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Channels> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }, $completion);
    }

    /*
     * Unable to fully structure code
     */
    private final Object acceptAndReadMarker(SuspendingServerSocketChannel var1_1, Disposable var2_2, Continuation<? super Deferred<Pair<SuspendingSocketChannel, Byte>>> $completion) {
        if (!($completion instanceof acceptAndReadMarker.1)) ** GOTO lbl-1000
        var6_4 = $completion;
        if ((var6_4.label & -2147483648) != 0) {
            var6_4.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceClient this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return DeviceClient.access$acceptAndReadMarker(this.this$0, null, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var7_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.label = 1;
                v0 = this.acceptAndEnsureClosing((SuspendingServerSocketChannel)$this$acceptAndReadMarker, (Disposable)connection, (Continuation<? super SuspendingSocketChannel>)$continuation);
                if (v0 == var7_6) {
                    return var7_6;
                }
                ** GOTO lbl20
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl20:
                // 2 sources

                channel = (SuspendingSocketChannel)v0;
                $continuation.label = 2;
                v1 = CoroutineScopeKt.coroutineScope((Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Deferred<? extends Pair<? extends SuspendingSocketChannel, ? extends Byte>>>, Object>(channel, this, null){
                    int label;
                    private /* synthetic */ Object L$0;
                    final /* synthetic */ SuspendingSocketChannel $channel;
                    final /* synthetic */ DeviceClient this$0;
                    {
                        this.$channel = $channel;
                        this.this$0 = $receiver;
                        super(2, $completion);
                    }

                    public final Object invokeSuspend(Object object) {
                        IntrinsicsKt.getCOROUTINE_SUSPENDED();
                        switch (this.label) {
                            case 0: {
                                ResultKt.throwOnFailure((Object)object);
                                CoroutineScope $this$coroutineScope = (CoroutineScope)this.L$0;
                                return BuildersKt.async$default((CoroutineScope)$this$coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Pair<? extends SuspendingSocketChannel, ? extends Byte>>, Object>(this.$channel, this.this$0, null){
                                    Object L$0;
                                    int label;
                                    final /* synthetic */ SuspendingSocketChannel $channel;
                                    final /* synthetic */ DeviceClient this$0;
                                    {
                                        this.$channel = $channel;
                                        this.this$0 = $receiver;
                                        super(2, $completion);
                                    }

                                    /*
                                     * Unable to fully structure code
                                     */
                                    public final Object invokeSuspend(Object var1_1) {
                                        var5_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                        switch (this.label) {
                                            case 0: {
                                                ResultKt.throwOnFailure((Object)var1_1);
                                                var2_3 = this.$channel;
                                                this.L$0 = var2_3;
                                                this.label = 1;
                                                v0 = DeviceClient.access$readChannelMarker(this.this$0, this.$channel, (Continuation)this);
                                                if (v0 == var5_2) {
                                                    return var5_2;
                                                }
                                                ** GOTO lbl16
                                            }
                                            case 1: {
                                                var2_3 = (SuspendingSocketChannel)this.L$0;
                                                ResultKt.throwOnFailure((Object)$result);
                                                v0 = $result;
lbl16:
                                                // 2 sources

                                                var3_4 = v0;
                                                var4_5 = var2_3;
                                                return new Pair((Object)var4_5, (Object)var3_4);
                                            }
                                        }
                                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                    }

                                    public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                                    }

                                    public final Object invoke(CoroutineScope p1, Continuation<? super Pair<SuspendingSocketChannel, Byte>> p2) {
                                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                                    }
                                }), (int)3, null);
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                        var var3_3 = new /* invalid duplicate definition of identical inner class */;
                        var3_3.L$0 = value2;
                        return (Continuation)var3_3;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super Deferred<Pair<SuspendingSocketChannel, Byte>>> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (Continuation)$continuation);
                if (v1 == var7_6) {
                    return var7_6;
                }
                ** GOTO lbl29
            }
            case 2: {
                ResultKt.throwOnFailure((Object)$result);
                v1 = $result;
lbl29:
                // 2 sources

                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private final long getConnectionTimeout() {
        long timeout = ((Number)StudioFlags.DEVICE_MIRRORING_CONNECTION_TIMEOUT_MILLIS.get()).intValue();
        return timeout > 0L ? timeout : Long.MAX_VALUE;
    }

    /*
     * Unable to fully structure code
     */
    private final <T> Object withVerboseTimeout(long var1_1, String var3_2, Function2<? super CoroutineScope, ? super Continuation<? super T>, ? extends Object> var4_3, Continuation<? super T> $completion) {
        if (!($completion instanceof withVerboseTimeout.1)) ** GOTO lbl-1000
        var9_5 = $completion;
        if ((var9_5.label & -2147483648) != 0) {
            var9_5.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ DeviceClient this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return DeviceClient.access$withVerboseTimeout(this.this$0, 0L, null, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var10_7 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.L$0 = timeoutMessage;
                $continuation.label = 1;
                v0 = TimeoutKt.withTimeout((long)timeMillis, (Function2)block, $continuation);
                ** if (v0 != var10_7) goto lbl19
lbl18:
                // 1 sources

                return var10_7;
lbl19:
                // 1 sources

                ** GOTO lbl26
            }
            case 1: {
                timeoutMessage = (String)$continuation.L$0;
                try {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl26:
                    // 2 sources

                    var6_8 = v0;
                }
                catch (TimeoutCancellationException var7_9) {
                    throw new TimeoutException(timeoutMessage);
                }
                return var6_8;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    private final Object readChannelMarker(SuspendingSocketChannel var1_1, Continuation<? super Byte> $completion) {
        if (!($completion instanceof readChannelMarker.1)) ** GOTO lbl-1000
        var5_3 = $completion;
        if ((var5_3.label & -2147483648) != 0) {
            var5_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ DeviceClient this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return DeviceClient.access$readChannelMarker(this.this$0, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var6_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                buf = ByteBuffer.allocate(1);
                Intrinsics.checkNotNull((Object)buf);
                $continuation.L$0 = buf;
                $continuation.label = 1;
                v0 = channel.read(buf, this.getConnectionTimeout() + (long)2000, TimeUnit.MILLISECONDS, (Continuation<? super Unit>)$continuation);
                if (v0 == var6_5) {
                    return var6_5;
                }
                ** GOTO lbl24
            }
            case 1: {
                buf = (ByteBuffer)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl24:
                // 2 sources

                buf.flip();
                return Boxing.boxByte((byte)buf.get());
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    public void dispose() {
        this.disposed = true;
        this.streamingSessionTracker.streamingEnded();
    }

    /*
     * Unable to fully structure code
     * Could not resolve type clashes
     */
    private final Object pushAgent(DeviceSelector var1_1, AdbSession var2_2, Project var3_3, Continuation<? super Unit> $completion) {
        if (!($completion instanceof pushAgent.1)) ** GOTO lbl-1000
        var15_5 = $completion;
        if ((var15_5.label & -2147483648) != 0) {
            var15_5.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceClient this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return DeviceClient.access$pushAgent(this.this$0, null, null, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var16_7 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                this.streamingSessionTracker.agentPushStarted();
                soFile = new Ref.ObjectRef();
                jarFile = new Ref.ObjectRef();
                if (!ApplicationManager.getApplication().isInternal()) ** GOTO lbl33
                v0 = ProjectUtil.guessProjectDir((Project)project);
                v1 = projectDir = v0 != null ? v0.toNioPath() : null;
                if (projectDir == null || !projectDir.endsWith("tools/adt/idea/streaming/screen-sharing-agent")) ** GOTO lbl33
                for (Module it : ProjectUtil.getModules((Project)project)) {
                    $i$a$-firstNotNullOfOrNull-DeviceClient$pushAgent$facet$1 = false;
                    v2 = AndroidFacet.getInstance((Module)it);
                    if (v2 == null) {
                        continue;
                    }
                    ** GOTO lbl26
                }
                v2 = null;
lbl26:
                // 2 sources

                if ((v3 /* !! */  = (facet = v2)) == null || (v3 /* !! */  = v3 /* !! */ .getProperties()) == null || (v3 /* !! */  = v3 /* !! */ .SELECTED_BUILD_VARIANT) == null) {
                    v3 /* !! */  = "debug";
                }
                buildVariant /* !! */  = v3 /* !! */ ;
                prefix = "app/build/intermediates/stripped_native_libs/" + (String)buildVariant /* !! */  + "/strip" + Strings.capitalize((String)buildVariant /* !! */ ) + "DebugSymbols/out/lib";
                soFile.element = projectDir.resolve(prefix + "/" + this.deviceAbi + "/libscreen-sharing-agent.so");
                apkName = Intrinsics.areEqual((Object)buildVariant /* !! */ , (Object)"debug") != false ? "app-debug.apk" : "app-release-unsigned.apk";
                jarFile.element = projectDir.resolve("app/build/outputs/apk/" + (String)buildVariant /* !! */  + "/" + apkName);
lbl33:
                // 3 sources

                if (soFile.element == null || jarFile.element == null) {
                    if (StudioPathManager.isRunningFromSources()) {
                        binDir = Paths.get(StudioPathManager.getBinariesRoot(), new String[0]);
                        soFile.element = binDir.resolve("tools/adt/idea/streaming/screen-sharing-agent/native/" + this.deviceAbi + "/libscreen-sharing-agent.so");
                        jarFile.element = binDir.resolve("tools/adt/idea/streaming/screen-sharing-agent/screen-sharing-agent.jar");
                    } else {
                        agentDir = PluginPathManager.getPluginHome((String)"android/resources/screen-sharing-agent").toPath();
                        soFile.element = agentDir.resolve(this.deviceAbi + "/libscreen-sharing-agent.so");
                        jarFile.element = agentDir.resolve("screen-sharing-agent.jar");
                    }
                }
                $continuation.label = 1;
                v4 = CoroutineScopeKt.coroutineScope((Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>((AdbSession)adbSession, (DeviceSelector)deviceSelector, this, (Ref.ObjectRef<Path>)jarFile, (Ref.ObjectRef<Path>)soFile, null){
                    int label;
                    private /* synthetic */ Object L$0;
                    final /* synthetic */ AdbSession $adbSession;
                    final /* synthetic */ DeviceSelector $deviceSelector;
                    final /* synthetic */ DeviceClient this$0;
                    final /* synthetic */ Ref.ObjectRef<Path> $jarFile;
                    final /* synthetic */ Ref.ObjectRef<Path> $soFile;
                    {
                        this.$adbSession = $adbSession;
                        this.$deviceSelector = $deviceSelector;
                        this.this$0 = $receiver;
                        this.$jarFile = $jarFile;
                        this.$soFile = $soFile;
                        super(2, $completion);
                    }

                    /*
                     * Unable to fully structure code
                     */
                    public final Object invokeSuspend(Object var1_1) {
                        var7_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                        switch (this.label) {
                            case 0: {
                                ResultKt.throwOnFailure((Object)var1_1);
                                $this$coroutineScope = (CoroutineScope)this.L$0;
                                adb = this.$adbSession.getDeviceServices();
                                command = "mkdir -p /data/local/tmp/.studio; chmod 755 /data/local/tmp/.studio; chown shell:shell /data/local/tmp/.studio";
                                this.L$0 = $this$coroutineScope;
                                this.label = 1;
                                v0 = AdbDeviceServicesKt.shellAsLines$default((AdbDeviceServices)adb, (DeviceSelector)this.$deviceSelector, (String)command, null, null, (int)0, (int)28, null).collect((FlowCollector)pushAgent.1.INSTANCE, (Continuation)this);
                                ** if (v0 != var7_2) goto lbl15
lbl14:
                                // 1 sources

                                return var7_2;
lbl15:
                                // 1 sources

                                ** GOTO lbl22
                            }
                            case 1: {
                                $this$coroutineScope = (CoroutineScope)this.L$0;
                                ResultKt.throwOnFailure((Object)$result);
                                v0 = $result;
lbl22:
                                // 2 sources

                                var6_8 = new PosixFilePermission[]{PosixFilePermission.OWNER_READ};
                                permissions = RemoteFileMode.Companion.fromPosixPermissions(var6_8);
                                nativeLibraryPushed = BuildersKt.async$default((CoroutineScope)$this$coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this.this$0, this.$adbSession, this.$deviceSelector, this.$soFile, permissions, null){
                                    int label;
                                    final /* synthetic */ DeviceClient this$0;
                                    final /* synthetic */ AdbSession $adbSession;
                                    final /* synthetic */ DeviceSelector $deviceSelector;
                                    final /* synthetic */ Ref.ObjectRef<Path> $soFile;
                                    final /* synthetic */ RemoteFileMode $permissions;
                                    {
                                        this.this$0 = $receiver;
                                        this.$adbSession = $adbSession;
                                        this.$deviceSelector = $deviceSelector;
                                        this.$soFile = $soFile;
                                        this.$permissions = $permissions;
                                        super(2, $completion);
                                    }

                                    /*
                                     * Unable to fully structure code
                                     */
                                    public final Object invokeSuspend(Object var1_1) {
                                        var2_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                        switch (this.label) {
                                            case 0: {
                                                ResultKt.throwOnFailure((Object)var1_1);
                                                DeviceClientKt.access$getLogger$p().info("Copying libscreen-sharing-agent.so to " + this.this$0.getDeviceName());
                                                v0 = this.$soFile.element;
                                                Intrinsics.checkNotNullExpressionValue((Object)v0, (String)"element");
                                                this.label = 1;
                                                v1 = DeviceClient.access$pushFile(this.this$0, this.$adbSession, this.$deviceSelector, (Path)v0, "/data/local/tmp/.studio/libscreen-sharing-agent.so", this.$permissions, (Continuation)this);
                                                if (v1 == var2_2) {
                                                    return var2_2;
                                                }
                                                ** GOTO lbl16
                                            }
                                            case 1: {
                                                ResultKt.throwOnFailure((Object)$result);
                                                v1 = $result;
lbl16:
                                                // 2 sources

                                                DeviceClientKt.access$getLogger$p().info("Finished copying libscreen-sharing-agent.so to " + this.this$0.getDeviceName());
                                                return Unit.INSTANCE;
                                            }
                                        }
                                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                    }

                                    public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                                    }

                                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                                    }
                                }), (int)3, null);
                                DeviceClientKt.access$getLogger$p().info("Copying screen-sharing-agent.jar to " + this.this$0.getDeviceName());
                                v1 = this.$jarFile.element;
                                Intrinsics.checkNotNullExpressionValue((Object)v1, (String)"element");
                                this.L$0 = nativeLibraryPushed;
                                this.label = 2;
                                v2 = DeviceClient.access$pushFile(this.this$0, this.$adbSession, this.$deviceSelector, (Path)v1, "/data/local/tmp/.studio/screen-sharing-agent.jar", permissions, (Continuation)this);
                                ** if (v2 != var7_2) goto lbl33
lbl32:
                                // 1 sources

                                return var7_2;
lbl33:
                                // 1 sources

                                ** GOTO lbl40
                            }
                            case 2: {
                                nativeLibraryPushed = (Deferred)this.L$0;
                                ResultKt.throwOnFailure((Object)$result);
                                v2 = $result;
lbl40:
                                // 2 sources

                                DeviceClientKt.access$getLogger$p().info("Finished copying screen-sharing-agent.jar to " + this.this$0.getDeviceName());
                                this.L$0 = null;
                                this.label = 3;
                                v3 = nativeLibraryPushed.await((Continuation)this);
                                ** if (v3 != var7_2) goto lbl46
lbl45:
                                // 1 sources

                                return var7_2;
lbl46:
                                // 1 sources

                                break;
                            }
                            case 3: {
                                try {
                                    ResultKt.throwOnFailure((Object)$result);
                                    v3 = $result;
                                    break;
                                }
                                catch (Throwable e) {
                                    this.L$0 = e;
                                    this.label = 4;
                                    v4 = DeviceClient.access$isDeviceConnected(this.this$0, this.$adbSession, (Continuation)this);
                                    if (v4 == var7_2) {
                                        return var7_2;
                                    }
                                    ** GOTO lbl64
                                }
                            }
                            case 4: {
                                e = (Throwable)this.L$0;
                                ResultKt.throwOnFailure((Object)$result);
                                v4 = $result;
lbl64:
                                // 2 sources

                                if (Intrinsics.areEqual((Object)v4, (Object)Boxing.boxBoolean((boolean)false))) {
                                    throw new RuntimeException(this.this$0.getDeviceName() + " disconnected while copying the screen sharing agent");
                                }
                                throw new RuntimeException("Unable to copy the screen sharing agent to " + this.this$0.getDeviceName(), e);
                            }
                        }
                        return Unit.INSTANCE;
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                        var var3_3 = new /* invalid duplicate definition of identical inner class */;
                        var3_3.L$0 = value2;
                        return (Continuation)var3_3;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (Continuation)$continuation);
                if (v4 == var16_7) {
                    return var16_7;
                }
                ** GOTO lbl50
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v4 = $result;
lbl50:
                // 2 sources

                this.streamingSessionTracker.agentPushEnded();
                return Unit.INSTANCE;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private final void startAgent(Connection connection2, DeviceSelector deviceSelector, AdbSession adbSession, String socketName, Dimension maxVideoSize, int initialDisplayOrientation, boolean startVideoStream) {
        String maxSizeArg = maxVideoSize.width > 0 && maxVideoSize.height > 0 ? " --max_size=" + maxVideoSize.width + "," + maxVideoSize.height : "";
        Object orientationArg = initialDisplayOrientation == -1 ? "" : " --orientation=" + initialDisplayOrientation;
        int flags = (startVideoStream ? 1 : 0) | (this.isAudioStreamingEnabled() ? 4 : 0) | (this.shouldTurnOffDisplay() ? 2 : 0) | ((Boolean)StudioFlags.DEVICE_MIRRORING_USE_UINPUT.get() != false ? 8 : 0) | (this.deviceConfig.getDeviceType() == DeviceType.XR_HEADSET ? 16 : 0) | ((Boolean)StudioFlags.DEVICE_MIRRORING_UNICODE_TYPING.get() != false ? 32 : 0) | ((Boolean)StudioFlags.DEVICE_MIRRORING_TRACE_CLIPBOARD_SYNCHRONIZATION.get() != false ? 64 : 0);
        Object flagsArg = flags != 0 ? " --flags=" + flags : "";
        int maxBitRate = this.calculateMaxBitRate();
        Object maxBitRateArg = maxBitRate > 0 ? " --max_bit_rate=" + maxBitRate : "";
        String logLevel = (String)StudioFlags.DEVICE_MIRRORING_AGENT_LOG_LEVEL.get();
        Intrinsics.checkNotNull((Object)logLevel);
        Object logLevelArg = !StringsKt.isBlank((CharSequence)logLevel) ? " --log=" + logLevel : "";
        String codecName = (String)StudioFlags.DEVICE_MIRRORING_VIDEO_CODEC.get();
        Intrinsics.checkNotNull((Object)codecName);
        Object codecArg = !StringsKt.isBlank((CharSequence)codecName) ? " --codec=" + codecName : "";
        String preloadClause = DeviceMirroringSettings.Companion.getInstance().getTurnOffDisplayWhileMirroring() && this.deviceConfig.getFeatureLevel() == 34 ? "LD_PRELOAD=\"/apex/com.android.adbd/lib64/libadb_pairing_server.so /apex/com.android.adbd/lib64/libadb_pairing_connection.so /apex/com.android.os.statsd/lib64/libstatspull.so /apex/com.android.os.statsd/lib64/libstatssocket.so /apex/com.android.runtime/lib64/bionic/libdl_android.so /apex/com.android.i18n/lib64/libandroidicu.so /system/lib64/libandroid_servers.so\" " : "";
        String command = preloadClause + "CLASSPATH=/data/local/tmp/.studio/screen-sharing-agent.jar app_process /data/local/tmp/.studio com.android.tools.screensharing.Main --socket=" + socketName + maxSizeArg + (String)orientationArg + (String)flagsArg + (String)maxBitRateArg + (String)logLevelArg + (String)codecArg;
        new AgentHandler().startAgent(command, connection2, deviceSelector, adbSession);
    }

    private final void updateAudioStreaming() {
        block3: {
            block2: {
                if (!DeviceMirroringSettings.Companion.getInstance().getRedirectAudio()) break block2;
                AudioDecoder audioDecoder = this.getAudioDecoder();
                boolean bl = audioDecoder != null ? audioDecoder.unmute() : false;
                if (!bl) break block3;
                DeviceController deviceController = this.getDeviceController$intellij_android_streaming();
                if (deviceController != null) {
                    deviceController.sendControlMessage(new StartAudioStreamMessage());
                }
                break block3;
            }
            AudioDecoder audioDecoder = this.getAudioDecoder();
            boolean bl = audioDecoder != null ? audioDecoder.mute() : false;
            if (!bl) break block3;
            DeviceController deviceController = this.getDeviceController$intellij_android_streaming();
            if (deviceController != null) {
                deviceController.sendControlMessage(new StopAudioStreamMessage());
            }
        }
    }

    private final boolean isAudioStreamingSupported() {
        return this.deviceConfig.getFeatureLevel() >= 31;
    }

    private final boolean isAudioStreamingEnabled() {
        return this.isAudioStreamingSupported() && (DeviceMirroringSettings.Companion.getInstance().getRedirectAudio() || this.isRemoteDevice());
    }

    private final boolean shouldTurnOffDisplay() {
        return !this.isRemoteDevice() && DeviceMirroringSettings.Companion.getInstance().getTurnOffDisplayWhileMirroring() && (this.deviceConfig.getFeatureLevel() < 35 || (Boolean)StudioFlags.DEVICE_MIRRORING_B386236480_TESTING.get() != false);
    }

    private final boolean isRemoteDevice() {
        return Intrinsics.areEqual((Object)this.deviceConfig.getDeviceProperties().isRemote(), (Object)true);
    }

    private final int calculateMaxBitRate() {
        int n;
        if (this.isEmulator) {
            return 2000000;
        }
        int bitRate1 = BitRateManager.Companion.getInstance().getBitRate(this.deviceConfig.getDeviceProperties());
        Integer bitRate2 = (Integer)StudioFlags.DEVICE_MIRRORING_MAX_BIT_RATE.get();
        if (bitRate1 == 0) {
            Intrinsics.checkNotNull((Object)bitRate2);
            n = bitRate2;
        } else {
            Integer n2 = bitRate2;
            if (n2 != null && n2 == 0) {
                n = bitRate1;
            } else {
                Intrinsics.checkNotNull((Object)bitRate2);
                n = Math.min(bitRate1, bitRate2);
            }
        }
        return n;
    }

    private final void recordAbnormalAgentTermination(int exitCode2, long runDurationMillis, OutputAccumulator errors) {
        AndroidStudioEvent.Builder studioEvent = AndroidStudioEvent.newBuilder().setKind(AndroidStudioEvent.EventKind.DEVICE_MIRRORING_ABNORMAL_AGENT_TERMINATION).setDeviceMirroringAbnormalAgentTermination(DeviceMirroringAbnormalAgentTermination.newBuilder().setExitCode(exitCode2).setRunDurationMillis(runDurationMillis)).setDeviceInfo(this.deviceConfig.getDeviceProperties().getDeviceInfoProto());
        Intrinsics.checkNotNull((Object)studioEvent);
        UsageTracker.log((AndroidStudioEvent.Builder)studioEvent);
        Pair[] pairArray = new Pair[]{TuplesKt.to((Object)"exitCode", (Object)String.valueOf(exitCode2)), TuplesKt.to((Object)"runDurationMillis", (Object)String.valueOf(runDurationMillis)), TuplesKt.to((Object)"agentMessages", (Object)errors.getMessages()), TuplesKt.to((Object)"device", (Object)this.deviceConfig.getDeviceName())};
        Map fields2 = MapsKt.mapOf((Pair[])pairArray);
        GenericReport report = new GenericReport("Screen Sharing Agent termination", fields2, null, 4, null);
        try {
            StudioCrashReporter.getInstance().submit(report.asCrashReport());
        }
        catch (RuntimeException runtimeException) {
            // empty catch block
        }
    }

    private final void onDisconnection(Connection connection2) {
        if (this.connectionHolder.compareAndSet(connection2, null)) {
            Disposer.dispose((Disposable)connection2);
        }
    }

    @NotNull
    public String toString() {
        return "Mirroring client for " + this.deviceName + " (" + this.deviceSerialNumber + ")";
    }

    /*
     * Unable to fully structure code
     */
    private final Object pushFile(AdbSession var1_1, DeviceSelector var2_2, Path var3_3, String var4_4, RemoteFileMode var5_5, Continuation<? super Unit> $completion) {
        if (!($completion instanceof pushFile.1)) ** GOTO lbl-1000
        var9_7 = $completion;
        if ((var9_7.label & -2147483648) != 0) {
            var9_7.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                Object L$1;
                Object L$2;
                /* synthetic */ Object result;
                final /* synthetic */ DeviceClient this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return DeviceClient.access$pushFile(this.this$0, null, null, null, null, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var10_9 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.L$0 = $this$pushFile;
                $continuation.L$1 = device;
                $continuation.L$2 = file;
                $continuation.label = 1;
                v0 = AdbDeviceServicesKt.syncSend$default((AdbDeviceServices)$this$pushFile.getDeviceServices(), (DeviceSelector)device, (Path)file, (String)remoteFilePath, (RemoteFileMode)permissions, null, null, (int)0, (Continuation)$continuation, (int)112, null);
                ** if (v0 != var10_9) goto lbl21
lbl20:
                // 1 sources

                return var10_9;
lbl21:
                // 1 sources

                break;
            }
            case 1: {
                file = (Path)$continuation.L$2;
                device = (DeviceSelector)$continuation.L$1;
                $this$pushFile = (AdbSession)$continuation.L$0;
                try {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
                    break;
                }
                catch (Throwable e) {
                    $continuation.L$0 = device;
                    $continuation.L$1 = file;
                    $continuation.L$2 = e;
                    $continuation.label = 2;
                    v1 = this.throwIfCancellationOrDeviceDisconnected($this$pushFile, e, (Continuation<? super Unit>)$continuation);
                    if (v1 == var10_9) {
                        return var10_9;
                    }
                    ** GOTO lbl46
                }
            }
            case 2: {
                e = (Throwable)$continuation.L$2;
                file = (Path)$continuation.L$1;
                device = (DeviceSelector)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v1 = $result;
lbl46:
                // 2 sources

                throw new RuntimeException("Failed to push " + file.getFileName() + " to " + device, e);
            }
        }
        return Unit.INSTANCE;
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    private final Object throwIfCancellationOrDeviceDisconnected(AdbSession var1_1, Throwable var2_2, Continuation<? super Unit> $completion) {
        if (!($completion instanceof throwIfCancellationOrDeviceDisconnected.1)) ** GOTO lbl-1000
        var5_4 = $completion;
        if ((var5_4.label & -2147483648) != 0) {
            var5_4.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceClient this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return DeviceClient.access$throwIfCancellationOrDeviceDisconnected(this.this$0, null, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var6_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                if (throwable instanceof CancellationException) {
                    throw throwable;
                }
                $continuation.label = 1;
                v0 = this.isDeviceConnected((AdbSession)$this$throwIfCancellationOrDeviceDisconnected, (Continuation<? super Boolean>)$continuation);
                if (v0 == var6_6) {
                    return var6_6;
                }
                ** GOTO lbl23
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl23:
                // 2 sources

                if (Intrinsics.areEqual((Object)v0, (Object)Boxing.boxBoolean((boolean)false))) {
                    throw new CancellationException();
                }
                return Unit.INSTANCE;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    private final Object isDeviceConnected(AdbSession var1_1, Continuation<? super Boolean> $completion) {
        if (!($completion instanceof isDeviceConnected.1)) ** GOTO lbl-1000
        var5_3 = $completion;
        if ((var5_3.label & -2147483648) != 0) {
            var5_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceClient this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return DeviceClient.access$isDeviceConnected(this.this$0, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var6_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.label = 1;
                v0 = AdbHostServicesKt.isKnownDevice((AdbHostServices)$this$isDeviceConnected.getHostServices(), (String)this.deviceSerialNumber, (Continuation)$continuation);
                ** if (v0 != var6_5) goto lbl18
lbl17:
                // 1 sources

                return var6_5;
lbl18:
                // 1 sources

                ** GOTO lbl24
            }
            case 1: {
                try {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl24:
                    // 2 sources

                    return v0;
                }
                catch (CancellationException e) {
                    throw e;
                }
                catch (Throwable var3_7) {
                    return null;
                }
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    private final Object acceptAndEnsureClosing(SuspendingServerSocketChannel var1_1, Disposable var2_2, Continuation<? super SuspendingSocketChannel> $completion) {
        if (!($completion instanceof acceptAndEnsureClosing.1)) ** GOTO lbl-1000
        var8_4 = $completion;
        if ((var8_4.label & -2147483648) != 0) {
            var8_4.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ DeviceClient this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return DeviceClient.access$acceptAndEnsureClosing(this.this$0, null, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var9_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.L$0 = disposable;
                $continuation.label = 1;
                v0 = $this$acceptAndEnsureClosing.accept((Continuation<? super SuspendingSocketChannel>)$continuation);
                if (v0 == var9_6) {
                    return var9_6;
                }
                ** GOTO lbl22
            }
            case 1: {
                disposable = (Disposable)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl22:
                // 2 sources

                var4_7 = v0;
                it = (SuspendingSocketChannel)var4_7;
                $i$a$-also-DeviceClient$acceptAndEnsureClosing$2 = false;
                Disposer.register((Disposable)disposable, (Disposable)new DisposableCloser(it));
                return var4_7;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private static final void startAgentAndConnect$lambda$3(DeviceClient this$0, DeviceMirroringSettings it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        this$0.updateAudioStreaming();
    }

    private static final VideoStreamArbiter startVideoStream$lambda$0$0(DeviceClient this$0, int d) {
        return new VideoStreamArbiter(this$0, d);
    }

    public static final /* synthetic */ Object access$startAgentAndConnect(DeviceClient $this, Connection connection2, Dimension maxVideoSize, int initialDisplayOrientation, boolean startVideoStream, Project project, Continuation $completion) {
        return $this.startAgentAndConnect(connection2, maxVideoSize, initialDisplayOrientation, startVideoStream, project, (Continuation<? super Unit>)$completion);
    }

    public static final /* synthetic */ Object access$pushAgent(DeviceClient $this, DeviceSelector deviceSelector, AdbSession adbSession, Project project, Continuation $completion) {
        return $this.pushAgent(deviceSelector, adbSession, project, (Continuation<? super Unit>)$completion);
    }

    public static final /* synthetic */ Int2ObjectOpenHashMap access$getVideoStreams$p(DeviceClient $this) {
        return $this.videoStreams;
    }

    public static final /* synthetic */ Object access$connectChannels(DeviceClient $this, Disposable connection2, SuspendingServerSocketChannel serverSocketChannel, Continuation $completion) {
        return $this.connectChannels(connection2, serverSocketChannel, (Continuation<? super Channels>)$completion);
    }

    public static final /* synthetic */ boolean access$isAudioStreamingSupported(DeviceClient $this) {
        return $this.isAudioStreamingSupported();
    }

    public static final /* synthetic */ Object access$acceptAndReadMarker(DeviceClient $this, SuspendingServerSocketChannel $receiver, Disposable connection2, Continuation $completion) {
        return $this.acceptAndReadMarker($receiver, connection2, (Continuation<? super Deferred<Pair<SuspendingSocketChannel, Byte>>>)$completion);
    }

    public static final /* synthetic */ Object access$readChannelMarker(DeviceClient $this, SuspendingSocketChannel channel, Continuation $completion) {
        return $this.readChannelMarker(channel, (Continuation<? super Byte>)$completion);
    }

    public static final /* synthetic */ Object access$withVerboseTimeout(DeviceClient $this, long timeMillis, String timeoutMessage, Function2 block, Continuation $completion) {
        return $this.withVerboseTimeout(timeMillis, timeoutMessage, block, $completion);
    }

    public static final /* synthetic */ Object access$pushFile(DeviceClient $this, AdbSession $receiver, DeviceSelector device2, Path file, String remoteFilePath, RemoteFileMode permissions, Continuation $completion) {
        return $this.pushFile($receiver, device2, file, remoteFilePath, permissions, (Continuation<? super Unit>)$completion);
    }

    public static final /* synthetic */ Object access$isDeviceConnected(DeviceClient $this, AdbSession $receiver, Continuation $completion) {
        return $this.isDeviceConnected($receiver, (Continuation<? super Boolean>)$completion);
    }

    public static final /* synthetic */ Object access$throwIfCancellationOrDeviceDisconnected(DeviceClient $this, AdbSession $receiver, Throwable throwable, Continuation $completion) {
        return $this.throwIfCancellationOrDeviceDisconnected($receiver, throwable, (Continuation<? super Unit>)$completion);
    }

    public static final /* synthetic */ Object access$acceptAndEnsureClosing(DeviceClient $this, SuspendingServerSocketChannel $receiver, Disposable disposable, Continuation $completion) {
        return $this.acceptAndEnsureClosing($receiver, disposable, (Continuation<? super SuspendingSocketChannel>)$completion);
    }

    public static final /* synthetic */ void access$onDisconnection(DeviceClient $this, Connection connection2) {
        $this.onDisconnection(connection2);
    }

    public static final /* synthetic */ void access$recordAbnormalAgentTermination(DeviceClient $this, int exitCode2, long runDurationMillis, OutputAccumulator errors) {
        $this.recordAbnormalAgentTermination(exitCode2, runDurationMillis, errors);
    }

    public static final /* synthetic */ List access$getAgentTerminationListeners$p(DeviceClient $this) {
        return $this.agentTerminationListeners;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000D\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\b\u0082\u0004\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J&\u0010\t\u001a\u00020\n2\u0006\u0010\u000b\u001a\u00020\f2\u0006\u0010\r\u001a\u00020\u000e2\u0006\u0010\u000f\u001a\u00020\u00102\u0006\u0010\u0011\u001a\u00020\u0012J\u0018\u0010\u0013\u001a\u00020\n2\u0006\u0010\u0014\u001a\u00020\u00152\u0006\u0010\u0016\u001a\u00020\fH\u0002R\u0013\u0010\u0004\u001a\u00070\u0005\u00a2\u0006\u0002\b\u0006X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0007\u001a\u00020\bX\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0017"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$AgentHandler;", "", "<init>", "(Lcom/android/tools/idea/streaming/device/DeviceClient;)V", "log", "Lcom/intellij/openapi/diagnostic/Logger;", "Lorg/jetbrains/annotations/NotNull;", "errors", "Lcom/android/tools/idea/streaming/device/DeviceClient$OutputAccumulator;", "startAgent", "", "command", "", "connection", "Lcom/android/tools/idea/streaming/device/DeviceClient$Connection;", "deviceSelector", "Lcom/android/adblib/DeviceSelector;", "adbSession", "Lcom/android/adblib/AdbSession;", "processAgentOutput", "outputType", "Lcom/android/tools/idea/streaming/device/DeviceClient$OutputType;", "text", "intellij.android.streaming"})
    private final class AgentHandler {
        @NotNull
        private final Logger log;
        @NotNull
        private final OutputAccumulator errors;

        public AgentHandler() {
            Logger logger = Logger.getInstance((String)("ScreenSharingAgent " + DeviceClient.this.getDeviceName()));
            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
            this.log = logger;
            this.errors = new OutputAccumulator(10000, 1000L);
        }

        public final void startAgent(@NotNull String command, @NotNull Connection connection2, @NotNull DeviceSelector deviceSelector, @NotNull AdbSession adbSession) {
            Intrinsics.checkNotNullParameter((Object)command, (String)"command");
            Intrinsics.checkNotNullParameter((Object)connection2, (String)"connection");
            Intrinsics.checkNotNullParameter((Object)deviceSelector, (String)"deviceSelector");
            Intrinsics.checkNotNullParameter((Object)adbSession, (String)"adbSession");
            BuildersKt.launch$default((CoroutineScope)DeviceClient.this.clientScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(command, adbSession, deviceSelector, this, DeviceClient.this, connection2, null){
                int label;
                private /* synthetic */ Object L$0;
                final /* synthetic */ String $command;
                final /* synthetic */ AdbSession $adbSession;
                final /* synthetic */ DeviceSelector $deviceSelector;
                final /* synthetic */ AgentHandler this$0;
                final /* synthetic */ DeviceClient this$1;
                final /* synthetic */ Connection $connection;
                {
                    this.$command = $command;
                    this.$adbSession = $adbSession;
                    this.$deviceSelector = $deviceSelector;
                    this.this$0 = $receiver;
                    this.this$1 = $receiver2;
                    this.$connection = $connection;
                    super(2, $completion);
                }

                /*
                 * WARNING - void declaration
                 * Enabled force condition propagation
                 * Lifted jumps to return sites
                 */
                public final Object invokeSuspend(Object object) {
                    Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                    switch (this.label) {
                        case 0: {
                            ResultKt.throwOnFailure((Object)object);
                            CoroutineScope $this$launch = (CoroutineScope)this.L$0;
                            DeviceClientKt.access$getLogger$p().info("Executing adb shell " + this.$command);
                            long agentStartTime = System.currentTimeMillis();
                            this.label = 1;
                            Object object3 = AdbDeviceServicesKt.shellAsLines$default((AdbDeviceServices)this.$adbSession.getDeviceServices(), (DeviceSelector)this.$deviceSelector, (String)this.$command, null, null, (int)0, (int)28, null).collect(new FlowCollector(this.this$0, this.this$1, this.$connection, agentStartTime, this.$adbSession, this.$deviceSelector, $this$launch){
                                final /* synthetic */ AgentHandler this$0;
                                final /* synthetic */ DeviceClient this$1;
                                final /* synthetic */ Connection $connection;
                                final /* synthetic */ long $agentStartTime;
                                final /* synthetic */ AdbSession $adbSession;
                                final /* synthetic */ DeviceSelector $deviceSelector;
                                final /* synthetic */ CoroutineScope $$this$launch;
                                {
                                    this.this$0 = $receiver;
                                    this.this$1 = $receiver2;
                                    this.$connection = $connection;
                                    this.$agentStartTime = $agentStartTime;
                                    this.$adbSession = $adbSession;
                                    this.$deviceSelector = $deviceSelector;
                                    this.$$this$launch = $$this$launch;
                                }

                                public final Object emit(ShellCommandOutputElement it, Continuation<? super Unit> $completion) {
                                    ShellCommandOutputElement shellCommandOutputElement = it;
                                    if (shellCommandOutputElement instanceof ShellCommandOutputElement.StdoutLine) {
                                        AgentHandler.access$processAgentOutput(this.this$0, OutputType.STDOUT, ((Object)StringsKt.trimEnd((CharSequence)((ShellCommandOutputElement.StdoutLine)it).getContents())).toString());
                                    } else if (shellCommandOutputElement instanceof ShellCommandOutputElement.StderrLine) {
                                        AgentHandler.access$processAgentOutput(this.this$0, OutputType.STDERR, ((Object)StringsKt.trimEnd((CharSequence)((ShellCommandOutputElement.StderrLine)it).getContents())).toString());
                                    } else if (shellCommandOutputElement instanceof ShellCommandOutputElement.ExitCode) {
                                        DeviceClient.access$onDisconnection(this.this$1, this.$connection);
                                        if (((ShellCommandOutputElement.ExitCode)it).getExitCode() == 0) {
                                            AgentHandler.access$getLog$p(this.this$0).info("terminated");
                                        } else {
                                            AgentHandler.access$getLog$p(this.this$0).warn("terminated with code " + ((ShellCommandOutputElement.ExitCode)it).getExitCode());
                                            DeviceClient.access$recordAbnormalAgentTermination(this.this$1, ((ShellCommandOutputElement.ExitCode)it).getExitCode(), System.currentTimeMillis() - this.$agentStartTime, AgentHandler.access$getErrors$p(this.this$0));
                                            AgentLogSaver.INSTANCE.saveLog(this.$adbSession, this.$deviceSelector);
                                        }
                                        for (AgentTerminationListener listener2 : DeviceClient.access$getAgentTerminationListeners$p(this.this$1)) {
                                            listener2.agentTerminated(((ShellCommandOutputElement.ExitCode)it).getExitCode());
                                        }
                                        CoroutineScopeKt.cancel$default((CoroutineScope)this.$$this$launch, null, (int)1, null);
                                    } else {
                                        throw new NoWhenBranchMatchedException();
                                    }
                                    return Unit.INSTANCE;
                                }
                            }, (Continuation)this);
                            if (object3 != object2) return Unit.INSTANCE;
                            return object2;
                        }
                        case 1: {
                            Object object4;
                            void $result;
                            Object object3;
                            try {
                                ResultKt.throwOnFailure((Object)$result);
                                object3 = $result;
                                return Unit.INSTANCE;
                            }
                            catch (EOFException agentStartTime) {
                                AgentHandler.access$getLog$p(this.this$0).info("device disconnected");
                                DeviceClient.access$onDisconnection(this.this$1, this.$connection);
                                for (AgentTerminationListener listener2 : DeviceClient.access$getAgentTerminationListeners$p(this.this$1)) {
                                    listener2.deviceDisconnected();
                                }
                                return Unit.INSTANCE;
                            }
                            catch (Throwable e) {
                                DeviceClient.access$onDisconnection(this.this$1, this.$connection);
                                this.L$0 = e;
                                this.label = 2;
                                object4 = DeviceClient.access$throwIfCancellationOrDeviceDisconnected(this.this$1, this.$adbSession, e, (Continuation)this);
                                if (object4 != object2) throw new RuntimeException("Command \"" + this.$command + "\" failed", e);
                                return object2;
                            }
                        }
                        case 2: {
                            void $result;
                            Throwable e = (Throwable)this.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            Object object4 = $result;
                            throw new RuntimeException("Command \"" + this.$command + "\" failed", e);
                        }
                    }
                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                }

                public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                    var var3_3 = new /* invalid duplicate definition of identical inner class */;
                    var3_3.L$0 = value2;
                    return (Continuation)var3_3;
                }

                public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }
            }), (int)3, null);
        }

        private final void processAgentOutput(OutputType outputType, String text2) {
            if (!StringsKt.isBlank((CharSequence)text2)) {
                String string;
                boolean notification = StringsKt.startsWith$default((String)text2, (String)"NOTIFICATION ", (boolean)false, (int)2, null);
                if (notification) {
                    String string2 = text2.substring(13);
                    string = string2;
                    Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"substring(...)");
                } else {
                    string = text2;
                }
                String message = ((Object)StringsKt.trimEnd((CharSequence)string)).toString();
                NotificationType notificationType = null;
                switch (WhenMappings.$EnumSwitchMapping$0[outputType.ordinal()]) {
                    case 1: {
                        this.log.info(message);
                        notificationType = NotificationType.INFORMATION;
                        break;
                    }
                    case 2: {
                        this.log.warn(message);
                        if (!notification) {
                            this.errors.addMessage(message);
                        }
                        notificationType = NotificationType.WARNING;
                        break;
                    }
                    default: {
                        throw new NoWhenBranchMatchedException();
                    }
                }
                if (notification) {
                    StreamingConstants.getRUNNING_DEVICES_NOTIFICATION_GROUP().createNotification(StreamingUtilsKt.htmlEscaped(DeviceClient.this.getDeviceName()), StreamingUtilsKt.htmlEscaped(message), notificationType).notify(null);
                }
            }
        }

        public static final /* synthetic */ void access$processAgentOutput(AgentHandler $this, OutputType outputType, String text2) {
            $this.processAgentOutput(outputType, text2);
        }

        public static final /* synthetic */ Logger access$getLog$p(AgentHandler $this) {
            return $this.log;
        }

        public static final /* synthetic */ OutputAccumulator access$getErrors$p(AgentHandler $this) {
            return $this.errors;
        }

        @Metadata(mv={2, 0, 0}, k=3, xi=48)
        public static final class WhenMappings {
            public static final /* synthetic */ int[] $EnumSwitchMapping$0;

            static {
                int[] nArray = new int[OutputType.values().length];
                try {
                    nArray[OutputType.STDOUT.ordinal()] = 1;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[OutputType.STDERR.ordinal()] = 2;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                $EnumSwitchMapping$0 = nArray;
            }
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\bf\u0018\u00002\u00020\u0001J\u0010\u0010\u0002\u001a\u00020\u00032\u0006\u0010\u0004\u001a\u00020\u0005H&J\b\u0010\u0006\u001a\u00020\u0003H&\u00a8\u0006\u0007\u00c0\u0006\u0003"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$AgentTerminationListener;", "", "agentTerminated", "", "exitCode", "", "deviceDisconnected", "intellij.android.streaming"})
    public static interface AgentTerminationListener {
        public void agentTerminated(int var1);

        public void deviceDisconnected();
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0011\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u0082\b\u0018\u00002\u00020\u0001B!\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\b\u0010\u0004\u001a\u0004\u0018\u00010\u0003\u0012\u0006\u0010\u0005\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0006\u0010\u0007J\t\u0010\u0010\u001a\u00020\u0003H\u00c6\u0003J\u000b\u0010\u0011\u001a\u0004\u0018\u00010\u0003H\u00c6\u0003J\t\u0010\u0012\u001a\u00020\u0003H\u00c6\u0003J)\u0010\u0013\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\n\b\u0002\u0010\u0004\u001a\u0004\u0018\u00010\u00032\b\b\u0002\u0010\u0005\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\u0014\u001a\u00020\u00152\b\u0010\u0016\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0017\u001a\u00020\u0018H\u00d6\u0081\u0004J\n\u0010\u0019\u001a\u00020\u001aH\u00d6\u0081\u0004R\u001a\u0010\u0002\u001a\u00020\u0003X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\b\u0010\t\"\u0004\b\n\u0010\u000bR\u001c\u0010\u0004\u001a\u0004\u0018\u00010\u0003X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\f\u0010\t\"\u0004\b\r\u0010\u000bR\u001a\u0010\u0005\u001a\u00020\u0003X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u000e\u0010\t\"\u0004\b\u000f\u0010\u000b\u00a8\u0006\u001b"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$Channels;", "", "videoChannel", "Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;", "audioChannel", "controlChannel", "<init>", "(Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;)V", "getVideoChannel", "()Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;", "setVideoChannel", "(Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;)V", "getAudioChannel", "setAudioChannel", "getControlChannel", "setControlChannel", "component1", "component2", "component3", "copy", "equals", "", "other", "hashCode", "", "toString", "", "intellij.android.streaming"})
    private static final class Channels {
        @NotNull
        private SuspendingSocketChannel videoChannel;
        @Nullable
        private SuspendingSocketChannel audioChannel;
        @NotNull
        private SuspendingSocketChannel controlChannel;

        public Channels(@NotNull SuspendingSocketChannel videoChannel, @Nullable SuspendingSocketChannel audioChannel, @NotNull SuspendingSocketChannel controlChannel) {
            Intrinsics.checkNotNullParameter((Object)videoChannel, (String)"videoChannel");
            Intrinsics.checkNotNullParameter((Object)controlChannel, (String)"controlChannel");
            this.videoChannel = videoChannel;
            this.audioChannel = audioChannel;
            this.controlChannel = controlChannel;
        }

        @NotNull
        public final SuspendingSocketChannel getVideoChannel() {
            return this.videoChannel;
        }

        public final void setVideoChannel(@NotNull SuspendingSocketChannel suspendingSocketChannel) {
            Intrinsics.checkNotNullParameter((Object)suspendingSocketChannel, (String)"<set-?>");
            this.videoChannel = suspendingSocketChannel;
        }

        @Nullable
        public final SuspendingSocketChannel getAudioChannel() {
            return this.audioChannel;
        }

        public final void setAudioChannel(@Nullable SuspendingSocketChannel suspendingSocketChannel) {
            this.audioChannel = suspendingSocketChannel;
        }

        @NotNull
        public final SuspendingSocketChannel getControlChannel() {
            return this.controlChannel;
        }

        public final void setControlChannel(@NotNull SuspendingSocketChannel suspendingSocketChannel) {
            Intrinsics.checkNotNullParameter((Object)suspendingSocketChannel, (String)"<set-?>");
            this.controlChannel = suspendingSocketChannel;
        }

        @NotNull
        public final SuspendingSocketChannel component1() {
            return this.videoChannel;
        }

        @Nullable
        public final SuspendingSocketChannel component2() {
            return this.audioChannel;
        }

        @NotNull
        public final SuspendingSocketChannel component3() {
            return this.controlChannel;
        }

        @NotNull
        public final Channels copy(@NotNull SuspendingSocketChannel videoChannel, @Nullable SuspendingSocketChannel audioChannel, @NotNull SuspendingSocketChannel controlChannel) {
            Intrinsics.checkNotNullParameter((Object)videoChannel, (String)"videoChannel");
            Intrinsics.checkNotNullParameter((Object)controlChannel, (String)"controlChannel");
            return new Channels(videoChannel, audioChannel, controlChannel);
        }

        public static /* synthetic */ Channels copy$default(Channels channels, SuspendingSocketChannel suspendingSocketChannel, SuspendingSocketChannel suspendingSocketChannel2, SuspendingSocketChannel suspendingSocketChannel3, int n, Object object) {
            if ((n & 1) != 0) {
                suspendingSocketChannel = channels.videoChannel;
            }
            if ((n & 2) != 0) {
                suspendingSocketChannel2 = channels.audioChannel;
            }
            if ((n & 4) != 0) {
                suspendingSocketChannel3 = channels.controlChannel;
            }
            return channels.copy(suspendingSocketChannel, suspendingSocketChannel2, suspendingSocketChannel3);
        }

        @NotNull
        public String toString() {
            return "Channels(videoChannel=" + this.videoChannel + ", audioChannel=" + this.audioChannel + ", controlChannel=" + this.controlChannel + ")";
        }

        public int hashCode() {
            int result2 = this.videoChannel.hashCode();
            result2 = result2 * 31 + (this.audioChannel == null ? 0 : this.audioChannel.hashCode());
            result2 = result2 * 31 + this.controlChannel.hashCode();
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof Channels)) {
                return false;
            }
            Channels channels = (Channels)other;
            if (!Intrinsics.areEqual((Object)this.videoChannel, (Object)channels.videoChannel)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.audioChannel, (Object)channels.audioChannel)) {
                return false;
            }
            return Intrinsics.areEqual((Object)this.controlChannel, (Object)channels.controlChannel);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000.\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u000b\n\u0002\u0010\u000b\n\u0002\b\u0005\n\u0002\u0010\u0002\n\u0002\b\u0003\b\u0002\u0018\u00002\u00020\u0001B'\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u0012\u0006\u0010\b\u001a\u00020\u0007\u00a2\u0006\u0004\b\t\u0010\nJ\u000e\u0010\u0018\u001a\u00020\u0019H\u0086@\u00a2\u0006\u0002\u0010\u001aJ\u000e\u0010\u001b\u001a\u00020\u0019H\u0096@\u00a2\u0006\u0002\u0010\u001aR\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000b\u0010\fR\u0011\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000eR\u0011\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000f\u0010\u0010R\u0011\u0010\b\u001a\u00020\u0007\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0011\u0010\u0010R\u001a\u0010\u0012\u001a\u00020\u0013X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0014\u0010\u0015\"\u0004\b\u0016\u0010\u0017\u00a8\u0006\u001c"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$ClosableReverseForwarding;", "Lcom/android/tools/idea/streaming/device/SuspendingCloseable;", "deviceSelector", "Lcom/android/adblib/DeviceSelector;", "adbSession", "Lcom/android/adblib/AdbSession;", "deviceSocket", "Lcom/android/adblib/SocketSpec;", "localSocket", "<init>", "(Lcom/android/adblib/DeviceSelector;Lcom/android/adblib/AdbSession;Lcom/android/adblib/SocketSpec;Lcom/android/adblib/SocketSpec;)V", "getDeviceSelector", "()Lcom/android/adblib/DeviceSelector;", "getAdbSession", "()Lcom/android/adblib/AdbSession;", "getDeviceSocket", "()Lcom/android/adblib/SocketSpec;", "getLocalSocket", "opened", "", "getOpened", "()Z", "setOpened", "(Z)V", "startForwarding", "", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "close", "intellij.android.streaming"})
    private static final class ClosableReverseForwarding
    implements SuspendingCloseable {
        @NotNull
        private final DeviceSelector deviceSelector;
        @NotNull
        private final AdbSession adbSession;
        @NotNull
        private final SocketSpec deviceSocket;
        @NotNull
        private final SocketSpec localSocket;
        private boolean opened;

        public ClosableReverseForwarding(@NotNull DeviceSelector deviceSelector, @NotNull AdbSession adbSession, @NotNull SocketSpec deviceSocket, @NotNull SocketSpec localSocket) {
            Intrinsics.checkNotNullParameter((Object)deviceSelector, (String)"deviceSelector");
            Intrinsics.checkNotNullParameter((Object)adbSession, (String)"adbSession");
            Intrinsics.checkNotNullParameter((Object)deviceSocket, (String)"deviceSocket");
            Intrinsics.checkNotNullParameter((Object)localSocket, (String)"localSocket");
            this.deviceSelector = deviceSelector;
            this.adbSession = adbSession;
            this.deviceSocket = deviceSocket;
            this.localSocket = localSocket;
        }

        @NotNull
        public final DeviceSelector getDeviceSelector() {
            return this.deviceSelector;
        }

        @NotNull
        public final AdbSession getAdbSession() {
            return this.adbSession;
        }

        @NotNull
        public final SocketSpec getDeviceSocket() {
            return this.deviceSocket;
        }

        @NotNull
        public final SocketSpec getLocalSocket() {
            return this.localSocket;
        }

        public final boolean getOpened() {
            return this.opened;
        }

        public final void setOpened(boolean bl) {
            this.opened = bl;
        }

        /*
         * Unable to fully structure code
         */
        @Nullable
        public final Object startForwarding(@NotNull Continuation<? super Unit> $completion) {
            if (!($completion instanceof startForwarding.1)) ** GOTO lbl-1000
            var3_2 = $completion;
            if ((var3_2.label & -2147483648) != 0) {
                var3_2.label -= -2147483648;
            } else lbl-1000:
            // 2 sources

            {
                $continuation = new ContinuationImpl(this, $completion){
                    /* synthetic */ Object result;
                    final /* synthetic */ ClosableReverseForwarding this$0;
                    int label;
                    {
                        this.this$0 = this$0;
                        super($completion);
                    }

                    @Nullable
                    public final Object invokeSuspend(@NotNull Object $result) {
                        this.result = $result;
                        this.label |= Integer.MIN_VALUE;
                        return this.this$0.startForwarding((Continuation<? super Unit>)((Continuation)this));
                    }
                };
            }
            $result = $continuation.result;
            var4_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
            switch ($continuation.label) {
                case 0: {
                    ResultKt.throwOnFailure((Object)$result);
                    $continuation.label = 1;
                    v0 = this.adbSession.getDeviceServices().reverseForward(this.deviceSelector, this.deviceSocket, this.localSocket, true, (Continuation)$continuation);
                    if (v0 == var4_4) {
                        return var4_4;
                    }
                    ** GOTO lbl20
                }
                case 1: {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl20:
                    // 2 sources

                    this.opened = true;
                    return Unit.INSTANCE;
                }
            }
            throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
        }

        @Override
        @Nullable
        public Object close(@NotNull Continuation<? super Unit> $completion) {
            if (this.opened) {
                this.opened = false;
                Object object = this.adbSession.getDeviceServices().reverseKillForward(this.deviceSelector, this.deviceSocket, $completion);
                if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                    return object;
                }
                return Unit.INSTANCE;
            }
            return Unit.INSTANCE;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\u0010\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u0006\b\u0002\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0001\u00a2\u0006\u0004\b\u0003\u0010\u0004J\b\u0010\u001c\u001a\u00020\u0007H\u0016R\u0017\u0010\u0005\u001a\b\u0012\u0004\u0012\u00020\u00070\u0006\u00a2\u0006\b\n\u0000\u001a\u0004\b\b\u0010\tR\u001c\u0010\n\u001a\u0004\u0018\u00010\u000bX\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\f\u0010\r\"\u0004\b\u000e\u0010\u000fR\u001c\u0010\u0010\u001a\u0004\u0018\u00010\u0011X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0012\u0010\u0013\"\u0004\b\u0014\u0010\u0015R\u001c\u0010\u0016\u001a\u0004\u0018\u00010\u0017X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0018\u0010\u0019\"\u0004\b\u001a\u0010\u001b\u00a8\u0006\u001d"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$Connection;", "Lcom/intellij/openapi/Disposable;", "disposableParent", "<init>", "(Lcom/intellij/openapi/Disposable;)V", "established", "Lkotlinx/coroutines/CompletableDeferred;", "", "getEstablished", "()Lkotlinx/coroutines/CompletableDeferred;", "deviceController", "Lcom/android/tools/idea/streaming/device/DeviceController;", "getDeviceController", "()Lcom/android/tools/idea/streaming/device/DeviceController;", "setDeviceController", "(Lcom/android/tools/idea/streaming/device/DeviceController;)V", "videoDecoder", "Lcom/android/tools/idea/streaming/device/VideoDecoder;", "getVideoDecoder", "()Lcom/android/tools/idea/streaming/device/VideoDecoder;", "setVideoDecoder", "(Lcom/android/tools/idea/streaming/device/VideoDecoder;)V", "audioDecoder", "Lcom/android/tools/idea/streaming/device/AudioDecoder;", "getAudioDecoder", "()Lcom/android/tools/idea/streaming/device/AudioDecoder;", "setAudioDecoder", "(Lcom/android/tools/idea/streaming/device/AudioDecoder;)V", "dispose", "intellij.android.streaming"})
    private static final class Connection
    implements Disposable {
        @NotNull
        private final CompletableDeferred<Unit> established;
        @Nullable
        private volatile DeviceController deviceController;
        @Nullable
        private volatile VideoDecoder videoDecoder;
        @Nullable
        private volatile AudioDecoder audioDecoder;

        public Connection(@NotNull Disposable disposableParent) {
            Intrinsics.checkNotNullParameter((Object)disposableParent, (String)"disposableParent");
            this.established = CompletableDeferredKt.CompletableDeferred$default(null, (int)1, null);
            Disposer.register((Disposable)disposableParent, (Disposable)this);
        }

        @NotNull
        public final CompletableDeferred<Unit> getEstablished() {
            return this.established;
        }

        @Nullable
        public final DeviceController getDeviceController() {
            return this.deviceController;
        }

        public final void setDeviceController(@Nullable DeviceController deviceController) {
            this.deviceController = deviceController;
        }

        @Nullable
        public final VideoDecoder getVideoDecoder() {
            return this.videoDecoder;
        }

        public final void setVideoDecoder(@Nullable VideoDecoder videoDecoder) {
            this.videoDecoder = videoDecoder;
        }

        @Nullable
        public final AudioDecoder getAudioDecoder() {
            return this.audioDecoder;
        }

        public final void setAudioDecoder(@Nullable AudioDecoder audioDecoder) {
            this.audioDecoder = audioDecoder;
        }

        public void dispose() {
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\b\u0002\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\b\u0010\u0006\u001a\u00020\u0007H\u0016R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\b"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$DisposableCloser;", "Lcom/intellij/openapi/Disposable;", "channel", "Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;", "<init>", "(Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;)V", "dispose", "", "intellij.android.streaming"})
    private static final class DisposableCloser
    implements Disposable {
        @NotNull
        private final SuspendingSocketChannel channel;

        public DisposableCloser(@NotNull SuspendingSocketChannel channel) {
            Intrinsics.checkNotNullParameter((Object)channel, (String)"channel");
            this.channel = channel;
        }

        public void dispose() {
            BuildersKt.launch$default((CoroutineScope)CoroutineScopeKt.CoroutineScope((CoroutineContext)((CoroutineContext)Dispatchers.getIO())), null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
                int label;
                final /* synthetic */ DisposableCloser this$0;
                {
                    this.this$0 = $receiver;
                    super(2, $completion);
                }

                /*
                 * WARNING - void declaration
                 * Enabled force condition propagation
                 * Lifted jumps to return sites
                 */
                public final Object invokeSuspend(Object object) {
                    Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                    switch (this.label) {
                        case 0: {
                            ResultKt.throwOnFailure((Object)object);
                            this.label = 1;
                            Object object3 = DisposableCloser.access$getChannel$p(this.this$0).close((Continuation<Unit>)((Continuation)this));
                            if (object3 != object2) return Unit.INSTANCE;
                            return object2;
                        }
                        case 1: {
                            Object object3;
                            try {
                                void $result;
                                ResultKt.throwOnFailure((Object)$result);
                                object3 = $result;
                                return Unit.INSTANCE;
                            }
                            catch (IOException e) {
                                DeviceClientKt.access$getLogger$p().warn((Throwable)e);
                            }
                            return Unit.INSTANCE;
                        }
                    }
                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                }

                public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                    return (Continuation)new /* invalid duplicate definition of identical inner class */;
                }

                public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }
            }), (int)3, null);
        }

        public static final /* synthetic */ SuspendingSocketChannel access$getChannel$p(DisposableCloser $this) {
            return $this.channel;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00002\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0010\t\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0006\b\u0002\u0018\u00002\u00020\u0001:\u0001\u0014B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\u000e\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u000fJ\u0006\u0010\u0010\u001a\u00020\u000fJ\u0018\u0010\u0011\u001a\u00020\r2\u0006\u0010\u0012\u001a\u00020\u00032\u0006\u0010\u0013\u001a\u00020\u0005H\u0002R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\b\u001a\b\u0012\u0004\u0012\u00020\n0\tX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u000b\u001a\u00020\u0003X\u0082\u000e\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0015"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$OutputAccumulator;", "", "maxSize", "", "maxAgeMillis", "", "<init>", "(IJ)V", "messages", "Lkotlin/collections/ArrayDeque;", "Lcom/android/tools/idea/streaming/device/DeviceClient$OutputAccumulator$Message;", "totalSize", "addMessage", "", "text", "", "getMessages", "prune", "size", "time", "Message", "intellij.android.streaming"})
    private static final class OutputAccumulator {
        private final int maxSize;
        private final long maxAgeMillis;
        @NotNull
        private final ArrayDeque<Message> messages;
        private int totalSize;

        public OutputAccumulator(int maxSize, long maxAgeMillis) {
            this.maxSize = maxSize;
            this.maxAgeMillis = maxAgeMillis;
            this.messages = new ArrayDeque();
        }

        public final void addMessage(@NotNull String text2) {
            Intrinsics.checkNotNullParameter((Object)text2, (String)"text");
            long time2 = System.currentTimeMillis();
            this.prune(this.maxSize - text2.length(), time2);
            this.messages.add((Object)new Message(time2, text2));
            this.totalSize += text2.length();
        }

        @NotNull
        public final String getMessages() {
            this.prune(this.maxSize, System.currentTimeMillis());
            return CollectionsKt.joinToString$default((Iterable)((Iterable)this.messages), (CharSequence)"\n", null, null, (int)0, null, (Function1)((Function1)getMessages.1.INSTANCE), (int)30, null);
        }

        private final void prune(int size, long time2) {
            long cutoff = time2 - this.maxAgeMillis;
            while (this.totalSize > size || !((Collection)this.messages).isEmpty() && ((Message)this.messages.first()).getTimestamp() < cutoff) {
                this.totalSize -= ((Message)this.messages.removeFirst()).getText().length();
            }
        }

        @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000(\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\t\n\u0000\n\u0002\u0010\u000e\n\u0002\b\n\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0002\b\u0082\b\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\t\u0010\f\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\r\u001a\u00020\u0005H\u00c6\u0003J\u001d\u0010\u000e\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u0005H\u00c6\u0001J\u0014\u0010\u000f\u001a\u00020\u00102\b\u0010\u0011\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0012\u001a\u00020\u0013H\u00d6\u0081\u0004J\n\u0010\u0014\u001a\u00020\u0005H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\b\u0010\tR\u0011\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000b\u00a8\u0006\u0015"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$OutputAccumulator$Message;", "", "timestamp", "", "text", "", "<init>", "(JLjava/lang/String;)V", "getTimestamp", "()J", "getText", "()Ljava/lang/String;", "component1", "component2", "copy", "equals", "", "other", "hashCode", "", "toString", "intellij.android.streaming"})
        private static final class Message {
            private final long timestamp;
            @NotNull
            private final String text;

            public Message(long timestamp, @NotNull String text2) {
                Intrinsics.checkNotNullParameter((Object)text2, (String)"text");
                this.timestamp = timestamp;
                this.text = text2;
            }

            public final long getTimestamp() {
                return this.timestamp;
            }

            @NotNull
            public final String getText() {
                return this.text;
            }

            public final long component1() {
                return this.timestamp;
            }

            @NotNull
            public final String component2() {
                return this.text;
            }

            @NotNull
            public final Message copy(long timestamp, @NotNull String text2) {
                Intrinsics.checkNotNullParameter((Object)text2, (String)"text");
                return new Message(timestamp, text2);
            }

            public static /* synthetic */ Message copy$default(Message message, long l, String string, int n, Object object) {
                if ((n & 1) != 0) {
                    l = message.timestamp;
                }
                if ((n & 2) != 0) {
                    string = message.text;
                }
                return message.copy(l, string);
            }

            @NotNull
            public String toString() {
                return "Message(timestamp=" + this.timestamp + ", text=" + this.text + ")";
            }

            public int hashCode() {
                int result2 = Long.hashCode(this.timestamp);
                result2 = result2 * 31 + this.text.hashCode();
                return result2;
            }

            public boolean equals(@Nullable Object other) {
                if (this == other) {
                    return true;
                }
                if (!(other instanceof Message)) {
                    return false;
                }
                Message message = (Message)other;
                if (this.timestamp != message.timestamp) {
                    return false;
                }
                return Intrinsics.areEqual((Object)this.text, (Object)message.text);
            }
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\f\n\u0002\u0018\u0002\n\u0002\u0010\u0010\n\u0002\b\u0005\b\u0086\u0081\u0002\u0018\u00002\b\u0012\u0004\u0012\u00020\u00000\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003j\u0002\b\u0004j\u0002\b\u0005\u00a8\u0006\u0006"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$OutputType;", "", "<init>", "(Ljava/lang/String;I)V", "STDOUT", "STDERR", "intellij.android.streaming"})
    public static final class OutputType
    extends Enum<OutputType> {
        public static final /* enum */ OutputType STDOUT = new OutputType();
        public static final /* enum */ OutputType STDERR = new OutputType();
        private static final /* synthetic */ OutputType[] $VALUES;
        private static final /* synthetic */ EnumEntries $ENTRIES;

        public static OutputType[] values() {
            return (OutputType[])$VALUES.clone();
        }

        public static OutputType valueOf(String value2) {
            return Enum.valueOf(OutputType.class, value2);
        }

        @NotNull
        public static EnumEntries<OutputType> getEntries() {
            return $ENTRIES;
        }

        static {
            $VALUES = outputTypeArray = new OutputType[]{OutputType.STDOUT, OutputType.STDERR};
            $ENTRIES = EnumEntriesKt.enumEntries((Enum[])$VALUES);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00000\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010%\n\u0002\b\u0002\n\u0002\u0010\u0002\n\u0002\b\u0004\n\u0002\u0010\u000b\n\u0000\b\u0082\u0004\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005B!\b\u0016\u0012\u0006\u0010\u0006\u001a\u00020\u0001\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0007\u001a\u00020\b\u00a2\u0006\u0004\b\u0004\u0010\tJ\u0016\u0010\r\u001a\u00020\u000e2\u0006\u0010\u0006\u001a\u00020\u00012\u0006\u0010\u0007\u001a\u00020\bJ\u000e\u0010\u000f\u001a\u00020\u000e2\u0006\u0010\u0006\u001a\u00020\u0001J\u0016\u0010\u0010\u001a\u00020\u000e2\u0006\u0010\u0006\u001a\u00020\u00012\u0006\u0010\u0007\u001a\u00020\bJ\b\u0010\u0011\u001a\u00020\u000eH\u0002J\u0006\u0010\u0012\u001a\u00020\u0013R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010\n\u001a\u000e\u0012\u0004\u0012\u00020\u0001\u0012\u0004\u0012\u00020\b0\u000bX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\f\u001a\u00020\bX\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0014"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceClient$VideoStreamArbiter;", "", "displayId", "", "<init>", "(Lcom/android/tools/idea/streaming/device/DeviceClient;I)V", "requester", "maxOutputSize", "Ljava/awt/Dimension;", "(Lcom/android/tools/idea/streaming/device/DeviceClient;Ljava/lang/Object;ILjava/awt/Dimension;)V", "requestedVideoResolutions", "", "currentSize", "startVideoStream", "", "stopVideoStream", "setMaxVideoResolution", "sendUpdatedVideoSize", "isEmpty", "", "intellij.android.streaming"})
    private final class VideoStreamArbiter {
        private final int displayId;
        @NotNull
        private final Map<Object, Dimension> requestedVideoResolutions;
        @NotNull
        private final Dimension currentSize;
        final /* synthetic */ DeviceClient this$0;

        public VideoStreamArbiter(DeviceClient this$0, int displayId) {
            this.this$0 = this$0;
            this.displayId = displayId;
            this.requestedVideoResolutions = new LinkedHashMap();
            this.currentSize = new Dimension();
        }

        public VideoStreamArbiter(@NotNull DeviceClient this$0, Object requester, @NotNull int displayId, Dimension maxOutputSize) {
            Intrinsics.checkNotNullParameter((Object)requester, (String)"requester");
            Intrinsics.checkNotNullParameter((Object)maxOutputSize, (String)"maxOutputSize");
            this(this$0, displayId);
            this.requestedVideoResolutions.put(requester, maxOutputSize);
        }

        public final void startVideoStream(@NotNull Object requester, @NotNull Dimension maxOutputSize) {
            Intrinsics.checkNotNullParameter((Object)requester, (String)"requester");
            Intrinsics.checkNotNullParameter((Object)maxOutputSize, (String)"maxOutputSize");
            if (this.requestedVideoResolutions.isEmpty()) {
                this.requestedVideoResolutions.put(requester, maxOutputSize);
                this.currentSize.setSize(maxOutputSize);
                VideoDecoder videoDecoder = this.this$0.getVideoDecoder();
                boolean bl = videoDecoder != null ? videoDecoder.enableDecodingForDisplay(this.displayId) : false;
                if (bl) {
                    DeviceController deviceController = this.this$0.getDeviceController$intellij_android_streaming();
                    if (deviceController != null) {
                        deviceController.sendControlMessage(new StartVideoStreamMessage(this.displayId, maxOutputSize));
                    }
                }
            } else {
                this.requestedVideoResolutions.put(requester, maxOutputSize);
                this.sendUpdatedVideoSize();
            }
        }

        public final void stopVideoStream(@NotNull Object requester) {
            Intrinsics.checkNotNullParameter((Object)requester, (String)"requester");
            this.requestedVideoResolutions.remove(requester);
            if (this.requestedVideoResolutions.isEmpty()) {
                this.currentSize.setSize(0, 0);
                VideoDecoder videoDecoder = this.this$0.getVideoDecoder();
                boolean bl = videoDecoder != null ? videoDecoder.disableDecodingForDisplay(this.displayId) : false;
                if (bl) {
                    DeviceController deviceController = this.this$0.getDeviceController$intellij_android_streaming();
                    if (deviceController != null) {
                        deviceController.sendControlMessage(new StopVideoStreamMessage(this.displayId));
                    }
                    if (this.displayId == SdkConstants.PRIMARY_DISPLAY_ID) {
                        this.this$0.getStreamingSessionTracker$intellij_android_streaming().streamingEnded();
                    }
                }
            } else {
                this.sendUpdatedVideoSize();
            }
        }

        public final void setMaxVideoResolution(@NotNull Object requester, @NotNull Dimension maxOutputSize) {
            Intrinsics.checkNotNullParameter((Object)requester, (String)"requester");
            Intrinsics.checkNotNullParameter((Object)maxOutputSize, (String)"maxOutputSize");
            if (this.requestedVideoResolutions.replace(requester, maxOutputSize) != null) {
                this.sendUpdatedVideoSize();
            }
        }

        private final void sendUpdatedVideoSize() {
            block3: {
                int width = 0;
                int height = 0;
                for (Dimension size : this.requestedVideoResolutions.values()) {
                    if (width < size.width) {
                        width = size.width;
                    }
                    if (height >= size.height) continue;
                    height = size.height;
                }
                if (width == this.currentSize.width && height == this.currentSize.height) {
                    return;
                }
                this.currentSize.setSize(width, height);
                DeviceController deviceController = this.this$0.getDeviceController$intellij_android_streaming();
                if (deviceController == null) break block3;
                deviceController.sendControlMessage(new SetMaxVideoResolutionMessage(this.displayId, this.currentSize));
            }
        }

        public final boolean isEmpty() {
            return this.requestedVideoResolutions.isEmpty();
        }
    }
}

