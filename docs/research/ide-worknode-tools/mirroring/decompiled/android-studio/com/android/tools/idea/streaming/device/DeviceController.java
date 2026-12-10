/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.annotations.concurrency.AnyThread
 *  com.android.tools.idea.concurrency.CoroutineUtilsKt
 *  com.android.tools.idea.flags.StudioFlags
 *  com.android.tools.idea.io.grpc.Status
 *  com.android.tools.idea.io.grpc.StatusRuntimeException
 *  com.android.utils.Base128InputStream
 *  com.android.utils.Base128OutputStream
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  com.intellij.util.containers.ContainerUtil
 *  it.unimi.dsi.fastutil.ints.Int2ObjectOpenHashMap
 *  it.unimi.dsi.fastutil.objects.ObjectCollection
 *  it.unimi.dsi.fastutil.objects.ObjectIterator
 *  kotlin.Metadata
 *  kotlin.Result
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.Boxing
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.coroutines.jvm.internal.DebugProbesKt
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CancellableContinuation
 *  kotlinx.coroutines.CancellableContinuation$DefaultImpls
 *  kotlinx.coroutines.CancellableContinuationImpl
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.CoroutineScopeKt
 *  kotlinx.coroutines.Dispatchers
 *  kotlinx.coroutines.SupervisorKt
 *  kotlinx.coroutines.TimeoutCancellationException
 *  kotlinx.coroutines.TimeoutKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.tools.idea.streaming.device;

import com.android.annotations.concurrency.AnyThread;
import com.android.tools.idea.concurrency.CoroutineUtilsKt;
import com.android.tools.idea.flags.StudioFlags;
import com.android.tools.idea.io.grpc.Status;
import com.android.tools.idea.io.grpc.StatusRuntimeException;
import com.android.tools.idea.streaming.core.DisplayDescriptor;
import com.android.tools.idea.streaming.core.DisplayType;
import com.android.tools.idea.streaming.device.ClipboardChangedNotification;
import com.android.tools.idea.streaming.device.ControlMessage;
import com.android.tools.idea.streaming.device.CorrelatedMessage;
import com.android.tools.idea.streaming.device.DeviceController;
import com.android.tools.idea.streaming.device.DeviceControllerKt;
import com.android.tools.idea.streaming.device.DeviceState;
import com.android.tools.idea.streaming.device.DeviceStateNotification;
import com.android.tools.idea.streaming.device.DisplayAddedOrChangedNotification;
import com.android.tools.idea.streaming.device.DisplayConfigurationRequest;
import com.android.tools.idea.streaming.device.DisplayConfigurationResponse;
import com.android.tools.idea.streaming.device.DisplayRemovedNotification;
import com.android.tools.idea.streaming.device.ErrorResponse;
import com.android.tools.idea.streaming.device.FoldingState;
import com.android.tools.idea.streaming.device.ResetUiSettingsRequest;
import com.android.tools.idea.streaming.device.SupportedDeviceStatesNotification;
import com.android.tools.idea.streaming.device.SuspendingChannelsKt;
import com.android.tools.idea.streaming.device.SuspendingInputStream;
import com.android.tools.idea.streaming.device.SuspendingSocketChannel;
import com.android.tools.idea.streaming.device.UiSettingsChangeRequest;
import com.android.tools.idea.streaming.device.UiSettingsChangeResponse;
import com.android.tools.idea.streaming.device.UiSettingsRequest;
import com.android.tools.idea.streaming.device.UiSettingsResponse;
import com.android.tools.idea.streaming.device.XrEnvironmentChangedNotification;
import com.android.tools.idea.streaming.device.XrInputUnavailableNotification;
import com.android.tools.idea.streaming.device.XrPassthroughCoefficientChangedNotification;
import com.android.tools.idea.streaming.xr.XrEnvironment;
import com.android.utils.Base128InputStream;
import com.android.utils.Base128OutputStream;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.Disposer;
import com.intellij.util.concurrency.AppExecutorUtil;
import com.intellij.util.containers.ContainerUtil;
import it.unimi.dsi.fastutil.ints.Int2ObjectOpenHashMap;
import it.unimi.dsi.fastutil.objects.ObjectCollection;
import it.unimi.dsi.fastutil.objects.ObjectIterator;
import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.nio.channels.ClosedChannelException;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import kotlin.Metadata;
import kotlin.Result;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.coroutines.jvm.internal.DebugProbesKt;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CancellableContinuation;
import kotlinx.coroutines.CancellableContinuationImpl;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.CoroutineScopeKt;
import kotlinx.coroutines.Dispatchers;
import kotlinx.coroutines.SupervisorKt;
import kotlinx.coroutines.TimeoutCancellationException;
import kotlinx.coroutines.TimeoutKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u00f6\u0001\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010!\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0010\u0007\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0010\b\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0010\n\u0002\u0010\u000e\n\u0002\b\u0006\n\u0002\u0010\t\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0017\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\n\b\u0000\u0018\u00002\u00020\u0001:\n\u0088\u0001\u0089\u0001\u008a\u0001\u008b\u0001\u008c\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0001\u0012\u0006\u0010\u0003\u001a\u00020\u0004\u00a2\u0006\u0004\b\u0005\u0010\u0006J\u000e\u00107\u001a\u0002082\u0006\u00109\u001a\u00020:J\u0014\u0010;\u001a\b\u0012\u0004\u0012\u00020<0\u001cH\u0086@\u00a2\u0006\u0002\u0010=J\u000e\u0010>\u001a\u00020?H\u0086@\u00a2\u0006\u0002\u0010=J\u0016\u0010@\u001a\u00020A2\u0006\u0010B\u001a\u00020CH\u0086@\u00a2\u0006\u0002\u0010DJ\u0016\u0010E\u001a\u00020A2\u0006\u0010F\u001a\u000204H\u0086@\u00a2\u0006\u0002\u0010GJ\u0016\u0010H\u001a\u00020A2\u0006\u0010I\u001a\u000204H\u0086@\u00a2\u0006\u0002\u0010GJ\u0016\u0010J\u001a\u00020A2\u0006\u0010K\u001a\u00020CH\u0086@\u00a2\u0006\u0002\u0010DJ\u0016\u0010L\u001a\u00020A2\u0006\u0010M\u001a\u00020CH\u0086@\u00a2\u0006\u0002\u0010DJ\u0016\u0010N\u001a\u00020A2\u0006\u0010O\u001a\u00020CH\u0086@\u00a2\u0006\u0002\u0010DJ\u0016\u0010P\u001a\u00020A2\u0006\u0010Q\u001a\u00020CH\u0086@\u00a2\u0006\u0002\u0010DJ\u001e\u0010R\u001a\u00020A2\u0006\u0010S\u001a\u00020T2\u0006\u0010U\u001a\u00020TH\u0086@\u00a2\u0006\u0002\u0010VJ\u000e\u0010W\u001a\u00020?H\u0086@\u00a2\u0006\u0002\u0010=J&\u0010X\u001a\u00020:2\u0006\u0010Y\u001a\u00020:2\u0006\u0010Z\u001a\u00020[2\u0006\u0010\\\u001a\u00020]H\u0082@\u00a2\u0006\u0002\u0010^J\u0010\u0010_\u001a\u0002082\u0006\u00109\u001a\u00020:H\u0002J\b\u0010`\u001a\u000208H\u0016J\u0015\u0010a\u001a\u0002082\u0006\u0010b\u001a\u00020\u0014H\u0000\u00a2\u0006\u0002\bcJ\u0015\u0010d\u001a\u0002082\u0006\u0010b\u001a\u00020\u0014H\u0000\u00a2\u0006\u0002\beJ\u0015\u0010f\u001a\u0002082\u0006\u0010b\u001a\u00020\u0016H\u0000\u00a2\u0006\u0002\bgJ\u0015\u0010h\u001a\u0002082\u0006\u0010b\u001a\u00020\u0016H\u0000\u00a2\u0006\u0002\biJ\u0015\u0010j\u001a\u0002082\u0006\u0010b\u001a\u00020\u0018H\u0000\u00a2\u0006\u0002\bkJ\u0015\u0010l\u001a\u0002082\u0006\u0010b\u001a\u00020\u0018H\u0000\u00a2\u0006\u0002\bmJ\u0015\u0010n\u001a\u0002082\u0006\u0010b\u001a\u00020\u001aH\u0000\u00a2\u0006\u0002\boJ\u0015\u0010p\u001a\u0002082\u0006\u0010b\u001a\u00020\u001aH\u0000\u00a2\u0006\u0002\bqJ\b\u0010r\u001a\u000208H\u0002J\u0010\u0010s\u001a\u0002082\u0006\u0010t\u001a\u00020uH\u0002J\u0010\u0010v\u001a\u0002082\u0006\u00109\u001a\u00020wH\u0002J\u0010\u0010x\u001a\u0002082\u0006\u00109\u001a\u00020yH\u0002J\u0010\u0010z\u001a\u0002082\u0006\u00109\u001a\u00020{H\u0002J\u000e\u0010|\u001a\u0002082\u0006\u0010}\u001a\u000204J\u0010\u0010~\u001a\u0002082\u0006\u00109\u001a\u00020\u007fH\u0002J\u0012\u0010\u0080\u0001\u001a\u0002082\u0007\u00109\u001a\u00030\u0081\u0001H\u0002J\u0012\u0010\u0082\u0001\u001a\u0002082\u0007\u00109\u001a\u00030\u0083\u0001H\u0002J\u0012\u0010\u0084\u0001\u001a\u0002082\u0007\u0010\u0085\u0001\u001a\u00020+H\u0002J\u0012\u0010\u0086\u0001\u001a\u0002082\u0007\u0010\u0087\u0001\u001a\u00020-H\u0002R\u000e\u0010\u0003\u001a\u00020\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0013\u0010\u0007\u001a\u00070\b\u00a2\u0006\u0002\b\tX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\n\u001a\u00020\u000bX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\f\u001a\u00020\rX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u000e\u001a\u00020\u000fX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0010\u001a\u00020\u0011X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0012\u001a\b\u0012\u0004\u0012\u00020\u00140\u0013X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0015\u001a\b\u0012\u0004\u0012\u00020\u00160\u0013X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0017\u001a\b\u0012\u0004\u0012\u00020\u00180\u0013X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0019\u001a\b\u0012\u0004\u0012\u00020\u001a0\u0013X\u0082\u0004\u00a2\u0006\u0002\n\u0000R*\u0010\u001e\u001a\b\u0012\u0004\u0012\u00020\u001d0\u001c2\f\u0010\u001b\u001a\b\u0012\u0004\u0012\u00020\u001d0\u001c@BX\u0086\u000e\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001f\u0010 R\"\u0010!\u001a\u0004\u0018\u00010\u001d2\b\u0010\u001b\u001a\u0004\u0018\u00010\u001d@BX\u0086\u000e\u00a2\u0006\b\n\u0000\u001a\u0004\b\"\u0010#R\u001c\u0010$\u001a\u0004\u0018\u00010%X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b&\u0010'\"\u0004\b(\u0010)R\u000e\u0010*\u001a\u00020+X\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u0010\u0010,\u001a\u0004\u0018\u00010-X\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u000e\u0010.\u001a\u00020/X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u00100\u001a\u000201X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u00102\u001a\b\u0012\u0004\u0012\u000204038BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b5\u00106\u00a8\u0006\u008d\u0001"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceController;", "Lcom/intellij/openapi/Disposable;", "disposableParent", "controlChannel", "Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;", "<init>", "(Lcom/intellij/openapi/Disposable;Lcom/android/tools/idea/streaming/device/SuspendingSocketChannel;)V", "executor", "Ljava/util/concurrent/ExecutorService;", "Lorg/jetbrains/annotations/NotNull;", "outputStream", "Lcom/android/utils/Base128OutputStream;", "suspendingInputStream", "Lcom/android/tools/idea/streaming/device/SuspendingInputStream;", "inputStream", "Lcom/android/utils/Base128InputStream;", "receiverScope", "Lkotlinx/coroutines/CoroutineScope;", "deviceClipboardListeners", "", "Lcom/android/tools/idea/streaming/device/DeviceController$DeviceClipboardListener;", "deviceStateListeners", "Lcom/android/tools/idea/streaming/device/DeviceController$DeviceStateListener;", "displayListeners", "Lcom/android/tools/idea/streaming/device/DeviceController$DisplayListener;", "xrEnvironmentListeners", "Lcom/android/tools/idea/streaming/device/DeviceController$XrEnvironmentListener;", "value", "", "Lcom/android/tools/idea/streaming/device/FoldingState;", "supportedFoldingStates", "getSupportedFoldingStates", "()Ljava/util/List;", "currentFoldingState", "getCurrentFoldingState", "()Lcom/android/tools/idea/streaming/device/FoldingState;", "xrInputUnavailableReason", "Lcom/android/tools/idea/streaming/device/XrInputUnavailableNotification$Reason;", "getXrInputUnavailableReason", "()Lcom/android/tools/idea/streaming/device/XrInputUnavailableNotification$Reason;", "setXrInputUnavailableReason", "(Lcom/android/tools/idea/streaming/device/XrInputUnavailableNotification$Reason;)V", "xrPassthroughCoefficient", "", "xrEnvironment", "Lcom/android/tools/idea/streaming/xr/XrEnvironment;", "responseCallbacks", "Lcom/android/tools/idea/streaming/device/DeviceController$ResponseCallbackMap;", "requestIdCounter", "Ljava/util/concurrent/atomic/AtomicInteger;", "requestIdGenerator", "Lkotlin/Function0;", "", "getRequestIdGenerator", "()Lkotlin/jvm/functions/Function0;", "sendControlMessage", "", "message", "Lcom/android/tools/idea/streaming/device/ControlMessage;", "getDisplayConfigurations", "Lcom/android/tools/idea/streaming/core/DisplayDescriptor;", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "getUiSettings", "Lcom/android/tools/idea/streaming/device/UiSettingsResponse;", "setDarkMode", "Lcom/android/tools/idea/streaming/device/UiSettingsChangeResponse;", "darkMode", "", "(ZLkotlin/coroutines/Continuation;)Ljava/lang/Object;", "setFontScale", "fontScale", "(ILkotlin/coroutines/Continuation;)Ljava/lang/Object;", "setScreenDensity", "density", "setTalkBack", "talkback", "setSelectToSpeak", "selectToSpeak", "setGestureNavigation", "gestureNavigation", "setDebugLayout", "debugLayout", "setAppLanguage", "applicationId", "", "locale", "(Ljava/lang/String;Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "resetUiSettings", "sendRequest", "request", "timeout", "", "unit", "Ljava/util/concurrent/TimeUnit;", "(Lcom/android/tools/idea/streaming/device/ControlMessage;JLjava/util/concurrent/TimeUnit;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "send", "dispose", "addDeviceClipboardListener", "listener", "addDeviceClipboardListener$intellij_android_streaming", "removeDeviceClipboardListener", "removeDeviceClipboardListener$intellij_android_streaming", "addDeviceStateListener", "addDeviceStateListener$intellij_android_streaming", "removeDeviceStateListener", "removeDeviceStateListener$intellij_android_streaming", "addDisplayListener", "addDisplayListener$intellij_android_streaming", "removeDisplayListener", "removeDisplayListener$intellij_android_streaming", "addXrEnvironmentListener", "addXrEnvironmentListener$intellij_android_streaming", "removeXrEnvironmentListener", "removeXrEnvironmentListener$intellij_android_streaming", "startReceivingMessages", "onResponse", "response", "Lcom/android/tools/idea/streaming/device/CorrelatedMessage;", "onDeviceClipboardChanged", "Lcom/android/tools/idea/streaming/device/ClipboardChangedNotification;", "onSupportedDeviceStatesChanged", "Lcom/android/tools/idea/streaming/device/SupportedDeviceStatesNotification;", "onDeviceStateChanged", "Lcom/android/tools/idea/streaming/device/DeviceStateNotification;", "setFoldingState", "stateId", "onDisplayAddedOrChanged", "Lcom/android/tools/idea/streaming/device/DisplayAddedOrChangedNotification;", "onDisplayRemoved", "Lcom/android/tools/idea/streaming/device/DisplayRemovedNotification;", "onXrInputUnavailable", "Lcom/android/tools/idea/streaming/device/XrInputUnavailableNotification;", "setXrPassthroughCoefficient", "passthroughCoefficient", "setXrEnvironment", "environment", "DeviceClipboardListener", "DeviceStateListener", "DisplayListener", "XrEnvironmentListener", "ResponseCallbackMap", "intellij.android.streaming"})
@SourceDebugExtension(value={"SMAP\nDeviceController.kt\nKotlin\n*S Kotlin\n*F\n+ 1 DeviceController.kt\ncom/android/tools/idea/streaming/device/DeviceController\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 3 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n+ 4 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,484:1\n1#2:485\n23#3:486\n60#3,5:487\n1586#4:492\n1661#4,3:493\n*S KotlinDebug\n*F\n+ 1 DeviceController.kt\ncom/android/tools/idea/streaming/device/DeviceController\n*L\n311#1:486\n311#1:487,5\n319#1:492\n319#1:493,3\n*E\n"})
public final class DeviceController
implements Disposable {
    @NotNull
    private final SuspendingSocketChannel controlChannel;
    @NotNull
    private final ExecutorService executor;
    @NotNull
    private final Base128OutputStream outputStream;
    @NotNull
    private final SuspendingInputStream suspendingInputStream;
    @NotNull
    private final Base128InputStream inputStream;
    @NotNull
    private final CoroutineScope receiverScope;
    @NotNull
    private final List<DeviceClipboardListener> deviceClipboardListeners;
    @NotNull
    private final List<DeviceStateListener> deviceStateListeners;
    @NotNull
    private final List<DisplayListener> displayListeners;
    @NotNull
    private final List<XrEnvironmentListener> xrEnvironmentListeners;
    @NotNull
    private volatile List<FoldingState> supportedFoldingStates;
    @Nullable
    private volatile FoldingState currentFoldingState;
    @Nullable
    private volatile XrInputUnavailableNotification.Reason xrInputUnavailableReason;
    private volatile float xrPassthroughCoefficient;
    @Nullable
    private volatile XrEnvironment xrEnvironment;
    @NotNull
    private final ResponseCallbackMap responseCallbacks;
    @NotNull
    private final AtomicInteger requestIdCounter;

    public DeviceController(@NotNull Disposable disposableParent, @NotNull SuspendingSocketChannel controlChannel) {
        Intrinsics.checkNotNullParameter((Object)disposableParent, (String)"disposableParent");
        Intrinsics.checkNotNullParameter((Object)controlChannel, (String)"controlChannel");
        this.controlChannel = controlChannel;
        ExecutorService executorService = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)this.getClass().getSimpleName(), (int)1);
        Intrinsics.checkNotNullExpressionValue((Object)executorService, (String)"createBoundedApplicationPoolExecutor(...)");
        this.executor = executorService;
        this.outputStream = new Base128OutputStream(SuspendingChannelsKt.newOutputStream(this.controlChannel, 4096));
        this.suspendingInputStream = SuspendingChannelsKt.newInputStream(this.controlChannel, 4096);
        this.inputStream = new Base128InputStream((InputStream)this.suspendingInputStream);
        List list2 = ContainerUtil.createLockFreeCopyOnWriteList();
        Intrinsics.checkNotNullExpressionValue((Object)list2, (String)"createLockFreeCopyOnWriteList(...)");
        this.deviceClipboardListeners = list2;
        List list3 = ContainerUtil.createLockFreeCopyOnWriteList();
        Intrinsics.checkNotNullExpressionValue((Object)list3, (String)"createLockFreeCopyOnWriteList(...)");
        this.deviceStateListeners = list3;
        List list4 = ContainerUtil.createLockFreeCopyOnWriteList();
        Intrinsics.checkNotNullExpressionValue((Object)list4, (String)"createLockFreeCopyOnWriteList(...)");
        this.displayListeners = list4;
        List list5 = ContainerUtil.createLockFreeCopyOnWriteList();
        Intrinsics.checkNotNullExpressionValue((Object)list5, (String)"createLockFreeCopyOnWriteList(...)");
        this.xrEnvironmentListeners = list5;
        this.supportedFoldingStates = CollectionsKt.emptyList();
        this.xrPassthroughCoefficient = -1.0f;
        this.responseCallbacks = new ResponseCallbackMap();
        this.requestIdCounter = new AtomicInteger();
        Disposer.register((Disposable)disposableParent, (Disposable)this);
        this.receiverScope = CoroutineUtilsKt.createCoroutineScope$default((Disposable)this, null, null, (int)3, null);
        this.startReceivingMessages();
    }

    @NotNull
    public final List<FoldingState> getSupportedFoldingStates() {
        return this.supportedFoldingStates;
    }

    @Nullable
    public final FoldingState getCurrentFoldingState() {
        return this.currentFoldingState;
    }

    @Nullable
    public final XrInputUnavailableNotification.Reason getXrInputUnavailableReason() {
        return this.xrInputUnavailableReason;
    }

    public final void setXrInputUnavailableReason(@Nullable XrInputUnavailableNotification.Reason reason) {
        this.xrInputUnavailableReason = reason;
    }

    private final Function0<Integer> getRequestIdGenerator() {
        return () -> DeviceController._get_requestIdGenerator_$lambda$0(this);
    }

    public final void sendControlMessage(@NotNull ControlMessage message) {
        Intrinsics.checkNotNullParameter((Object)message, (String)"message");
        try {
            this.executor.submit(() -> DeviceController.sendControlMessage$lambda$0(this, message));
        }
        catch (RejectedExecutionException rejectedExecutionException) {
            // empty catch block
        }
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object getDisplayConfigurations(@NotNull Continuation<? super List<DisplayDescriptor>> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof getDisplayConfigurations.1)) ** GOTO lbl-1000
        var5_2 = $completion;
        if ((var5_2.label & -2147483648) != 0) {
            var5_2.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.getDisplayConfigurations((Continuation<? super List<DisplayDescriptor>>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var6_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new DisplayConfigurationRequest(this.getRequestIdGenerator());
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var6_4) {
                    return var6_4;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                if ((v1 = (var3_6 = v0) instanceof DisplayConfigurationResponse != false ? (DisplayConfigurationResponse)var3_6 : null) == null || (v1 = v1.getDisplays()) == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object getUiSettings(@NotNull Continuation<? super UiSettingsResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof getUiSettings.1)) ** GOTO lbl-1000
        var5_2 = $completion;
        if ((var5_2.label & -2147483648) != 0) {
            var5_2.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.getUiSettings((Continuation<? super UiSettingsResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var6_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new UiSettingsRequest(this.getRequestIdGenerator());
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var6_4) {
                    return var6_4;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var3_6 = v0) instanceof UiSettingsResponse != false ? (UiSettingsResponse)var3_6 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object setDarkMode(boolean var1_1, @NotNull Continuation<? super UiSettingsChangeResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof setDarkMode.1)) ** GOTO lbl-1000
        var6_3 = $completion;
        if ((var6_3.label & -2147483648) != 0) {
            var6_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.setDarkMode(false, (Continuation<? super UiSettingsChangeResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var7_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new UiSettingsChangeRequest<Boolean>(this.getRequestIdGenerator(), UiSettingsChangeRequest.UiCommand.Companion.getDARK_MODE(), Boxing.boxBoolean((boolean)(darkMode != false)));
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var7_5) {
                    return var7_5;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var4_7 = v0) instanceof UiSettingsChangeResponse != false ? (UiSettingsChangeResponse)var4_7 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object setFontScale(int var1_1, @NotNull Continuation<? super UiSettingsChangeResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof setFontScale.1)) ** GOTO lbl-1000
        var6_3 = $completion;
        if ((var6_3.label & -2147483648) != 0) {
            var6_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.setFontScale(0, (Continuation<? super UiSettingsChangeResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var7_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new UiSettingsChangeRequest<Integer>(this.getRequestIdGenerator(), UiSettingsChangeRequest.UiCommand.Companion.getFONT_SCALE(), Boxing.boxInt((int)fontScale));
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var7_5) {
                    return var7_5;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var4_7 = v0) instanceof UiSettingsChangeResponse != false ? (UiSettingsChangeResponse)var4_7 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object setScreenDensity(int var1_1, @NotNull Continuation<? super UiSettingsChangeResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof setScreenDensity.1)) ** GOTO lbl-1000
        var6_3 = $completion;
        if ((var6_3.label & -2147483648) != 0) {
            var6_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.setScreenDensity(0, (Continuation<? super UiSettingsChangeResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var7_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new UiSettingsChangeRequest<Integer>(this.getRequestIdGenerator(), UiSettingsChangeRequest.UiCommand.Companion.getDENSITY(), Boxing.boxInt((int)density));
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var7_5) {
                    return var7_5;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var4_7 = v0) instanceof UiSettingsChangeResponse != false ? (UiSettingsChangeResponse)var4_7 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object setTalkBack(boolean var1_1, @NotNull Continuation<? super UiSettingsChangeResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof setTalkBack.1)) ** GOTO lbl-1000
        var6_3 = $completion;
        if ((var6_3.label & -2147483648) != 0) {
            var6_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.setTalkBack(false, (Continuation<? super UiSettingsChangeResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var7_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new UiSettingsChangeRequest<Boolean>(this.getRequestIdGenerator(), UiSettingsChangeRequest.UiCommand.Companion.getTALKBACK(), Boxing.boxBoolean((boolean)(talkback != false)));
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var7_5) {
                    return var7_5;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var4_7 = v0) instanceof UiSettingsChangeResponse != false ? (UiSettingsChangeResponse)var4_7 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object setSelectToSpeak(boolean var1_1, @NotNull Continuation<? super UiSettingsChangeResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof setSelectToSpeak.1)) ** GOTO lbl-1000
        var6_3 = $completion;
        if ((var6_3.label & -2147483648) != 0) {
            var6_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.setSelectToSpeak(false, (Continuation<? super UiSettingsChangeResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var7_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new UiSettingsChangeRequest<Boolean>(this.getRequestIdGenerator(), UiSettingsChangeRequest.UiCommand.Companion.getSELECT_TO_SPEAK(), Boxing.boxBoolean((boolean)(selectToSpeak != false)));
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var7_5) {
                    return var7_5;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var4_7 = v0) instanceof UiSettingsChangeResponse != false ? (UiSettingsChangeResponse)var4_7 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object setGestureNavigation(boolean var1_1, @NotNull Continuation<? super UiSettingsChangeResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof setGestureNavigation.1)) ** GOTO lbl-1000
        var6_3 = $completion;
        if ((var6_3.label & -2147483648) != 0) {
            var6_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.setGestureNavigation(false, (Continuation<? super UiSettingsChangeResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var7_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new UiSettingsChangeRequest<Boolean>(this.getRequestIdGenerator(), UiSettingsChangeRequest.UiCommand.Companion.getGESTURE_NAVIGATION(), Boxing.boxBoolean((boolean)(gestureNavigation != false)));
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var7_5) {
                    return var7_5;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var4_7 = v0) instanceof UiSettingsChangeResponse != false ? (UiSettingsChangeResponse)var4_7 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object setDebugLayout(boolean var1_1, @NotNull Continuation<? super UiSettingsChangeResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof setDebugLayout.1)) ** GOTO lbl-1000
        var6_3 = $completion;
        if ((var6_3.label & -2147483648) != 0) {
            var6_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.setDebugLayout(false, (Continuation<? super UiSettingsChangeResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var7_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new UiSettingsChangeRequest<Boolean>(this.getRequestIdGenerator(), UiSettingsChangeRequest.UiCommand.Companion.getDEBUG_LAYOUT(), Boxing.boxBoolean((boolean)(debugLayout != false)));
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var7_5) {
                    return var7_5;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var4_7 = v0) instanceof UiSettingsChangeResponse != false ? (UiSettingsChangeResponse)var4_7 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object setAppLanguage(@NotNull String var1_1, @NotNull String var2_2, @NotNull Continuation<? super UiSettingsChangeResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof setAppLanguage.1)) ** GOTO lbl-1000
        var7_4 = $completion;
        if ((var7_4.label & -2147483648) != 0) {
            var7_4.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.setAppLanguage(null, null, (Continuation<? super UiSettingsChangeResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var8_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new UiSettingsChangeRequest<UiSettingsChangeRequest.AppLocale>(this.getRequestIdGenerator(), UiSettingsChangeRequest.UiCommand.Companion.getAPP_LOCALE(), new UiSettingsChangeRequest.AppLocale((String)applicationId, (String)locale));
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var8_6) {
                    return var8_6;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var5_8 = v0) instanceof UiSettingsChangeResponse != false ? (UiSettingsChangeResponse)var5_8 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object resetUiSettings(@NotNull Continuation<? super UiSettingsResponse> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof resetUiSettings.1)) ** GOTO lbl-1000
        var5_2 = $completion;
        if ((var5_2.label & -2147483648) != 0) {
            var5_2.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.resetUiSettings((Continuation<? super UiSettingsResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var6_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                request = new ResetUiSettingsRequest(this.getRequestIdGenerator());
                $continuation.label = 1;
                v0 = this.sendRequest(request, 10L, TimeUnit.SECONDS, (Continuation<? super ControlMessage>)$continuation);
                if (v0 == var6_4) {
                    return var6_4;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                v1 = (var3_6 = v0) instanceof UiSettingsResponse != false ? (UiSettingsResponse)var3_6 : null;
                if (v1 == null) {
                    throw new RuntimeException("Unexpected response");
                }
                return v1;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Unable to fully structure code
     */
    private final Object sendRequest(ControlMessage var1_1, long var2_2, TimeUnit var4_3, Continuation<? super ControlMessage> $completion) throws StatusRuntimeException, TimeoutException {
        if (!($completion instanceof sendRequest.1)) ** GOTO lbl-1000
        var9_5 = $completion;
        if ((var9_5.label & -2147483648) != 0) {
            var9_5.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ DeviceController this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return DeviceController.access$sendRequest(this.this$0, null, 0L, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var10_7 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                if (!(request instanceof CorrelatedMessage)) {
                    var7_8 = "Failed requirement.";
                    throw new IllegalArgumentException(var7_8.toString());
                }
                $continuation.L$0 = request;
                $continuation.label = 1;
                v0 = TimeoutKt.withTimeout((long)unit.toMillis((long)timeout), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super ControlMessage>, Object>(this, request, null){
                    Object L$0;
                    Object L$1;
                    int label;
                    final /* synthetic */ DeviceController this$0;
                    final /* synthetic */ ControlMessage $request;
                    {
                        this.this$0 = $receiver;
                        this.$request = $request;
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
                                DeviceController deviceController = this.this$0;
                                ControlMessage controlMessage = this.$request;
                                boolean $i$f$suspendCancellableCoroutine = false;
                                this.L$0 = deviceController;
                                this.L$1 = controlMessage;
                                this.label = 1;
                                Continuation uCont$iv = (Continuation)this;
                                boolean bl = false;
                                CancellableContinuationImpl cancellable$iv = new CancellableContinuationImpl(IntrinsicsKt.intercepted((Continuation)uCont$iv), 1);
                                cancellable$iv.initCancellability();
                                CancellableContinuation continuation = (CancellableContinuation)cancellable$iv;
                                boolean bl2 = false;
                                DeviceController.access$getResponseCallbacks$p(deviceController).put(((CorrelatedMessage)controlMessage).getRequestId(), (CancellableContinuation<? super ControlMessage>)continuation);
                                try {
                                    DeviceController.access$getExecutor$p(deviceController).submit(new Runnable(deviceController, controlMessage){
                                        final /* synthetic */ DeviceController this$0;
                                        final /* synthetic */ ControlMessage $request;
                                        {
                                            this.this$0 = $receiver;
                                            this.$request = $request;
                                        }

                                        public final void run() {
                                            DeviceController.access$send(this.this$0, this.$request);
                                        }
                                    });
                                }
                                catch (RejectedExecutionException rejectedExecutionException) {
                                    CancellableContinuation.DefaultImpls.cancel$default((CancellableContinuation)continuation, null, (int)1, null);
                                }
                                catch (Throwable e) {
                                    ((Continuation)continuation).resumeWith(Result.constructor-impl((Object)ResultKt.createFailure((Throwable)e)));
                                }
                                Object object3 = cancellable$iv.getResult();
                                if (object3 == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                                    DebugProbesKt.probeCoroutineSuspended((Continuation)((Continuation)this));
                                }
                                Object object4 = object3;
                                if (object3 != object2) return object4;
                                return object2;
                            }
                            case 1: {
                                void $result;
                                boolean $i$f$suspendCancellableCoroutine = false;
                                ControlMessage cfr_ignored_0 = (ControlMessage)this.L$1;
                                DeviceController cfr_ignored_1 = (DeviceController)this.L$0;
                                ResultKt.throwOnFailure((Object)$result);
                                Object object4 = $result;
                                return object4;
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super ControlMessage> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (Continuation)$continuation);
                ** if (v0 != var10_7) goto lbl22
lbl21:
                // 1 sources

                return var10_7;
lbl22:
                // 1 sources

                ** GOTO lbl29
            }
            case 1: {
                request = (ControlMessage)$continuation.L$0;
                try {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl29:
                    // 2 sources

                    var6_11 = v0;
                    return var6_11;
                }
                catch (TimeoutCancellationException var7_9) {
                    throw new TimeoutException();
                }
            }
            catch (Throwable var7_10) {
                throw var7_10;
            }
            {
                finally {
                    this.responseCallbacks.remove(((CorrelatedMessage)request).getRequestId());
                }
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private final void send(ControlMessage message) {
        message.serialize(this.outputStream);
        this.outputStream.flush();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void dispose() {
        this.executor.shutdown();
        this.responseCallbacks.cancelAll();
        BuildersKt.launch$default((CoroutineScope)CoroutineScopeKt.CoroutineScope((CoroutineContext)SupervisorKt.SupervisorJob$default(null, (int)1, null).plus((CoroutineContext)Dispatchers.getIO())), null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
            int label;
            final /* synthetic */ DeviceController this$0;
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
                        Object object3 = DeviceController.access$getControlChannel$p(this.this$0).close((Continuation<Unit>)((Continuation)this));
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
        try {
            this.executor.awaitTermination(2L, TimeUnit.SECONDS);
        }
        catch (InterruptedException interruptedException) {
        }
        finally {
            this.deviceClipboardListeners.clear();
        }
    }

    public final void addDeviceClipboardListener$intellij_android_streaming(@NotNull DeviceClipboardListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.deviceClipboardListeners.add(listener2);
    }

    public final void removeDeviceClipboardListener$intellij_android_streaming(@NotNull DeviceClipboardListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.deviceClipboardListeners.remove(listener2);
    }

    public final void addDeviceStateListener$intellij_android_streaming(@NotNull DeviceStateListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.deviceStateListeners.add(listener2);
        listener2.onSupportedDeviceStatesChanged(this.supportedFoldingStates);
    }

    public final void removeDeviceStateListener$intellij_android_streaming(@NotNull DeviceStateListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.deviceStateListeners.remove(listener2);
    }

    public final void addDisplayListener$intellij_android_streaming(@NotNull DisplayListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.displayListeners.add(listener2);
    }

    public final void removeDisplayListener$intellij_android_streaming(@NotNull DisplayListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.displayListeners.remove(listener2);
    }

    public final void addXrEnvironmentListener$intellij_android_streaming(@NotNull XrEnvironmentListener listener2) {
        block2: {
            Enum it;
            Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
            this.xrEnvironmentListeners.add(listener2);
            if (this.xrPassthroughCoefficient >= 0.0f) {
                listener2.onXrPassthroughCoefficientChanged(this.xrPassthroughCoefficient);
            }
            XrEnvironment xrEnvironment = this.xrEnvironment;
            if (xrEnvironment != null) {
                it = xrEnvironment;
                boolean bl = false;
                listener2.onXrEnvironmentChanged((XrEnvironment)it);
            }
            XrInputUnavailableNotification.Reason reason = this.xrInputUnavailableReason;
            if (reason == null) break block2;
            it = reason;
            boolean bl = false;
            listener2.onXrInputUnavailable((XrInputUnavailableNotification.Reason)it);
        }
    }

    public final void removeXrEnvironmentListener$intellij_android_streaming(@NotNull XrEnvironmentListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.xrEnvironmentListeners.remove(listener2);
    }

    private final void startReceivingMessages() {
        BuildersKt.launch$default((CoroutineScope)this.receiverScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
            int label;
            final /* synthetic */ DeviceController this$0;
            {
                this.this$0 = $receiver;
                super(2, $completion);
            }

            /*
             * Unable to fully structure code
             */
            public final Object invokeSuspend(Object var1_1) {
                var3_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)var1_1);
lbl6:
                        // 11 sources

                        while (true) {
                            if (DeviceController.access$getInputStream$p(this.this$0).available() != 0) ** GOTO lbl20
                            this.label = 1;
                            v0 = SuspendingInputStream.waitForData$default(DeviceController.access$getSuspendingInputStream$p(this.this$0), 1, 0L, null, (Continuation)this, 6, null);
                            ** if (v0 != var3_2) goto lbl14
lbl13:
                            // 1 sources

                            return var3_2;
lbl14:
                            // 1 sources

                            ** GOTO lbl20
                            break;
                        }
                    }
                    case 1: {
                        try {
                            ResultKt.throwOnFailure((Object)$result);
                            v0 = $result;
lbl20:
                            // 3 sources

                            if (!((message = ControlMessage.Companion.deserialize(DeviceController.access$getInputStream$p(this.this$0))) instanceof CorrelatedMessage)) ** GOTO lbl23
                            DeviceController.access$onResponse(this.this$0, (CorrelatedMessage)message);
                            ** GOTO lbl6
lbl23:
                            // 1 sources

                            if (!(message instanceof ClipboardChangedNotification)) ** GOTO lbl26
                            DeviceController.access$onDeviceClipboardChanged(this.this$0, (ClipboardChangedNotification)message);
                            ** GOTO lbl6
lbl26:
                            // 1 sources

                            if (!(message instanceof SupportedDeviceStatesNotification)) ** GOTO lbl29
                            DeviceController.access$onSupportedDeviceStatesChanged(this.this$0, (SupportedDeviceStatesNotification)message);
                            ** GOTO lbl6
lbl29:
                            // 1 sources

                            if (!(message instanceof DeviceStateNotification)) ** GOTO lbl32
                            DeviceController.access$onDeviceStateChanged(this.this$0, (DeviceStateNotification)message);
                            ** GOTO lbl6
lbl32:
                            // 1 sources

                            if (!(message instanceof DisplayAddedOrChangedNotification)) ** GOTO lbl35
                            DeviceController.access$onDisplayAddedOrChanged(this.this$0, (DisplayAddedOrChangedNotification)message);
                            ** GOTO lbl6
lbl35:
                            // 1 sources

                            if (!(message instanceof DisplayRemovedNotification)) ** GOTO lbl38
                            DeviceController.access$onDisplayRemoved(this.this$0, (DisplayRemovedNotification)message);
                            ** GOTO lbl6
lbl38:
                            // 1 sources

                            if (!(message instanceof XrPassthroughCoefficientChangedNotification)) ** GOTO lbl41
                            DeviceController.access$setXrPassthroughCoefficient(this.this$0, ((XrPassthroughCoefficientChangedNotification)message).getPassthroughCoefficient());
                            ** GOTO lbl6
lbl41:
                            // 1 sources

                            if (!(message instanceof XrEnvironmentChangedNotification)) ** GOTO lbl44
                            DeviceController.access$setXrEnvironment(this.this$0, ((XrEnvironmentChangedNotification)message).getEnvironment());
                            ** GOTO lbl6
lbl44:
                            // 1 sources

                            if (!(message instanceof XrInputUnavailableNotification)) ** GOTO lbl47
                            DeviceController.access$onXrInputUnavailable(this.this$0, (XrInputUnavailableNotification)message);
                            ** GOTO lbl6
lbl47:
                            // 1 sources

                            DeviceControllerKt.access$getLogger().error("Unexpected type of a received message: " + message.getType());
                            ** continue;
                        }
                        catch (EOFException message) {
                        }
                        catch (ClosedChannelException message) {
                        }
                        catch (IOException e) {
                            v1 = e.getMessage();
                            if (v1 != null ? StringsKt.startsWith$default((String)v1, (String)"Connection reset", (boolean)false, (int)2, null) : false) ** GOTO lbl59
                            v2 = e.getMessage();
                            if (v2 != null ? StringsKt.endsWith$default((String)v2, (String)"network name is no longer available", (boolean)false, (int)2, null) : false) ** GOTO lbl59
                            throw e;
                        }
lbl59:
                        // 4 sources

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

    private final void onResponse(CorrelatedMessage response2) {
        CancellableContinuation<ControlMessage> cancellableContinuation = this.responseCallbacks.remove(response2.getRequestId());
        if (cancellableContinuation == null) {
            return;
        }
        CancellableContinuation<ControlMessage> continuation = cancellableContinuation;
        if (response2 instanceof ErrorResponse) {
            ((Continuation)continuation).resumeWith(Result.constructor-impl((Object)ResultKt.createFailure((Throwable)((Throwable)new StatusRuntimeException(Status.UNKNOWN.withDescription(((ErrorResponse)response2).getErrorMessage()))))));
        } else {
            ((Continuation)continuation).resumeWith(Result.constructor-impl((Object)response2));
        }
    }

    private final void onDeviceClipboardChanged(ClipboardChangedNotification message) {
        String text2 = message.getText();
        if (((Boolean)StudioFlags.DEVICE_MIRRORING_TRACE_CLIPBOARD_SYNCHRONIZATION.get()).booleanValue()) {
            DeviceController $this$thisLogger$iv = this;
            boolean $i$f$thisLogger = false;
            Logger logger = Logger.getInstance(DeviceController.class);
            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
            Logger $this$debug_u24default$iv = logger;
            Throwable t$iv = null;
            boolean $i$f$debug = false;
            if ($this$debug_u24default$iv.isDebugEnabled()) {
                Logger logger2 = $this$debug_u24default$iv;
                boolean bl = false;
                logger2.debug("DeviceController.onDeviceClipboardChanged: message.text=\"text\"", t$iv);
            }
        }
        for (DeviceClipboardListener listener2 : this.deviceClipboardListeners) {
            listener2.onDeviceClipboardChanged(text2);
        }
    }

    /*
     * WARNING - void declaration
     */
    private final void onSupportedDeviceStatesChanged(SupportedDeviceStatesNotification message) {
        List foldingStates;
        void $this$mapTo$iv$iv;
        Iterable $this$map$iv = message.getDeviceStates();
        boolean $i$f$map = false;
        Iterable iterable = $this$map$iv;
        Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        boolean $i$f$mapTo = false;
        for (Object item$iv$iv : $this$mapTo$iv$iv) {
            void it;
            DeviceState deviceState2 = (DeviceState)item$iv$iv;
            Collection collection2 = destination$iv$iv;
            boolean bl = false;
            collection2.add(new FoldingState((DeviceState)it));
        }
        this.supportedFoldingStates = foldingStates = (List)destination$iv$iv;
        this.setFoldingState(message.getDeviceStateId());
        for (DeviceStateListener listener2 : this.deviceStateListeners) {
            listener2.onSupportedDeviceStatesChanged(foldingStates);
        }
    }

    private final void onDeviceStateChanged(DeviceStateNotification message) {
        this.setFoldingState(message.getDeviceStateId());
        for (DeviceStateListener listener2 : this.deviceStateListeners) {
            listener2.onDeviceStateChanged(message.getDeviceStateId());
        }
    }

    public final void setFoldingState(int stateId) {
        Object v0;
        block1: {
            Iterable iterable = this.supportedFoldingStates;
            DeviceController deviceController = this;
            Iterable iterable2 = iterable;
            for (Object t : iterable2) {
                FoldingState it = (FoldingState)t;
                boolean bl = false;
                if (!(it.getId() == stateId)) continue;
                v0 = t;
                break block1;
            }
            v0 = null;
        }
        deviceController.currentFoldingState = v0;
    }

    private final void onDisplayAddedOrChanged(DisplayAddedOrChangedNotification message) {
        for (DisplayListener listener2 : this.displayListeners) {
            DisplayType displayType;
            try {
                displayType = (DisplayType)((Object)DisplayType.getEntries().get(message.getDisplayType()));
            }
            catch (IndexOutOfBoundsException indexOutOfBoundsException) {
                displayType = DisplayType.UNKNOWN;
            }
            DisplayType displayType2 = displayType;
            listener2.onDisplayAddedOrChanged(message.getDisplayId(), message.getWidth(), message.getHeight(), message.getRotation(), displayType2);
        }
    }

    private final void onDisplayRemoved(DisplayRemovedNotification message) {
        for (DisplayListener listener2 : this.displayListeners) {
            listener2.onDisplayRemoved(message.getDisplayId());
        }
    }

    private final void onXrInputUnavailable(XrInputUnavailableNotification message) {
        this.xrInputUnavailableReason = message.getReason();
        for (XrEnvironmentListener listener2 : this.xrEnvironmentListeners) {
            listener2.onXrInputUnavailable(message.getReason());
        }
    }

    private final void setXrPassthroughCoefficient(float passthroughCoefficient) {
        if (!(this.xrPassthroughCoefficient == passthroughCoefficient)) {
            this.xrPassthroughCoefficient = passthroughCoefficient;
            for (XrEnvironmentListener listener2 : this.xrEnvironmentListeners) {
                listener2.onXrPassthroughCoefficientChanged(passthroughCoefficient);
            }
        }
    }

    private final void setXrEnvironment(XrEnvironment environment) {
        if (this.xrEnvironment != environment) {
            this.xrEnvironment = environment;
            for (XrEnvironmentListener listener2 : this.xrEnvironmentListeners) {
                listener2.onXrEnvironmentChanged(environment);
            }
        }
    }

    private static final int _get_requestIdGenerator_$lambda$0(DeviceController this$0) {
        return this$0.requestIdCounter.getAndIncrement();
    }

    private static final void sendControlMessage$lambda$0(DeviceController this$0, ControlMessage $message) {
        this$0.send($message);
    }

    public static final /* synthetic */ Object access$sendRequest(DeviceController $this, ControlMessage request, long timeout, TimeUnit unit, Continuation $completion) {
        return $this.sendRequest(request, timeout, unit, (Continuation<? super ControlMessage>)$completion);
    }

    public static final /* synthetic */ ResponseCallbackMap access$getResponseCallbacks$p(DeviceController $this) {
        return $this.responseCallbacks;
    }

    public static final /* synthetic */ ExecutorService access$getExecutor$p(DeviceController $this) {
        return $this.executor;
    }

    public static final /* synthetic */ void access$send(DeviceController $this, ControlMessage message) {
        $this.send(message);
    }

    public static final /* synthetic */ SuspendingSocketChannel access$getControlChannel$p(DeviceController $this) {
        return $this.controlChannel;
    }

    public static final /* synthetic */ Base128InputStream access$getInputStream$p(DeviceController $this) {
        return $this.inputStream;
    }

    public static final /* synthetic */ SuspendingInputStream access$getSuspendingInputStream$p(DeviceController $this) {
        return $this.suspendingInputStream;
    }

    public static final /* synthetic */ void access$onResponse(DeviceController $this, CorrelatedMessage response2) {
        $this.onResponse(response2);
    }

    public static final /* synthetic */ void access$onDeviceClipboardChanged(DeviceController $this, ClipboardChangedNotification message) {
        $this.onDeviceClipboardChanged(message);
    }

    public static final /* synthetic */ void access$onSupportedDeviceStatesChanged(DeviceController $this, SupportedDeviceStatesNotification message) {
        $this.onSupportedDeviceStatesChanged(message);
    }

    public static final /* synthetic */ void access$onDeviceStateChanged(DeviceController $this, DeviceStateNotification message) {
        $this.onDeviceStateChanged(message);
    }

    public static final /* synthetic */ void access$onDisplayAddedOrChanged(DeviceController $this, DisplayAddedOrChangedNotification message) {
        $this.onDisplayAddedOrChanged(message);
    }

    public static final /* synthetic */ void access$onDisplayRemoved(DeviceController $this, DisplayRemovedNotification message) {
        $this.onDisplayRemoved(message);
    }

    public static final /* synthetic */ void access$setXrPassthroughCoefficient(DeviceController $this, float passthroughCoefficient) {
        $this.setXrPassthroughCoefficient(passthroughCoefficient);
    }

    public static final /* synthetic */ void access$setXrEnvironment(DeviceController $this, XrEnvironment environment) {
        $this.setXrEnvironment(environment);
    }

    public static final /* synthetic */ void access$onXrInputUnavailable(DeviceController $this, XrInputUnavailableNotification message) {
        $this.onXrInputUnavailable(message);
    }

    @AnyThread
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\ba\u0018\u00002\u00020\u0001J\u0010\u0010\u0002\u001a\u00020\u00032\u0006\u0010\u0004\u001a\u00020\u0005H&\u00a8\u0006\u0006\u00c0\u0006\u0003"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceController$DeviceClipboardListener;", "", "onDeviceClipboardChanged", "", "text", "", "intellij.android.streaming"})
    public static interface DeviceClipboardListener {
        public void onDeviceClipboardChanged(@NotNull String var1);
    }

    @AnyThread
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\"\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\b\n\u0000\ba\u0018\u00002\u00020\u0001J\u0016\u0010\u0002\u001a\u00020\u00032\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005H&J\u0010\u0010\u0007\u001a\u00020\u00032\u0006\u0010\b\u001a\u00020\tH&\u00a8\u0006\n\u00c0\u0006\u0003"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceController$DeviceStateListener;", "", "onSupportedDeviceStatesChanged", "", "deviceStates", "", "Lcom/android/tools/idea/streaming/device/FoldingState;", "onDeviceStateChanged", "deviceState", "", "intellij.android.streaming"})
    public static interface DeviceStateListener {
        public void onSupportedDeviceStatesChanged(@NotNull List<FoldingState> var1);

        public void onDeviceStateChanged(int var1);
    }

    @AnyThread
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000 \n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\b\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0002\ba\u0018\u00002\u00020\u0001J0\u0010\u0002\u001a\u00020\u00032\u0006\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00052\u0006\u0010\u0007\u001a\u00020\u00052\u0006\u0010\b\u001a\u00020\u00052\u0006\u0010\t\u001a\u00020\nH&J\u0010\u0010\u000b\u001a\u00020\u00032\u0006\u0010\u0004\u001a\u00020\u0005H&\u00a8\u0006\f\u00c0\u0006\u0003"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceController$DisplayListener;", "", "onDisplayAddedOrChanged", "", "displayId", "", "width", "height", "rotation", "displayType", "Lcom/android/tools/idea/streaming/core/DisplayType;", "onDisplayRemoved", "intellij.android.streaming"})
    public static interface DisplayListener {
        public void onDisplayAddedOrChanged(int var1, int var2, int var3, int var4, @NotNull DisplayType var5);

        public void onDisplayRemoved(int var1);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000(\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\b\n\u0002\b\u0004\b\u0002\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u001c\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000b2\f\u0010\f\u001a\b\u0012\u0004\u0012\u00020\u00070\u0006J\u0016\u0010\r\u001a\n\u0012\u0004\u0012\u00020\u0007\u0018\u00010\u00062\u0006\u0010\n\u001a\u00020\u000bJ\u0006\u0010\u000e\u001a\u00020\tR\u001a\u0010\u0004\u001a\u000e\u0012\n\u0012\b\u0012\u0004\u0012\u00020\u00070\u00060\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u000f"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceController$ResponseCallbackMap;", "", "<init>", "()V", "responseCallbacks", "Lit/unimi/dsi/fastutil/ints/Int2ObjectOpenHashMap;", "Lkotlinx/coroutines/CancellableContinuation;", "Lcom/android/tools/idea/streaming/device/ControlMessage;", "put", "", "requestId", "", "callback", "remove", "cancelAll", "intellij.android.streaming"})
    private static final class ResponseCallbackMap {
        @NotNull
        private final Int2ObjectOpenHashMap<CancellableContinuation<ControlMessage>> responseCallbacks = new Int2ObjectOpenHashMap();

        public final synchronized void put(int requestId, @NotNull CancellableContinuation<? super ControlMessage> callback2) {
            Intrinsics.checkNotNullParameter(callback2, (String)"callback");
            if (this.responseCallbacks.put(requestId, callback2) != null) {
                DeviceControllerKt.access$getLogger().error("Duplicate request ID: " + requestId);
            }
        }

        @Nullable
        public final synchronized CancellableContinuation<ControlMessage> remove(int requestId) {
            return (CancellableContinuation)this.responseCallbacks.remove(requestId);
        }

        public final synchronized void cancelAll() {
            ObjectIterator objectIterator = ((ObjectCollection)this.responseCallbacks.values()).iterator();
            Intrinsics.checkNotNullExpressionValue((Object)objectIterator, (String)"iterator(...)");
            ObjectIterator objectIterator2 = objectIterator;
            while (objectIterator2.hasNext()) {
                CancellableContinuation continuation = (CancellableContinuation)objectIterator2.next();
                Intrinsics.checkNotNull((Object)continuation);
                CancellableContinuation.DefaultImpls.cancel$default((CancellableContinuation)continuation, null, (int)1, null);
            }
        }
    }

    @AnyThread
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u0007\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\ba\u0018\u00002\u00020\u0001J\u0010\u0010\u0002\u001a\u00020\u00032\u0006\u0010\u0004\u001a\u00020\u0005H&J\u0010\u0010\u0006\u001a\u00020\u00032\u0006\u0010\u0007\u001a\u00020\bH&J\u0010\u0010\t\u001a\u00020\u00032\u0006\u0010\n\u001a\u00020\u000bH&\u00a8\u0006\f\u00c0\u0006\u0003"}, d2={"Lcom/android/tools/idea/streaming/device/DeviceController$XrEnvironmentListener;", "", "onXrPassthroughCoefficientChanged", "", "passthroughCoefficient", "", "onXrEnvironmentChanged", "environment", "Lcom/android/tools/idea/streaming/xr/XrEnvironment;", "onXrInputUnavailable", "reason", "Lcom/android/tools/idea/streaming/device/XrInputUnavailableNotification$Reason;", "intellij.android.streaming"})
    public static interface XrEnvironmentListener {
        public void onXrPassthroughCoefficientChanged(float var1);

        public void onXrEnvironmentChanged(@NotNull XrEnvironment var1);

        public void onXrInputUnavailable(@NotNull XrInputUnavailableNotification.Reason var1);
    }
}

