/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.adblib.ConnectedDevice
 *  com.android.adblib.ConnectedDeviceKt
 *  com.android.sdklib.deviceprovisioner.DeviceAction$Presentation
 *  com.android.sdklib.deviceprovisioner.DeviceHandle
 *  com.android.sdklib.deviceprovisioner.DeviceProvisioner
 *  com.android.sdklib.deviceprovisioner.DeviceState
 *  com.android.sdklib.deviceprovisioner.DeviceState$Connected
 *  com.android.sdklib.deviceprovisioner.DeviceTemplate
 *  com.android.sdklib.deviceprovisioner.DeviceType
 *  com.android.sdklib.deviceprovisioner.FlowUtilKt
 *  com.android.sdklib.deviceprovisioner.ReservationState
 *  com.android.sdklib.internal.avd.AvdInfo
 *  com.android.tools.idea.flags.StudioFlags
 *  com.android.utils.TraceUtils
 *  com.github.benmanes.caffeine.cache.Cache
 *  com.github.benmanes.caffeine.cache.Caffeine
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.DataSink
 *  com.intellij.openapi.actionSystem.PlatformCoreDataKeys
 *  com.intellij.openapi.actionSystem.PlatformDataKeys
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.Key
 *  com.intellij.openapi.util.UserDataHolder
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.wm.impl.InternalDecorator
 *  com.intellij.ui.BadgeIconSupplier
 *  com.intellij.ui.ComponentUtil
 *  com.intellij.ui.content.Content
 *  com.intellij.ui.content.ContentManager
 *  icons.StudioIcons$Shell$ToolWindows
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.comparisons.ComparisonsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.Boxing
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.ranges.RangesKt
 *  kotlin.text.StringsKt
 *  kotlin.time.Duration
 *  kotlin.time.DurationKt
 *  kotlin.time.DurationUnit
 *  kotlinx.coroutines.flow.Flow
 *  kotlinx.coroutines.flow.FlowCollector
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.annotations.VisibleForTesting
 */
package com.android.tools.idea.streaming.core;

import com.android.adblib.ConnectedDeviceKt;
import com.android.sdklib.deviceprovisioner.DeviceAction;
import com.android.sdklib.deviceprovisioner.DeviceHandle;
import com.android.sdklib.deviceprovisioner.DeviceProvisioner;
import com.android.sdklib.deviceprovisioner.DeviceState;
import com.android.sdklib.deviceprovisioner.DeviceTemplate;
import com.android.sdklib.deviceprovisioner.DeviceType;
import com.android.sdklib.deviceprovisioner.FlowUtilKt;
import com.android.sdklib.deviceprovisioner.ReservationState;
import com.android.sdklib.internal.avd.AvdInfo;
import com.android.tools.idea.avdmanager.AvdManagerConnection;
import com.android.tools.idea.flags.StudioFlags;
import com.android.tools.idea.streaming.core.ActivationLevel;
import com.android.tools.idea.streaming.core.ConnectedDevice;
import com.android.tools.idea.streaming.core.StreamingDeviceId;
import com.android.tools.idea.streaming.core.StreamingToolWindowManager;
import com.android.tools.idea.streaming.core.StreamingToolWindowManagerKt;
import com.android.tools.idea.streaming.core.StreamingToolWindowManagerKt$mirrorableDevicesBySerialNumber$;
import com.android.tools.idea.streaming.core.StreamingUtilsKt;
import com.android.tools.idea.streaming.device.DeviceConfigurationKt;
import com.android.tools.idea.streaming.emulator.EmulatorController;
import com.android.tools.idea.streaming.emulator.EmulatorId;
import com.android.tools.idea.streaming.emulator.RunningEmulatorCatalog;
import com.android.utils.TraceUtils;
import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.DataSink;
import com.intellij.openapi.actionSystem.PlatformCoreDataKeys;
import com.intellij.openapi.actionSystem.PlatformDataKeys;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.Key;
import com.intellij.openapi.util.UserDataHolder;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.wm.impl.InternalDecorator;
import com.intellij.ui.BadgeIconSupplier;
import com.intellij.ui.ComponentUtil;
import com.intellij.ui.content.Content;
import com.intellij.ui.content.ContentManager;
import icons.StudioIcons;
import java.awt.Component;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import javax.swing.Icon;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.comparisons.ComparisonsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.ranges.RangesKt;
import kotlin.text.StringsKt;
import kotlin.time.Duration;
import kotlin.time.DurationKt;
import kotlin.time.DurationUnit;
import kotlinx.coroutines.flow.Flow;
import kotlinx.coroutines.flow.FlowCollector;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.annotations.VisibleForTesting;

/*
 * Illegal identifiers - consider using --renameillegalidents true
 */
@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\u00b6\u0001\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0003\n\u0002\u0010\t\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0010\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\n\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u0000\n\u0002\b\u000e\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0007\u001a\u001e\u0010\u001b\u001a\u0014\u0012\u0010\u0012\u000e\u0012\u0004\u0012\u00020\u0001\u0012\u0004\u0012\u00020\u001e0\u001d0\u001c*\u00020\u001fH\u0002\u001a\u0018\u0010 \u001a\u000e\u0012\n\u0012\b\u0012\u0004\u0012\u00020\u001e0!0\u001c*\u00020\u001fH\u0002\u001a\u0012\u0010\"\u001a\b\u0012\u0004\u0012\u00020#0!*\u00020\u001fH\u0002\u001a\u0012\u0010$\u001a\b\u0012\u0004\u0012\u00020%0!*\u00020\u001fH\u0002\u001a\u0012\u0010&\u001a\u00020\u0003*\u00020'H\u0082@\u00a2\u0006\u0002\u0010(\u001a\f\u0010,\u001a\u00020-*\u00020.H\u0002\u001a\u0014\u00103\u001a\u00020-*\u0002002\u0006\u00104\u001a\u000205H\u0002\u001a\f\u00106\u001a\u00020-*\u000200H\u0002\u001a\u0010\u0010@\u001a\u00020\u00032\u0006\u0010A\u001a\u00020\u0001H\u0002\u001a\u0010\u0010B\u001a\u00020\u00012\u0006\u0010C\u001a\u00020\u0001H\u0002\u001a\u001e\u0010D\u001a\u0004\u0018\u0001052\b\u0010E\u001a\u0004\u0018\u0001052\b\u0010F\u001a\u0004\u0018\u000105H\u0002\u001a3\u0010G\u001a\u000e\u0012\u0004\u0012\u0002HI\u0012\u0004\u0012\u0002HJ0H\"\b\b\u0000\u0010I*\u00020K\"\u0004\b\u0001\u0010J2\u0006\u0010L\u001a\u00020\u000eH\u0002\u00a2\u0006\u0004\bM\u0010N\u001a3\u0010O\u001a\u000e\u0012\u0004\u0012\u0002HI\u0012\u0004\u0012\u0002HJ0H\"\b\b\u0000\u0010I*\u00020K\"\u0004\b\u0001\u0010J2\u0006\u0010L\u001a\u00020\u000eH\u0002\u00a2\u0006\u0004\bP\u0010N\u001a7\u0010Q\u001a\u0004\u0018\u0001HJ\"\b\b\u0000\u0010I*\u00020K\"\u0004\b\u0001\u0010J*\u000e\u0012\u0004\u0012\u0002HI\u0012\u0004\u0012\u0002HJ0H2\u0006\u0010R\u001a\u0002HIH\u0002\u00a2\u0006\u0002\u0010S\u001a\u0016\u0010]\u001a\u0004\u0018\u00010^*\u00020\u001f2\u0006\u0010_\u001a\u00020^H\u0002\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0002\u001a\u00020\u0003X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0004\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0005\u001a\u00020\u0003X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0006\u001a\u00020\u0007X\u0082T\u00a2\u0006\u0002\n\u0000\"!\u0010\b\u001a\u0015\u0012\f\u0012\n \u000b*\u0004\u0018\u00010\n0\n0\t\u00a2\u0006\u0002\b\fX\u0082\u0004\u00a2\u0006\u0002\n\u0000\"\u0010\u0010\r\u001a\u00020\u000eX\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010\u000f\"\u0010\u0010\u0010\u001a\u00020\u000eX\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010\u000f\"\u0010\u0010\u0011\u001a\u00020\u000eX\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010\u000f\"\u0010\u0010\u0012\u001a\u00020\u000eX\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010\u000f\"\u001b\u0010\u0013\u001a\u00070\u0014\u00a2\u0006\u0002\b\f8\u0000X\u0081\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0015\u0010\u0016\"\u0016\u0010\u0017\u001a\u00020\u00148\u0000X\u0081\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0018\u0010\u0016\"\u0013\u0010\u0019\u001a\u00070\u001a\u00a2\u0006\u0002\b\fX\u0082\u0004\u00a2\u0006\u0002\n\u0000\"\u0018\u0010)\u001a\u00020\u0001*\u00020'8BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b*\u0010+\"\u001a\u0010/\u001a\u0004\u0018\u000100*\u00020.8BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b1\u00102\"\u001a\u00107\u001a\u0004\u0018\u00010.*\u0002088BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b9\u0010:\"\u001a\u0010;\u001a\u0004\u0018\u00010<*\u00020=8BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b>\u0010?\",\u0010T\u001a\u0004\u0018\u00010\n*\u0002002\b\u0010T\u001a\u0004\u0018\u00010\n8B@BX\u0082\u000e\u00a2\u0006\f\u001a\u0004\bU\u0010V\"\u0004\bW\u0010X\"\u001a\u0010Y\u001a\u0004\u0018\u00010Z*\u00020\n8BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b[\u0010\\\"\u001a\u0010`\u001a\u00020\u0001*\u0004\u0018\u0001008BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\ba\u0010b\"\u001a\u0010c\u001a\u00020\u0001*\u0004\u0018\u0001008BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\bd\u0010b\u00a8\u0006e"}, d2={"DEVICE_FRAME_VISIBLE_PROPERTY", "", "DEVICE_FRAME_VISIBLE_DEFAULT", "", "ZOOM_TOOLBAR_VISIBLE_PROPERTY", "ZOOM_TOOLBAR_VISIBLE_DEFAULT", "EMULATOR_DISCOVERY_INTERVAL_MILLIS", "", "CONTENT_DEVICE_ID_KEY", "Lcom/intellij/openapi/util/Key;", "Lcom/android/tools/idea/streaming/core/StreamingDeviceId;", "kotlin.jvm.PlatformType", "Lorg/jetbrains/annotations/NotNull;", "ATTENTION_REQUEST_EXPIRATION", "Lkotlin/time/Duration;", "J", "REMOTE_DEVICE_REQUEST_EXPIRATION", "AUTO_RECONNECTION_TIMEOUT", "EMULATOR_TERMINATION_TIMEOUT", "INACTIVE_ICON", "Ljavax/swing/Icon;", "getINACTIVE_ICON", "()Ljavax/swing/Icon;", "LIVE_ICON", "getLIVE_ICON", "logger", "Lcom/intellij/openapi/diagnostic/Logger;", "mirrorableDevicesBySerialNumber", "Lkotlinx/coroutines/flow/Flow;", "", "Lcom/android/tools/idea/streaming/core/ConnectedDevice;", "Lcom/android/sdklib/deviceprovisioner/DeviceProvisioner;", "connectedDevices", "", "reservedAndStartableDevices", "Lcom/android/sdklib/deviceprovisioner/DeviceHandle;", "reservableDevices", "Lcom/android/sdklib/deviceprovisioner/DeviceTemplate;", "isMirrorable", "Lcom/android/sdklib/deviceprovisioner/DeviceState$Connected;", "(Lcom/android/sdklib/deviceprovisioner/DeviceState$Connected;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "serialNumber", "getSerialNumber", "(Lcom/android/sdklib/deviceprovisioner/DeviceState$Connected;)Ljava/lang/String;", "addSelectedPanelDataProvider", "", "Lcom/intellij/ui/content/ContentManager;", "placeholderContent", "Lcom/intellij/ui/content/Content;", "getPlaceholderContent", "(Lcom/intellij/ui/content/ContentManager;)Lcom/intellij/ui/content/Content;", "select", "activation", "Lcom/android/tools/idea/streaming/core/ActivationLevel;", "removeAndDispose", "contentManager", "Lcom/intellij/openapi/actionSystem/AnActionEvent;", "getContentManager", "(Lcom/intellij/openapi/actionSystem/AnActionEvent;)Lcom/intellij/ui/content/ContentManager;", "containingDecorator", "Lcom/intellij/openapi/wm/impl/InternalDecorator;", "Ljava/awt/Component;", "getContainingDecorator", "(Ljava/awt/Component;)Lcom/intellij/openapi/wm/impl/InternalDecorator;", "isLocalEmulator", "deviceSerialNumber", "shortenTitleText", "title", "maxOf", "a", "b", "buildCache", "Lcom/github/benmanes/caffeine/cache/Cache;", "K", "V", "", "expiration", "buildCache-LRDsOJo", "(J)Lcom/github/benmanes/caffeine/cache/Cache;", "buildWeakCache", "buildWeakCache-LRDsOJo", "remove", "key", "(Lcom/github/benmanes/caffeine/cache/Cache;Ljava/lang/Object;)Ljava/lang/Object;", "deviceId", "getDeviceId", "(Lcom/intellij/ui/content/Content;)Lcom/android/tools/idea/streaming/core/StreamingDeviceId;", "setDeviceId", "(Lcom/intellij/ui/content/Content;Lcom/android/tools/idea/streaming/core/StreamingDeviceId;)V", "avdFolder", "Ljava/nio/file/Path;", "getAvdFolder", "(Lcom/android/tools/idea/streaming/core/StreamingDeviceId;)Ljava/nio/file/Path;", "findPairedPhoneAvd", "Lcom/android/sdklib/internal/avd/AvdInfo;", "avd", "tracingId", "getTracingId", "(Lcom/intellij/ui/content/Content;)Ljava/lang/String;", "temporarilyRemoved", "getTemporarilyRemoved", "intellij.android.streaming"})
@SourceDebugExtension(value={"SMAP\nStreamingToolWindowManager.kt\nKotlin\n*S Kotlin\n*F\n+ 1 StreamingToolWindowManager.kt\ncom/android/tools/idea/streaming/core/StreamingToolWindowManagerKt\n+ 2 Transform.kt\nkotlinx/coroutines/flow/FlowKt__TransformKt\n+ 3 Emitters.kt\nkotlinx/coroutines/flow/FlowKt__EmittersKt\n+ 4 SafeCollector.common.kt\nkotlinx/coroutines/flow/internal/SafeCollector_commonKt\n+ 5 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 6 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 7 StreamingUtils.kt\ncom/android/tools/idea/streaming/core/StreamingUtilsKt\n*L\n1#1,1781:1\n49#2:1782\n51#2:1786\n46#3:1783\n51#3:1785\n105#4:1784\n777#5:1787\n873#5,2:1788\n1068#5:1790\n777#5:1791\n873#5,2:1792\n1068#5:1794\n1#6:1795\n240#7:1796\n*S KotlinDebug\n*F\n+ 1 StreamingToolWindowManager.kt\ncom/android/tools/idea/streaming/core/StreamingToolWindowManagerKt\n*L\n1562#1:1782\n1562#1:1786\n1562#1:1783\n1562#1:1785\n1562#1:1784\n1573#1:1787\n1573#1:1788,2\n1574#1:1790\n1579#1:1791\n1579#1:1792,2\n1580#1:1794\n1643#1:1796\n*E\n"})
public final class StreamingToolWindowManagerKt {
    @NotNull
    private static final String DEVICE_FRAME_VISIBLE_PROPERTY = "com.android.tools.idea.streaming.emulator.frame.visible";
    private static final boolean DEVICE_FRAME_VISIBLE_DEFAULT = true;
    @NotNull
    private static final String ZOOM_TOOLBAR_VISIBLE_PROPERTY = "com.android.tools.idea.streaming.zoom.toolbar.visible";
    private static final boolean ZOOM_TOOLBAR_VISIBLE_DEFAULT = true;
    private static final long EMULATOR_DISCOVERY_INTERVAL_MILLIS = 1000L;
    @NotNull
    private static final Key<StreamingDeviceId> CONTENT_DEVICE_ID_KEY;
    private static final long ATTENTION_REQUEST_EXPIRATION;
    private static final long REMOTE_DEVICE_REQUEST_EXPIRATION;
    private static final long AUTO_RECONNECTION_TIMEOUT;
    private static final long EMULATOR_TERMINATION_TIMEOUT;
    @VisibleForTesting
    @NotNull
    private static final Icon INACTIVE_ICON;
    @VisibleForTesting
    @NotNull
    private static final Icon LIVE_ICON;
    @NotNull
    private static final Logger logger;

    @NotNull
    public static final Icon getINACTIVE_ICON() {
        return INACTIVE_ICON;
    }

    @NotNull
    public static final Icon getLIVE_ICON() {
        return LIVE_ICON;
    }

    private static final Flow<Map<String, ConnectedDevice>> mirrorableDevicesBySerialNumber(DeviceProvisioner $this$mirrorableDevicesBySerialNumber) {
        Flow<List<ConnectedDevice>> $this$map$iv = StreamingToolWindowManagerKt.connectedDevices($this$mirrorableDevicesBySerialNumber);
        boolean $i$f$map = false;
        Flow<List<ConnectedDevice>> $this$unsafeTransform$iv$iv = $this$map$iv;
        boolean $i$f$unsafeTransform = false;
        boolean $i$f$unsafeFlow = false;
        return (Flow)new Flow<Map<String, ? extends ConnectedDevice>>($this$unsafeTransform$iv$iv){
            final /* synthetic */ Flow $this_unsafeTransform$inlined;
            {
                this.$this_unsafeTransform$inlined = flow;
            }

            public Object collect(FlowCollector collector, Continuation $completion) {
                Continuation continuation = $completion;
                FlowCollector $this$unsafeTransform_u24lambda_u240 = collector;
                boolean bl = false;
                Object object = this.$this_unsafeTransform$inlined.collect(new FlowCollector($this$unsafeTransform_u24lambda_u240){
                    final /* synthetic */ FlowCollector $this_unsafeFlow;
                    {
                        this.$this_unsafeFlow = $receiver;
                    }

                    /*
                     * Unable to fully structure code
                     * Could not resolve type clashes
                     */
                    public final Object emit(Object var1_1, Continuation $completion) {
                        if (!($completion instanceof mirrorableDevicesBySerialNumber$$inlined$map$1$2$1)) ** GOTO lbl-1000
                        var3_3 = $completion;
                        if ((var3_3.label & -2147483648) != 0) {
                            var3_3.label -= -2147483648;
                        } else lbl-1000:
                        // 2 sources

                        {
                            $continuation = new ContinuationImpl(this, $completion){
                                /* synthetic */ Object result;
                                int label;
                                Object L$0;
                                final /* synthetic */ mirrorableDevicesBySerialNumber$$inlined$map$1$2 this$0;
                                Object L$1;
                                Object L$2;
                                Object L$3;
                                {
                                    this.this$0 = this$0;
                                    super($completion);
                                }

                                public final Object invokeSuspend(Object $result) {
                                    this.result = $result;
                                    this.label |= Integer.MIN_VALUE;
                                    return this.this$0.emit(null, (Continuation)this);
                                }
                            };
                        }
                        $result = $continuation.result;
                        var5_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                        switch ($continuation.label) {
                            case 0: {
                                ResultKt.throwOnFailure((Object)$result);
                                var6_6 = value;
                                $this$map_u24lambda_u245 = this.$this_unsafeFlow;
                                $i$a$-unsafeTransform-FlowKt__TransformKt$map$1 = false;
                                var9_10 = $this$map_u24lambda_u245;
                                (Continuation)$continuation;
                                connectedDevices = (List)value;
                                $i$a$-map-StreamingToolWindowManagerKt$mirrorableDevicesBySerialNumber$1 = false;
                                $this$filter$iv = connectedDevices;
                                $i$f$filter = false;
                                var14_15 = $this$filter$iv;
                                destination$iv$iv /* !! */  = new ArrayList<E>();
                                $i$f$filterTo = false;
                                var17_20 = $this$filterTo$iv$iv.iterator();
lbl26:
                                // 3 sources

                                while (var17_20.hasNext()) {
                                    element$iv$iv = var17_20.next();
                                    it = (ConnectedDevice)element$iv$iv;
                                    $i$a$-filter-StreamingToolWindowManagerKt$mirrorableDevicesBySerialNumber$1$1 = false;
                                    $continuation.L$0 = var9_10;
                                    $continuation.L$1 = destination$iv$iv /* !! */ ;
                                    $continuation.L$2 = var17_20;
                                    $continuation.L$3 = element$iv$iv;
                                    $continuation.label = 1;
                                    v0 = StreamingToolWindowManagerKt.access$isMirrorable(it.getState(), (Continuation)$continuation);
                                    if (v0 == var5_5) {
                                        return var5_5;
                                    }
                                    ** GOTO lbl52
                                }
                                break;
                            }
                            case 1: {
                                $i$a$-unsafeTransform-FlowKt__TransformKt$map$1 = false;
                                $i$a$-map-StreamingToolWindowManagerKt$mirrorableDevicesBySerialNumber$1 = false;
                                $i$f$filter = false;
                                $i$f$filterTo = false;
                                $i$a$-filter-StreamingToolWindowManagerKt$mirrorableDevicesBySerialNumber$1$1 = false;
                                element$iv$iv = $continuation.L$3;
                                var17_20 = (Iterator<T>)$continuation.L$2;
                                destination$iv$iv /* !! */  = (Collection)$continuation.L$1;
                                var9_10 = (FlowCollector)$continuation.L$0;
                                ResultKt.throwOnFailure((Object)$result);
                                v0 = $result;
lbl52:
                                // 2 sources

                                if (!((Boolean)v0).booleanValue()) ** GOTO lbl26
                                destination$iv$iv /* !! */ .add(element$iv$iv);
                                ** GOTO lbl26
                            }
                        }
                        $this$associateBy$iv = (List)destination$iv$iv /* !! */ ;
                        $i$f$associateBy = false;
                        capacity$iv = RangesKt.coerceAtLeast((int)MapsKt.mapCapacity((int)CollectionsKt.collectionSizeOrDefault((Iterable)$this$associateBy$iv, (int)10)), (int)16);
                        destination$iv$iv /* !! */  = $this$associateBy$iv;
                        destination$iv$iv = new LinkedHashMap<K, V>(capacity$iv);
                        $i$f$associateByTo = false;
                        for (T element$iv$iv : $this$associateByTo$iv$iv) {
                            $i$a$-filter-StreamingToolWindowManagerKt$mirrorableDevicesBySerialNumber$1$1 = (ConnectedDevice)element$iv$iv;
                            var21_27 = destination$iv$iv;
                            $i$a$-associateBy-StreamingToolWindowManagerKt$mirrorableDevicesBySerialNumber$1$2 = false;
                            var21_27.put(StreamingToolWindowManagerKt.access$getSerialNumber(it.getState()), element$iv$iv);
                        }
                        $continuation.L$0 = null;
                        $continuation.L$1 = null;
                        $continuation.L$2 = null;
                        $continuation.L$3 = null;
                        $continuation.label = 2;
                        v1 = var9_10.emit((Object)destination$iv$iv, (Continuation)$continuation);
                        if (v1 == var5_5) {
                            return var5_5;
                        }
                        ** GOTO lbl82
                        {
                            case 2: {
                                $i$a$-unsafeTransform-FlowKt__TransformKt$map$1 = false;
                                ResultKt.throwOnFailure((Object)$result);
                                v1 = $result;
lbl82:
                                // 2 sources

                                return Unit.INSTANCE;
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }
                }, $completion);
                if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                    return object;
                }
                return Unit.INSTANCE;
            }
        };
    }

    private static final Flow<List<ConnectedDevice>> connectedDevices(DeviceProvisioner $this$connectedDevices) {
        return FlowUtilKt.mapStateNotNull((DeviceProvisioner)$this$connectedDevices, StreamingToolWindowManagerKt::connectedDevices$lambda$0);
    }

    /*
     * Unable to fully structure code
     */
    private static final List<DeviceHandle> reservedAndStartableDevices(DeviceProvisioner $this$reservedAndStartableDevices) {
        $this$filter$iv = (Iterable)$this$reservedAndStartableDevices.getDevices().getValue();
        $i$f$filter = false;
        var3_3 = $this$filter$iv;
        destination$iv$iv = new ArrayList<E>();
        $i$f$filterTo = false;
        for (T element$iv$iv : $this$filterTo$iv$iv) {
            it = (DeviceHandle)element$iv$iv;
            $i$a$-filter-StreamingToolWindowManagerKt$reservedAndStartableDevices$1 = false;
            v0 = it.getState().getReservation();
            if ((v0 != null ? v0.getState() : null) != ReservationState.ACTIVE) ** GOTO lbl-1000
            v1 = it.getActivationAction();
            v2 = v1 != null && (v1 = v1.getPresentation()) != null && (v1 = (DeviceAction.Presentation)v1.getValue()) != null ? v1.getEnabled() : false;
            if (v2) {
                v3 = true;
            } else lbl-1000:
            // 2 sources

            {
                v3 = false;
            }
            if (!v3) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        $this$sortedBy$iv = (List)destination$iv$iv;
        $i$f$sortedBy = false;
        return CollectionsKt.sortedWith((Iterable)$this$sortedBy$iv, (Comparator)new Comparator(){

            public final int compare(T a, T b) {
                DeviceHandle it = (DeviceHandle)a;
                boolean bl = false;
                Comparable comparable = (Comparable)((Object)DeviceConfigurationKt.composeDeviceName$default(it.getState().getProperties(), false, 1, null));
                it = (DeviceHandle)b;
                Comparable comparable2 = comparable;
                bl = false;
                return ComparisonsKt.compareValues((Comparable)comparable2, (Comparable)((Comparable)((Object)DeviceConfigurationKt.composeDeviceName$default(it.getState().getProperties(), false, 1, null))));
            }
        });
    }

    /*
     * WARNING - void declaration
     */
    private static final List<DeviceTemplate> reservableDevices(DeviceProvisioner $this$reservableDevices) {
        void $this$filterTo$iv$iv;
        Iterable $this$filter$iv = (Iterable)$this$reservableDevices.getTemplates().getValue();
        boolean $i$f$filter = false;
        Iterable iterable = $this$filter$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterTo = false;
        for (Object element$iv$iv : $this$filterTo$iv$iv) {
            DeviceTemplate it = (DeviceTemplate)element$iv$iv;
            boolean bl = false;
            if (!(Intrinsics.areEqual((Object)it.getProperties().isRemote(), (Object)true) && ((DeviceAction.Presentation)it.getActivationAction().getPresentation().getValue()).getEnabled())) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        Iterable $this$sortedBy$iv = (List)destination$iv$iv;
        boolean $i$f$sortedBy = false;
        return CollectionsKt.sortedWith((Iterable)$this$sortedBy$iv, (Comparator)new Comparator(){

            public final int compare(T a, T b) {
                DeviceTemplate it = (DeviceTemplate)a;
                boolean bl = false;
                Comparable comparable = (Comparable)((Object)DeviceConfigurationKt.composeDeviceName$default(it.getProperties(), false, 1, null));
                it = (DeviceTemplate)b;
                Comparable comparable2 = comparable;
                bl = false;
                return ComparisonsKt.compareValues((Comparable)comparable2, (Comparable)((Comparable)((Object)DeviceConfigurationKt.composeDeviceName$default(it.getProperties(), false, 1, null))));
            }
        });
    }

    /*
     * Unable to fully structure code
     */
    private static final Object isMirrorable(DeviceState.Connected var0, Continuation<? super Boolean> $completion) {
        block12: {
            if (!($completion instanceof isMirrorable.1)) ** GOTO lbl-1000
            var11_2 = $completion;
            if ((var11_2.label & -2147483648) != 0) {
                var11_2.label -= -2147483648;
            } else lbl-1000:
            // 2 sources

            {
                $continuation = new ContinuationImpl($completion){
                    Object L$0;
                    Object L$1;
                    /* synthetic */ Object result;
                    int label;

                    @Nullable
                    public final Object invokeSuspend(@NotNull Object $result) {
                        this.result = $result;
                        this.label |= Integer.MIN_VALUE;
                        return StreamingToolWindowManagerKt.access$isMirrorable(null, (Continuation)this);
                    }
                };
            }
            $result = $continuation.result;
            var12_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
            switch ($continuation.label) {
                case 0: {
                    ResultKt.throwOnFailure((Object)$result);
                    if (!$this$isMirrorable.isOnline()) {
                        return Boxing.boxBoolean((boolean)false);
                    }
                    deviceSerialNumber = StreamingToolWindowManagerKt.getSerialNumber($this$isMirrorable);
                    if (!StreamingToolWindowManagerKt.isLocalEmulator(deviceSerialNumber)) break;
                    if (!((Boolean)StudioFlags.DEVICE_MIRRORING_STANDALONE_EMULATORS.get()).booleanValue()) {
                        return Boxing.boxBoolean((boolean)false);
                    }
                    $continuation.L$0 = $this$isMirrorable;
                    $continuation.L$1 = deviceSerialNumber;
                    $continuation.label = 1;
                    v0 = RunningEmulatorCatalog.Companion.getInstance().updateNow().await((Continuation)$continuation);
                    if (v0 == var12_4) {
                        return var12_4;
                    }
                    ** GOTO lbl31
                }
                case 1: {
                    deviceSerialNumber = (String)$continuation.L$1;
                    $this$isMirrorable = (DeviceState.Connected)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl31:
                    // 2 sources

                    emulators = (Set)v0;
                    var5_8 = emulators;
                    for (T var7_10 : var5_8) {
                        it = (EmulatorController)var7_10;
                        $i$a$-find-StreamingToolWindowManagerKt$isMirrorable$emulator$1 = false;
                        if (!Intrinsics.areEqual((Object)("emulator-" + it.getEmulatorId().getSerialPort()), (Object)deviceSerialNumber)) continue;
                        v1 = var7_10;
                        ** GOTO lbl40
                    }
                    v1 = null;
lbl40:
                    // 2 sources

                    emulator = v1;
                    if (emulator == null || emulator.getEmulatorId().isEmbedded()) {
                        return Boxing.boxBoolean((boolean)false);
                    }
                    break block12;
                }
            }
            if (Intrinsics.areEqual((Object)$this$isMirrorable.getProperties().isVirtual(), (Object)Boxing.boxBoolean((boolean)true)) && !((Boolean)StudioFlags.DEVICE_MIRRORING_REMOTE_EMULATORS.get()).booleanValue()) {
                return Boxing.boxBoolean((boolean)false);
            }
        }
        apiLevel = (v2 = $this$isMirrorable.getProperties().getAndroidVersion()) != null && (v2 = v2.getAndroidApiLevel()) != null ? v2.getMajorVersion() : 37;
        return Boxing.boxBoolean((boolean)(apiLevel >= 26 && ($this$isMirrorable.getProperties().getDeviceType() != DeviceType.WEAR || apiLevel >= 30) && $this$isMirrorable.getProperties().getPrimaryAbi() != null));
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private static final String getSerialNumber(DeviceState.Connected $this$serialNumber) {
        return ConnectedDeviceKt.getSerialNumber((com.android.adblib.ConnectedDevice)$this$serialNumber.getConnectedDevice());
    }

    private static final void addSelectedPanelDataProvider(ContentManager $this$addSelectedPanelDataProvider) {
        $this$addSelectedPanelDataProvider.addUiDataProvider(arg_0 -> StreamingToolWindowManagerKt.addSelectedPanelDataProvider$lambda$0($this$addSelectedPanelDataProvider, arg_0));
    }

    private static final Content getPlaceholderContent(ContentManager $this$placeholderContent) {
        Content content2;
        if ($this$placeholderContent.getContentCount() != 1) {
            return null;
        }
        Content content3 = content2 = $this$placeholderContent.getContent(0);
        return (content3 != null ? StreamingToolWindowManagerKt.getDeviceId(content3) : null) == null ? content2 : null;
    }

    private static final void select(Content $this$select, ActivationLevel activation) {
        block0: {
            ContentManager contentManager = $this$select.getManager();
            if (contentManager == null) break block0;
            contentManager.setSelectedContent($this$select, activation.compareTo((Enum)ActivationLevel.ACTIVATE_TAB) >= 0);
        }
    }

    private static final void removeAndDispose(Content $this$removeAndDispose) {
        block0: {
            ContentManager contentManager = $this$removeAndDispose.getManager();
            if (contentManager == null) break block0;
            contentManager.removeContent($this$removeAndDispose, true);
        }
    }

    private static final ContentManager getContentManager(AnActionEvent $this$contentManager) {
        ContentManager contentManager = (ContentManager)$this$contentManager.getData(PlatformDataKeys.CONTENT_MANAGER);
        if (contentManager != null) {
            return contentManager;
        }
        Component component = (Component)$this$contentManager.getData(PlatformCoreDataKeys.CONTEXT_COMPONENT);
        return component != null && (component = StreamingToolWindowManagerKt.getContainingDecorator(component)) != null ? component.getContentManager() : null;
    }

    private static final InternalDecorator getContainingDecorator(Component $this$containingDecorator) {
        Component $this$findAncestor$iv = $this$containingDecorator;
        boolean $i$f$findAncestor = false;
        return (InternalDecorator)ComponentUtil.getStrictParentOfType(InternalDecorator.class, (Component)$this$findAncestor$iv);
    }

    private static final boolean isLocalEmulator(String deviceSerialNumber) {
        return StringsKt.startsWith$default((String)deviceSerialNumber, (String)"emulator-", (boolean)false, (int)2, null);
    }

    private static final String shortenTitleText(String title2) {
        String string = StringUtil.shortenTextWithEllipsis((String)title2, (int)25, (int)6);
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"shortenTextWithEllipsis(...)");
        return string;
    }

    private static final ActivationLevel maxOf(ActivationLevel a, ActivationLevel b) {
        return b == null ? a : (a == null ? b : (ActivationLevel)((Object)ComparisonsKt.maxOf((Comparable)((Comparable)((Object)a)), (Comparable)((Comparable)((Object)b)))));
    }

    private static final <K, V> Cache<K, V> buildCache-LRDsOJo(long expiration) {
        Caffeine caffeine = Caffeine.newBuilder();
        long l = expiration;
        int n = Duration.getNanosecondsComponent-impl((long)l);
        long l2 = Duration.getInWholeSeconds-impl((long)l);
        java.time.Duration duration = java.time.Duration.ofSeconds(l2, n);
        Intrinsics.checkNotNullExpressionValue((Object)duration, (String)"toComponents-impl(...)");
        Cache cache = caffeine.expireAfterWrite(duration).build();
        Intrinsics.checkNotNullExpressionValue((Object)cache, (String)"build(...)");
        return cache;
    }

    private static final <K, V> Cache<K, V> buildWeakCache-LRDsOJo(long expiration) {
        Caffeine caffeine = Caffeine.newBuilder().weakKeys().weakValues();
        long l = expiration;
        int n = Duration.getNanosecondsComponent-impl((long)l);
        long l2 = Duration.getInWholeSeconds-impl((long)l);
        java.time.Duration duration = java.time.Duration.ofSeconds(l2, n);
        Intrinsics.checkNotNullExpressionValue((Object)duration, (String)"toComponents-impl(...)");
        Cache cache = caffeine.expireAfterWrite(duration).build();
        Intrinsics.checkNotNullExpressionValue((Object)cache, (String)"build(...)");
        return cache;
    }

    private static final <K, V> V remove(Cache<K, V> $this$remove, K key) {
        Object object;
        Object object2 = $this$remove.getIfPresent(key);
        if (object2 != null) {
            Object object3;
            Object it = object3 = object2;
            boolean bl = false;
            $this$remove.invalidate(key);
            object = object3;
        } else {
            object = null;
        }
        return (V)object;
    }

    private static final StreamingDeviceId getDeviceId(Content $this$deviceId) {
        return (StreamingDeviceId)CONTENT_DEVICE_ID_KEY.get((UserDataHolder)$this$deviceId);
    }

    private static final void setDeviceId(Content $this$deviceId, StreamingDeviceId deviceId) {
        CONTENT_DEVICE_ID_KEY.set((UserDataHolder)$this$deviceId, (Object)deviceId);
    }

    private static final Path getAvdFolder(StreamingDeviceId $this$avdFolder) {
        Object object = $this$avdFolder instanceof StreamingDeviceId.EmulatorDeviceId ? (StreamingDeviceId.EmulatorDeviceId)$this$avdFolder : null;
        return object != null && (object = ((StreamingDeviceId.EmulatorDeviceId)object).getEmulatorId()) != null ? ((EmulatorId)object).getAvdFolder() : null;
    }

    private static final AvdInfo findPairedPhoneAvd(DeviceProvisioner $this$findPairedPhoneAvd, AvdInfo avd) {
        Object v3;
        block5: {
            DeviceHandle pairedPhoneHandle;
            Object object;
            Object v1;
            Object object22;
            block4: {
                List devices2 = (List)$this$findPairedPhoneAvd.getDevices().getValue();
                DeviceHandle handle = StreamingUtilsKt.findByAvdFolder(devices2, avd.getDataFolderPath());
                DeviceHandle deviceHandle = handle;
                if (deviceHandle == null || (deviceHandle = deviceHandle.getState()) == null || (deviceHandle = deviceHandle.getProperties()) == null || (deviceHandle = deviceHandle.getPairedPhoneId()) == null) {
                    return null;
                }
                DeviceHandle pairedPhoneId = deviceHandle;
                Iterable iterable = devices2;
                for (Object object22 : iterable) {
                    DeviceHandle it = (DeviceHandle)object22;
                    boolean bl = false;
                    if (!Intrinsics.areEqual((Object)it.getId(), (Object)pairedPhoneId)) continue;
                    v1 = object22;
                    break block4;
                }
                v1 = null;
            }
            if ((object = (pairedPhoneHandle = (DeviceHandle)v1)) == null || (object = StreamingUtilsKt.getAvdFolder(object)) == null) {
                return null;
            }
            Object pairedPhoneFolder = object;
            AvdManagerConnection avdManager = AvdManagerConnection.Companion.getDefaultAvdManagerConnection();
            object22 = avdManager.getAvds(false);
            Iterator iterator2 = object22.iterator();
            while (iterator2.hasNext()) {
                Object t = iterator2.next();
                AvdInfo it = (AvdInfo)t;
                boolean bl = false;
                if (!Intrinsics.areEqual((Object)it.getDataFolderPath(), (Object)pairedPhoneFolder)) continue;
                v3 = t;
                break block5;
            }
            v3 = null;
        }
        return v3;
    }

    private static final String getTracingId(Content $this$tracingId) {
        Content content2 = $this$tracingId;
        return TraceUtils.getSimpleId((Object)$this$tracingId) + " " + (content2 != null ? content2.getDescription() : null);
    }

    private static final String getTemporarilyRemoved(Content $this$temporarilyRemoved) {
        return (Boolean)Content.TEMPORARY_REMOVED_KEY.get((UserDataHolder)$this$temporarilyRemoved, (Object)false) != false ? "temporarily removed" : "";
    }

    private static final ConnectedDevice connectedDevices$lambda$0(DeviceHandle handle, DeviceState state2) {
        ConnectedDevice connectedDevice2;
        Intrinsics.checkNotNullParameter((Object)handle, (String)"handle");
        Intrinsics.checkNotNullParameter((Object)state2, (String)"state");
        DeviceState.Connected connected = state2 instanceof DeviceState.Connected ? (DeviceState.Connected)state2 : null;
        if (connected != null) {
            DeviceState.Connected it = connected;
            boolean bl = false;
            connectedDevice2 = new ConnectedDevice(handle, it);
        } else {
            connectedDevice2 = null;
        }
        return connectedDevice2;
    }

    private static final void addSelectedPanelDataProvider$lambda$0(ContentManager $this_addSelectedPanelDataProvider, DataSink sink) {
        Intrinsics.checkNotNullParameter((Object)sink, (String)"sink");
        Content content2 = $this_addSelectedPanelDataProvider.getSelectedContent();
        DataSink.Companion.uiDataSnapshot(sink, (Object)(content2 != null ? content2.getComponent() : null));
    }

    public static final /* synthetic */ Cache access$buildCache-LRDsOJo(long expiration) {
        return StreamingToolWindowManagerKt.buildCache-LRDsOJo(expiration);
    }

    public static final /* synthetic */ long access$getATTENTION_REQUEST_EXPIRATION$p() {
        return ATTENTION_REQUEST_EXPIRATION;
    }

    public static final /* synthetic */ long access$getAUTO_RECONNECTION_TIMEOUT$p() {
        return AUTO_RECONNECTION_TIMEOUT;
    }

    public static final /* synthetic */ Cache access$buildWeakCache-LRDsOJo(long expiration) {
        return StreamingToolWindowManagerKt.buildWeakCache-LRDsOJo(expiration);
    }

    public static final /* synthetic */ long access$getREMOTE_DEVICE_REQUEST_EXPIRATION$p() {
        return REMOTE_DEVICE_REQUEST_EXPIRATION;
    }

    public static final /* synthetic */ boolean access$isLocalEmulator(String deviceSerialNumber) {
        return StreamingToolWindowManagerKt.isLocalEmulator(deviceSerialNumber);
    }

    public static final /* synthetic */ void access$select(Content $receiver, ActivationLevel activation) {
        StreamingToolWindowManagerKt.select($receiver, activation);
    }

    public static final /* synthetic */ StreamingDeviceId access$getDeviceId(Content $receiver) {
        return StreamingToolWindowManagerKt.getDeviceId($receiver);
    }

    public static final /* synthetic */ void access$removeAndDispose(Content $receiver) {
        StreamingToolWindowManagerKt.removeAndDispose($receiver);
    }

    public static final /* synthetic */ void access$addSelectedPanelDataProvider(ContentManager $receiver) {
        StreamingToolWindowManagerKt.addSelectedPanelDataProvider($receiver);
    }

    public static final /* synthetic */ InternalDecorator access$getContainingDecorator(Component $receiver) {
        return StreamingToolWindowManagerKt.getContainingDecorator($receiver);
    }

    public static final /* synthetic */ Object access$remove(Cache $receiver, Object key) {
        return StreamingToolWindowManagerKt.remove($receiver, key);
    }

    public static final /* synthetic */ String access$shortenTitleText(String title2) {
        return StreamingToolWindowManagerKt.shortenTitleText(title2);
    }

    public static final /* synthetic */ void access$setDeviceId(Content $receiver, StreamingDeviceId deviceId) {
        StreamingToolWindowManagerKt.setDeviceId($receiver, deviceId);
    }

    public static final /* synthetic */ Content access$getPlaceholderContent(ContentManager $receiver) {
        return StreamingToolWindowManagerKt.getPlaceholderContent($receiver);
    }

    public static final /* synthetic */ Path access$getAvdFolder(StreamingDeviceId $receiver) {
        return StreamingToolWindowManagerKt.getAvdFolder($receiver);
    }

    public static final /* synthetic */ Logger access$getLogger$p() {
        return logger;
    }

    public static final /* synthetic */ String access$getTracingId(Content $receiver) {
        return StreamingToolWindowManagerKt.getTracingId($receiver);
    }

    public static final /* synthetic */ ActivationLevel access$maxOf(ActivationLevel a, ActivationLevel b) {
        return StreamingToolWindowManagerKt.maxOf(a, b);
    }

    public static final /* synthetic */ List access$reservedAndStartableDevices(DeviceProvisioner $receiver) {
        return StreamingToolWindowManagerKt.reservedAndStartableDevices($receiver);
    }

    public static final /* synthetic */ List access$reservableDevices(DeviceProvisioner $receiver) {
        return StreamingToolWindowManagerKt.reservableDevices($receiver);
    }

    public static final /* synthetic */ Flow access$mirrorableDevicesBySerialNumber(DeviceProvisioner $receiver) {
        return StreamingToolWindowManagerKt.mirrorableDevicesBySerialNumber($receiver);
    }

    public static final /* synthetic */ ContentManager access$getContentManager(AnActionEvent $receiver) {
        return StreamingToolWindowManagerKt.getContentManager($receiver);
    }

    public static final /* synthetic */ long access$getEMULATOR_TERMINATION_TIMEOUT$p() {
        return EMULATOR_TERMINATION_TIMEOUT;
    }

    public static final /* synthetic */ AvdInfo access$findPairedPhoneAvd(DeviceProvisioner $receiver, AvdInfo avd) {
        return StreamingToolWindowManagerKt.findPairedPhoneAvd($receiver, avd);
    }

    public static final /* synthetic */ String access$getTemporarilyRemoved(Content $receiver) {
        return StreamingToolWindowManagerKt.getTemporarilyRemoved($receiver);
    }

    public static final /* synthetic */ Object access$isMirrorable(DeviceState.Connected $receiver, Continuation $completion) {
        return StreamingToolWindowManagerKt.isMirrorable($receiver, (Continuation<? super Boolean>)$completion);
    }

    public static final /* synthetic */ String access$getSerialNumber(DeviceState.Connected $receiver) {
        return StreamingToolWindowManagerKt.getSerialNumber($receiver);
    }

    static {
        Key key = Key.create((String)"StreamingDeviceId");
        Intrinsics.checkNotNullExpressionValue((Object)key, (String)"create(...)");
        CONTENT_DEVICE_ID_KEY = key;
        ATTENTION_REQUEST_EXPIRATION = DurationKt.toDuration((int)30, (DurationUnit)DurationUnit.SECONDS);
        REMOTE_DEVICE_REQUEST_EXPIRATION = DurationKt.toDuration((int)60, (DurationUnit)DurationUnit.SECONDS);
        AUTO_RECONNECTION_TIMEOUT = DurationKt.toDuration((int)5, (DurationUnit)DurationUnit.SECONDS);
        EMULATOR_TERMINATION_TIMEOUT = DurationKt.toDuration((int)20, (DurationUnit)DurationUnit.SECONDS);
        Icon icon = StudioIcons.Shell.ToolWindows.EMULATOR;
        Intrinsics.checkNotNullExpressionValue((Object)icon, (String)"EMULATOR");
        INACTIVE_ICON = icon;
        LIVE_ICON = new BadgeIconSupplier(INACTIVE_ICON).getLiveIndicatorIcon();
        Logger logger = Logger.getInstance(StreamingToolWindowManager.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        StreamingToolWindowManagerKt.logger = logger;
    }
}

