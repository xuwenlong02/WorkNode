/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.adblib.ConnectedDevice
 *  com.android.adblib.ConnectedDeviceKt
 *  com.android.sdklib.deviceprovisioner.DeviceHandle
 *  com.android.tools.idea.ui.input.ShellCommandInputProvider
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.device;

import com.android.adblib.ConnectedDevice;
import com.android.adblib.ConnectedDeviceKt;
import com.android.sdklib.deviceprovisioner.DeviceHandle;
import com.android.studio.ml.device.AdbShellInputArgs;
import com.android.studio.ml.device.AdbShellInputToolHandler;
import com.android.studio.ml.device.AdbShellInputToolKt;
import com.android.studio.ml.device.DevicesKt;
import com.android.studio.ml.device.Source;
import com.android.tools.idea.ui.input.ShellCommandInputProvider;
import com.google.studiobot.agentsdk.permissions.SharedPermissions;
import com.google.studiobot.agentsdk.tools.ToolContext;
import com.google.studiobot.agentsdk.tools.ToolHandler;
import com.google.studiobot.agentsdk.trajectory.MutableToolCallStep;
import com.google.studiobot.agentsdk.trajectory.Trajectory;
import com.google.studiobot.datamodel.tools.Response;
import com.google.studiobot.datamodel.tools.ToolExecutionStatus;
import java.util.List;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000,\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\b\u0002\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\u001e\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000b2\u0006\u0010\f\u001a\u00020\rH\u0096@\u00a2\u0006\u0002\u0010\u000eR\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u000f"}, d2={"Lcom/android/studio/ml/device/AdbShellInputToolHandler;", "Lcom/google/studiobot/agentsdk/tools/ToolHandler;", "context", "Lcom/google/studiobot/agentsdk/tools/ToolContext;", "args", "Lcom/android/studio/ml/device/AdbShellInputArgs;", "<init>", "(Lcom/google/studiobot/agentsdk/tools/ToolContext;Lcom/android/studio/ml/device/AdbShellInputArgs;)V", "run", "", "step", "Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;", "trajectory", "Lcom/google/studiobot/agentsdk/trajectory/Trajectory;", "(Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;Lcom/google/studiobot/agentsdk/trajectory/Trajectory;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.android"})
final class AdbShellInputToolHandler
implements ToolHandler {
    @NotNull
    private final ToolContext context;
    @NotNull
    private final AdbShellInputArgs args;

    public AdbShellInputToolHandler(@NotNull ToolContext context2, @NotNull AdbShellInputArgs args) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        this.context = context2;
        this.args = args;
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
                final /* synthetic */ AdbShellInputToolHandler this$0;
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
                step.updatePayload(AdbShellInputToolKt.access$createPayload(this.args));
                $continuation.L$0 = step;
                $continuation.label = 1;
                v0 = this.context.isPermissionApproved(step, SharedPermissions.INSTANCE.getDEVICE_ACCESS().request(), (Continuation<? super Boolean>)$continuation);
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

                if (!((Boolean)v0).booleanValue()) {
                    return Unit.INSTANCE;
                }
                $continuation.L$0 = step;
                $continuation.label = 2;
                v1 = DevicesKt.currentRunningDevices(this.context.getProject(), (Continuation<? super List<? extends DeviceHandle>>)$continuation);
                if (v1 == var8_6) {
                    return var8_6;
                }
                ** GOTO lbl35
            }
            case 2: {
                step = (MutableToolCallStep)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v1 = $result;
lbl35:
                // 2 sources

                devices = (List)v1;
                var5_8 = var1_1;
                $continuation.L$0 = var5_8;
                $continuation.label = 3;
                v2 = DevicesKt.withExactlyOneDevice(devices, (Function2<? super DeviceHandle, ? super Continuation<? super Response>, ? extends Object>)((Function2)new Function2<DeviceHandle, Continuation<? super Response>, Object>(this, null){
                    int label;
                    /* synthetic */ Object L$0;
                    final /* synthetic */ AdbShellInputToolHandler this$0;
                    {
                        this.this$0 = $receiver;
                        super(2, $completion);
                    }

                    /*
                     * Unable to fully structure code
                     * Could not resolve type clashes
                     */
                    public final Object invokeSuspend(Object var1_1) {
                        var7_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                        switch (this.label) {
                            case 0: {
                                ResultKt.throwOnFailure((Object)var1_1);
                                device = (DeviceHandle)this.L$0;
                                v0 /* !! */  = device.getState().getConnectedDevice();
                                if (v0 /* !! */  == null || (v0 /* !! */  = ConnectedDeviceKt.getSerialNumber((ConnectedDevice)v0 /* !! */ )) == null) {
                                    return Response.Companion.error("Device disconnected unexpectedly", ToolExecutionStatus.ERROR_OCCURRED);
                                }
                                serialNumber /* !! */  = v0 /* !! */ ;
                                if (AdbShellInputToolHandler.access$getArgs$p(this.this$0).getSource() != Source.usedefault) ** GOTO lbl41
                                switch (run.WhenMappings.$EnumSwitchMapping$0[AdbShellInputToolHandler.access$getArgs$p(this.this$0).getCommand().ordinal()]) {
                                    case 1: {
                                        v1 = Source.touchscreen;
                                        ** GOTO lbl42
                                    }
                                    case 2: {
                                        v1 = Source.keyboard;
                                        ** GOTO lbl42
                                    }
                                    case 3: {
                                        v1 = Source.touchscreen;
                                        ** GOTO lbl42
                                    }
                                    case 4: {
                                        v1 = Source.touchscreen;
                                        ** GOTO lbl42
                                    }
                                    case 5: {
                                        v1 = Source.touchscreen;
                                        ** GOTO lbl42
                                    }
                                    case 6: {
                                        v1 = Source.trackball;
                                        ** GOTO lbl42
                                    }
                                    case 7: {
                                        v1 = Source.trackball;
                                        ** GOTO lbl42
                                    }
                                    case 8: {
                                        v1 = Source.touchscreen;
                                        ** GOTO lbl42
                                    }
                                    case 9: {
                                        v1 = Source.keyboard;
                                        ** GOTO lbl42
                                    }
                                    default: {
                                        throw new NoWhenBranchMatchedException();
                                    }
                                }
lbl41:
                                // 1 sources

                                v1 = actualSource = AdbShellInputToolHandler.access$getArgs$p(this.this$0).getSource();
lbl42:
                                // 10 sources

                                if (AdbShellInputToolHandler.access$getArgs$p(this.this$0).getDisplayId() == -2147483648) {
                                    switch (run.WhenMappings.$EnumSwitchMapping$0[AdbShellInputToolHandler.access$getArgs$p(this.this$0).getCommand().ordinal()]) {
                                        case 2: {
                                            v2 = -1;
                                            break;
                                        }
                                        case 8: {
                                            v2 = 0;
                                            break;
                                        }
                                        default: {
                                            v2 = 0;
                                            break;
                                        }
                                    }
                                } else {
                                    v2 = AdbShellInputToolHandler.access$getArgs$p(this.this$0).getDisplayId();
                                }
                                actualDisplayId = v2;
                                var6_7 = Response.Companion;
                                this.L$0 = var6_7;
                                this.label = 1;
                                v3 = new ShellCommandInputProvider().input(AdbShellInputToolHandler.access$getContext$p(this.this$0).getProject(), (String)var3_4, actualSource.toString(), actualDisplayId, AdbShellInputToolHandler.access$getArgs$p(this.this$0).getCommand().toString(), AdbShellInputToolHandler.access$getArgs$p(this.this$0).getArgs(), (Continuation)this);
                                if (v3 == var7_2) {
                                    return var7_2;
                                }
                                ** GOTO lbl67
                            }
                            case 1: {
                                var6_7 = (Response.Companion)this.L$0;
                                ResultKt.throwOnFailure((Object)$result);
                                v3 = $result;
lbl67:
                                // 2 sources

                                return Response.Companion.success$default(var6_7, (String)v3, null, 2, null);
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
                if (v2 == var8_6) {
                    return var8_6;
                }
                ** GOTO lbl47
            }
            case 3: {
                var5_8 = (MutableToolCallStep)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v2 = $result;
lbl47:
                // 2 sources

                var5_8.setResponse((Response)v2);
                return Unit.INSTANCE;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    public static final /* synthetic */ AdbShellInputArgs access$getArgs$p(AdbShellInputToolHandler $this) {
        return $this.args;
    }

    public static final /* synthetic */ ToolContext access$getContext$p(AdbShellInputToolHandler $this) {
        return $this.context;
    }
}

