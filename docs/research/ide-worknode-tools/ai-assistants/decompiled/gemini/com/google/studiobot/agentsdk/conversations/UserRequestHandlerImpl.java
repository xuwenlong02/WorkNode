/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.annotation.VisibleForTesting
 *  kotlin.Metadata
 *  kotlin.Pair
 *  kotlin.TuplesKt
 *  kotlin.Unit
 *  kotlin.collections.MapsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlinx.coroutines.CompletableDeferred
 *  kotlinx.coroutines.CompletableDeferredKt
 *  kotlinx.coroutines.flow.MutableStateFlow
 *  kotlinx.coroutines.flow.StateFlow
 *  kotlinx.coroutines.flow.StateFlowKt
 *  org.jetbrains.annotations.NotNull
 */
package com.google.studiobot.agentsdk.conversations;

import androidx.annotation.VisibleForTesting;
import com.google.studiobot.agentsdk.conversations.UserRequestHandler;
import com.google.studiobot.agentsdk.conversations.UserRequestKey;
import com.google.studiobot.agentsdk.tools.UserRequest;
import com.google.studiobot.agentsdk.trajectory.MutableToolCallStep;
import com.google.studiobot.agentsdk.trajectory.StepStatus;
import java.util.Map;
import kotlin.Metadata;
import kotlin.Pair;
import kotlin.TuplesKt;
import kotlin.Unit;
import kotlin.collections.MapsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlinx.coroutines.CompletableDeferred;
import kotlinx.coroutines.CompletableDeferredKt;
import kotlinx.coroutines.flow.MutableStateFlow;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000H\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u0002\n\u0000\b\u0000\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J6\u0010\u0010\u001a\b\u0012\u0004\u0012\u0002H\u00120\u0011\"\b\b\u0000\u0010\u0012*\u00020\u00132\u0006\u0010\u0014\u001a\u00020\u00152\u0006\u0010\u0016\u001a\u00020\u00172\f\u0010\u0018\u001a\b\u0012\u0004\u0012\u0002H\u00120\bH\u0016J\b\u0010\u0019\u001a\u00020\u001aH\u0016R2\u0010\u0004\u001a\u0018\u0012\u0014\u0012\u0012\u0012\u0004\u0012\u00020\u0007\u0012\b\u0012\u0006\u0012\u0002\b\u00030\b0\u00060\u00058\u0000X\u0081\u0004\u00a2\u0006\u000e\n\u0000\u0012\u0004\b\t\u0010\u0003\u001a\u0004\b\n\u0010\u000bR*\u0010\f\u001a\u0018\u0012\u0014\u0012\u0012\u0012\u0004\u0012\u00020\u0007\u0012\b\u0012\u0006\u0012\u0002\b\u00030\b0\u00060\rX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000f\u00a8\u0006\u001b"}, d2={"Lcom/google/studiobot/agentsdk/conversations/UserRequestHandlerImpl;", "Lcom/google/studiobot/agentsdk/conversations/UserRequestHandler;", "<init>", "()V", "userRequestMap", "Lkotlinx/coroutines/flow/MutableStateFlow;", "", "Lcom/google/studiobot/agentsdk/conversations/UserRequestKey;", "Lcom/google/studiobot/agentsdk/tools/UserRequest;", "getUserRequestMap$aiplugin_v2_agent_sdk$annotations", "getUserRequestMap$aiplugin_v2_agent_sdk", "()Lkotlinx/coroutines/flow/MutableStateFlow;", "requests", "Lkotlinx/coroutines/flow/StateFlow;", "getRequests", "()Lkotlinx/coroutines/flow/StateFlow;", "addNewRequest", "Lkotlinx/coroutines/CompletableDeferred;", "ResultT", "", "trajectoryId", "", "step", "Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;", "request", "clear", "", "aiplugin.v2.agent-sdk"})
@SourceDebugExtension(value={"SMAP\nUserRequestHandlerImpl.kt\nKotlin\n*S Kotlin\n*F\n+ 1 UserRequestHandlerImpl.kt\ncom/google/studiobot/agentsdk/conversations/UserRequestHandlerImpl\n+ 2 StateFlow.kt\nkotlinx/coroutines/flow/StateFlowKt\n*L\n1#1,54:1\n230#2,5:55\n230#2,5:60\n*S KotlinDebug\n*F\n+ 1 UserRequestHandlerImpl.kt\ncom/google/studiobot/agentsdk/conversations/UserRequestHandlerImpl\n*L\n46#1:55,5\n41#1:60,5\n*E\n"})
public final class UserRequestHandlerImpl
implements UserRequestHandler {
    @NotNull
    private final MutableStateFlow<Map<UserRequestKey, UserRequest<?>>> userRequestMap = StateFlowKt.MutableStateFlow((Object)MapsKt.emptyMap());
    @NotNull
    private final StateFlow<Map<UserRequestKey, UserRequest<?>>> requests = (StateFlow)this.userRequestMap;

    @NotNull
    public final MutableStateFlow<Map<UserRequestKey, UserRequest<?>>> getUserRequestMap$aiplugin_v2_agent_sdk() {
        return this.userRequestMap;
    }

    @VisibleForTesting
    public static /* synthetic */ void getUserRequestMap$aiplugin_v2_agent_sdk$annotations() {
    }

    @Override
    @NotNull
    public StateFlow<Map<UserRequestKey, UserRequest<?>>> getRequests() {
        return this.requests;
    }

    @Override
    @NotNull
    public <ResultT> CompletableDeferred<ResultT> addNewRequest(@NotNull String trajectoryId, @NotNull MutableToolCallStep step2, @NotNull UserRequest<ResultT> request2) {
        Map it;
        Map nextValue$iv;
        Object prevValue$iv;
        Intrinsics.checkNotNullParameter((Object)trajectoryId, (String)"trajectoryId");
        Intrinsics.checkNotNullParameter((Object)step2, (String)"step");
        Intrinsics.checkNotNullParameter(request2, (String)"request");
        CompletableDeferred gate = CompletableDeferredKt.CompletableDeferred$default(null, (int)1, null);
        UserRequestKey key = new UserRequestKey(trajectoryId, step2.getId());
        request2.setSendUserRequestResult(arg_0 -> UserRequestHandlerImpl.addNewRequest$lambda$0(this, gate, step2, key, arg_0));
        MutableStateFlow<Map<UserRequestKey, UserRequest<?>>> $this$update$iv = this.userRequestMap;
        boolean $i$f$update = false;
        do {
            prevValue$iv = $this$update$iv.getValue();
            it = (Map)prevValue$iv;
            boolean bl = false;
        } while (!$this$update$iv.compareAndSet(prevValue$iv, (Object)(nextValue$iv = MapsKt.plus((Map)it, (Pair)TuplesKt.to((Object)key, request2)))));
        return gate;
    }

    @Override
    public void clear() {
        this.userRequestMap.setValue((Object)MapsKt.emptyMap());
    }

    private static final Unit addNewRequest$lambda$0(UserRequestHandlerImpl this$0, CompletableDeferred $gate, MutableToolCallStep $step, UserRequestKey $key, Object result2) {
        Map it;
        Map nextValue$iv;
        Object prevValue$iv;
        Intrinsics.checkNotNullParameter((Object)result2, (String)"result");
        MutableStateFlow<Map<UserRequestKey, UserRequest<?>>> $this$update$iv = this$0.userRequestMap;
        boolean $i$f$update = false;
        do {
            prevValue$iv = $this$update$iv.getValue();
            it = (Map)prevValue$iv;
            boolean bl = false;
        } while (!$this$update$iv.compareAndSet(prevValue$iv, (Object)(nextValue$iv = MapsKt.minus((Map)it, (Object)$key))));
        $gate.complete(result2);
        $step.setStatus(StepStatus.RUNNING);
        return Unit.INSTANCE;
    }
}

