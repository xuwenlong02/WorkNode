/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.SdkConstants
 *  com.android.adblib.ConnectedDevice
 *  com.android.adblib.ConnectedDeviceKt
 *  com.android.sdklib.deviceprovisioner.DeviceHandle
 *  com.android.sdklib.deviceprovisioner.DeviceType
 *  com.android.tools.idea.ui.screenshot.ScreenshotImage
 *  com.android.tools.idea.ui.screenshot.ShellCommandScreenshotProvider
 *  com.android.tools.idea.ui.uidump.CurrentFocusedAppProvider
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.util.Disposer
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.device;

import com.android.SdkConstants;
import com.android.adblib.ConnectedDevice;
import com.android.adblib.ConnectedDeviceKt;
import com.android.sdklib.deviceprovisioner.DeviceHandle;
import com.android.sdklib.deviceprovisioner.DeviceType;
import com.android.studio.ml.designer.compose.preview.UtilsKt;
import com.android.studio.ml.device.DevicesKt;
import com.android.studio.ml.device.ScreenshotToolHandler;
import com.android.studio.ml.device.ScreenshotToolPayload;
import com.android.tools.idea.ui.screenshot.ScreenshotImage;
import com.android.tools.idea.ui.screenshot.ShellCommandScreenshotProvider;
import com.android.tools.idea.ui.uidump.CurrentFocusedAppProvider;
import com.google.studiobot.agentsdk.tools.ToolContext;
import com.google.studiobot.agentsdk.tools.ToolHandler;
import com.google.studiobot.agentsdk.trajectory.MutableToolCallStep;
import com.google.studiobot.agentsdk.trajectory.Trajectory;
import com.google.studiobot.datamodel.data.Blob;
import com.google.studiobot.datamodel.data.MimeType;
import com.google.studiobot.datamodel.tools.Response;
import com.google.studiobot.datamodel.tools.ToolExecutionStatus;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.util.Disposer;
import java.util.List;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00004\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\b\u0002\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u001e\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000b2\u0006\u0010\f\u001a\u00020\rH\u0096@\u00a2\u0006\u0002\u0010\u000eJ\u001e\u0010\u000f\u001a\u00020\u00102\u0006\u0010\n\u001a\u00020\u000b2\u0006\u0010\u0011\u001a\u00020\u0012H\u0082@\u00a2\u0006\u0002\u0010\u0013R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007\u00a8\u0006\u0014"}, d2={"Lcom/android/studio/ml/device/ScreenshotToolHandler;", "Lcom/google/studiobot/agentsdk/tools/ToolHandler;", "context", "Lcom/google/studiobot/agentsdk/tools/ToolContext;", "<init>", "(Lcom/google/studiobot/agentsdk/tools/ToolContext;)V", "getContext", "()Lcom/google/studiobot/agentsdk/tools/ToolContext;", "run", "", "step", "Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;", "trajectory", "Lcom/google/studiobot/agentsdk/trajectory/Trajectory;", "(Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;Lcom/google/studiobot/agentsdk/trajectory/Trajectory;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "handle", "Lcom/google/studiobot/datamodel/tools/Response;", "device", "Lcom/android/sdklib/deviceprovisioner/DeviceHandle;", "(Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;Lcom/android/sdklib/deviceprovisioner/DeviceHandle;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.android"})
final class ScreenshotToolHandler
implements ToolHandler {
    @NotNull
    private final ToolContext context;

    public ScreenshotToolHandler(@NotNull ToolContext context2) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        this.context = context2;
    }

    @NotNull
    public final ToolContext getContext() {
        return this.context;
    }

    /*
     * Unable to fully structure code
     */
    @Override
    @Nullable
    public Object run(@NotNull MutableToolCallStep var1_1, @NotNull Trajectory var2_2, @NotNull Continuation<? super Unit> $completion) {
        if (!($completion instanceof run.1)) ** GOTO lbl-1000
        var7_4 = $completion;
        if ((var7_4.label & -2147483648) != 0) {
            var7_4.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ ScreenshotToolHandler this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.run(null, null, (Continuation<? super Unit>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var8_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                step.updatePayload(new ScreenshotToolPayload(null, 1, null));
                $continuation.L$0 = step;
                $continuation.label = 1;
                v0 = DevicesKt.currentRunningDevices(this.context.getProject(), (Continuation<? super List<? extends DeviceHandle>>)$continuation);
                if (v0 == var8_6) {
                    return var8_6;
                }
                ** GOTO lbl23
            }
            case 1: {
                step = (MutableToolCallStep)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl23:
                // 2 sources

                devices = (List)v0;
                var5_8 = step;
                $continuation.L$0 = var5_8;
                $continuation.label = 2;
                v1 = DevicesKt.withExactlyOneDevice(devices, (Function2<? super DeviceHandle, ? super Continuation<? super Response>, ? extends Object>)((Function2)new Function2<DeviceHandle, Continuation<? super Response>, Object>(this, step, null){
                    int label;
                    /* synthetic */ Object L$0;
                    final /* synthetic */ ScreenshotToolHandler this$0;
                    final /* synthetic */ MutableToolCallStep $step;
                    {
                        this.this$0 = $receiver;
                        this.$step = $step;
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
                                DeviceHandle it = (DeviceHandle)this.L$0;
                                this.label = 1;
                                Object object3 = ScreenshotToolHandler.access$handle(this.this$0, this.$step, it, (Continuation)this);
                                if (object3 != object2) return object3;
                                return object2;
                            }
                            case 1: {
                                void $result;
                                ResultKt.throwOnFailure((Object)$result);
                                Object object3 = $result;
                                return object3;
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                        var var3_3 = new /* invalid duplicate definition of identical inner class */;
                        var3_3.L$0 = value;
                        return (Continuation)var3_3;
                    }

                    public final Object invoke(DeviceHandle p1, Continuation<? super Response> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (Continuation<? super Response>)$continuation);
                if (v1 == var8_6) {
                    return var8_6;
                }
                ** GOTO lbl35
            }
            case 2: {
                var5_8 = (MutableToolCallStep)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v1 = $result;
lbl35:
                // 2 sources

                var5_8.setResponse((Response)v1);
                return Unit.INSTANCE;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Unable to fully structure code
     * Could not resolve type clashes
     */
    private final Object handle(MutableToolCallStep var1_1, DeviceHandle var2_2, Continuation<? super Response> $completion) {
        if (!($completion instanceof handle.1)) ** GOTO lbl-1000
        var11_4 = $completion;
        if ((var11_4.label & -2147483648) != 0) {
            var11_4.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                Object L$1;
                Object L$2;
                Object L$3;
                /* synthetic */ Object result;
                final /* synthetic */ ScreenshotToolHandler this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return ScreenshotToolHandler.access$handle(this.this$0, null, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var12_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                v0 /* !! */  = device.getState().getConnectedDevice();
                if (v0 /* !! */  == null || (v0 /* !! */  = ConnectedDeviceKt.getSerialNumber((ConnectedDevice)v0 /* !! */ )) == null) {
                    return Response.Companion.error("Device disconnected unexpectedly", ToolExecutionStatus.ERROR_OCCURRED);
                }
                serialNumber = v0 /* !! */ ;
                v1 = this.context.getProject();
                v2 = device.getState().getProperties().getDeviceType();
                if (v2 == null) {
                    v2 = DeviceType.HANDHELD;
                }
                screenshotProvider = new ShellCommandScreenshotProvider(v1, serialNumber, v2, device.getState().getProperties().getTitle(), SdkConstants.PRIMARY_DISPLAY_ID, null);
                $continuation.L$0 = step;
                $continuation.L$1 = device;
                $continuation.L$2 = serialNumber;
                $continuation.L$3 = screenshotProvider;
                $continuation.label = 1;
                v3 = screenshotProvider.captureScreenshot((Continuation)$continuation);
                ** if (v3 != var12_6) goto lbl31
lbl30:
                // 1 sources

                return var12_6;
lbl31:
                // 1 sources

                ** GOTO lbl41
            }
            case 1: {
                screenshotProvider = (ShellCommandScreenshotProvider)$continuation.L$3;
                serialNumber = (String)$continuation.L$2;
                device = (DeviceHandle)$continuation.L$1;
                step = (MutableToolCallStep)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v3 = $result;
lbl41:
                // 2 sources

                screenshotImage = (ScreenshotImage)v3;
                $continuation.L$0 = step;
                $continuation.L$1 = device;
                $continuation.L$2 = serialNumber;
                $continuation.L$3 = screenshotProvider;
                $continuation.label = 2;
                v4 = this.context.getBlobFactory().createBlob(UtilsKt.getImageBytes(screenshotImage.getImage()), MimeType.Companion.getPNG-5GkL9EM(), (Continuation<? super Blob>)$continuation);
                ** if (v4 != var12_6) goto lbl50
lbl49:
                // 1 sources

                return var12_6;
lbl50:
                // 1 sources

                ** GOTO lbl60
            }
            case 2: {
                screenshotProvider = (ShellCommandScreenshotProvider)$continuation.L$3;
                serialNumber = (String)$continuation.L$2;
                device = (DeviceHandle)$continuation.L$1;
                step = (MutableToolCallStep)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v4 = $result;
lbl60:
                // 2 sources

                blobResult = (Blob)v4;
                step.updatePayload(new ScreenshotToolPayload(blobResult));
                $continuation.L$0 = device;
                $continuation.L$1 = screenshotProvider;
                $continuation.L$2 = blobResult;
                $continuation.L$3 = null;
                $continuation.label = 3;
                v5 = new CurrentFocusedAppProvider().focusedApp(this.context.getProject(), serialNumber, (Continuation)$continuation);
                ** if (v5 != var12_6) goto lbl70
lbl69:
                // 1 sources

                return var12_6;
lbl70:
                // 1 sources

                ** GOTO lbl79
            }
            case 3: {
                blobResult = (Blob)$continuation.L$2;
                screenshotProvider = (ShellCommandScreenshotProvider)$continuation.L$1;
                device = (DeviceHandle)$continuation.L$0;
                try {
                    ResultKt.throwOnFailure((Object)$result);
                    v5 = $result;
lbl79:
                    // 2 sources

                    currentFocus = (String)v5;
                    var9_13 = Response.Companion.success$default(Response.Companion, "Screenshot of " + device.getState().getProperties().getTitle() + " with the current focus:\n " + currentFocus, CollectionsKt.listOf((Object)blobResult), null, 4, null);
                    return var9_13;
                }
                catch (Throwable var7_11) {
                    throw var7_11;
                }
                finally {
                    Disposer.dispose((Disposable)((Disposable)screenshotProvider));
                }
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    public static final /* synthetic */ Object access$handle(ScreenshotToolHandler $this, MutableToolCallStep step2, DeviceHandle device, Continuation $completion) {
        return $this.handle(step2, device, (Continuation<? super Response>)$completion);
    }
}

