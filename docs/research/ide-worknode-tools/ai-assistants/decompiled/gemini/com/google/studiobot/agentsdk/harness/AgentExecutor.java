/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.studiobot.agentsdk.harness;

import com.google.studiobot.agentsdk.harness.AgentExecutor;
import com.google.studiobot.agentsdk.harness.DefaultTrajectoryHarness;
import com.google.studiobot.agentsdk.harness.ToolCallProcessorImpl;
import com.google.studiobot.agentsdk.harness.TrajectoryHarness;
import com.google.studiobot.agentsdk.harness.TrajectoryUpdater;
import com.google.studiobot.agentsdk.tools.InvocationContext;
import com.google.studiobot.agentsdk.trajectory.TrajectoryImpl;
import com.google.studiobot.agentsdk.trajectory.UserQueryStep;
import com.google.studiobot.agentsdk.trajectory.UserQueryStepImpl;
import com.google.studiobot.agentsdk.trajectory.UserQueryType;
import com.google.studiobot.datamodel.data.Blob;
import java.util.List;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000H\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\b\n\u0002\u0018\u0002\n\u0000\b\u0000\u0018\u00002\u00020\u0001B+\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u0012\n\b\u0002\u0010\b\u001a\u0004\u0018\u00010\t\u00a2\u0006\u0004\b\n\u0010\u000bJ2\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u000f2\f\u0010\u0010\u001a\b\u0012\u0004\u0012\u00020\u00120\u00112\f\u0010\u0013\u001a\b\u0012\u0004\u0012\u00020\u00140\u0011H\u0086@\u00a2\u0006\u0002\u0010\u0015J\u0018\u0010\u0016\u001a\u00020\r2\b\u0010\u0017\u001a\u0004\u0018\u00010\u000fH\u0086@\u00a2\u0006\u0002\u0010\u0018J\u0010\u0010\u0019\u001a\u00020\rH\u0080@\u00a2\u0006\u0004\b\u001a\u0010\u001bJ\u0006\u0010\u001c\u001a\u00020\u001dR\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0010\u0010\b\u001a\u0004\u0018\u00010\tX\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u001e"}, d2={"Lcom/google/studiobot/agentsdk/harness/AgentExecutor;", "", "trajectory", "Lcom/google/studiobot/agentsdk/trajectory/TrajectoryImpl;", "context", "Lcom/google/studiobot/agentsdk/tools/InvocationContext;", "toolProcessor", "Lcom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl;", "trajectoryUpdater", "Lcom/google/studiobot/agentsdk/harness/TrajectoryUpdater;", "<init>", "(Lcom/google/studiobot/agentsdk/trajectory/TrajectoryImpl;Lcom/google/studiobot/agentsdk/tools/InvocationContext;Lcom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl;Lcom/google/studiobot/agentsdk/harness/TrajectoryUpdater;)V", "submitUserQuery", "", "query", "", "blobs", "", "Lcom/google/studiobot/datamodel/data/Blob;", "payloads", "Lcom/google/studiobot/agentsdk/trajectory/UserQueryStep$UserQueryPayload;", "(Ljava/lang/String;Ljava/util/List;Ljava/util/List;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "runSubAgent", "agentQuery", "(Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "run", "run$aiplugin_v2_agent_sdk", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "createHarness", "Lcom/google/studiobot/agentsdk/harness/TrajectoryHarness;", "aiplugin.v2.agent-sdk"})
@SourceDebugExtension(value={"SMAP\nAgentExecutor.kt\nKotlin\n*S Kotlin\n*F\n+ 1 AgentExecutor.kt\ncom/google/studiobot/agentsdk/harness/AgentExecutor\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,77:1\n1#2:78\n*E\n"})
public final class AgentExecutor {
    @NotNull
    private final TrajectoryImpl trajectory;
    @NotNull
    private final InvocationContext context;
    @NotNull
    private final ToolCallProcessorImpl toolProcessor;
    @Nullable
    private final TrajectoryUpdater trajectoryUpdater;

    public AgentExecutor(@NotNull TrajectoryImpl trajectory2, @NotNull InvocationContext context2, @NotNull ToolCallProcessorImpl toolProcessor, @Nullable TrajectoryUpdater trajectoryUpdater) {
        Intrinsics.checkNotNullParameter((Object)trajectory2, (String)"trajectory");
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)toolProcessor, (String)"toolProcessor");
        this.trajectory = trajectory2;
        this.context = context2;
        this.toolProcessor = toolProcessor;
        this.trajectoryUpdater = trajectoryUpdater;
    }

    public /* synthetic */ AgentExecutor(TrajectoryImpl trajectoryImpl, InvocationContext invocationContext, ToolCallProcessorImpl toolCallProcessorImpl, TrajectoryUpdater trajectoryUpdater, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 8) != 0) {
            trajectoryUpdater = null;
        }
        this(trajectoryImpl, invocationContext, toolCallProcessorImpl, trajectoryUpdater);
    }

    @Nullable
    public final Object submitUserQuery(@NotNull String query, @NotNull List<? extends Blob> blobs, @NotNull List<? extends UserQueryStep.UserQueryPayload> payloads, @NotNull Continuation<? super Unit> $completion) {
        this.trajectory.addStep(new UserQueryStepImpl(this.trajectory.newStepId(), query, UserQueryType.DEFAULT, blobs, payloads, false, false, 96, null));
        Object object = this.run$aiplugin_v2_agent_sdk($completion);
        if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
            return object;
        }
        return Unit.INSTANCE;
    }

    @Nullable
    public final Object runSubAgent(@Nullable String agentQuery, @NotNull Continuation<? super Unit> $completion) {
        String string = agentQuery;
        if (string != null) {
            String it = string;
            boolean bl = false;
            this.trajectory.addStep(new UserQueryStepImpl(this.trajectory.newStepId(), it, UserQueryType.SUB_AGENT, null, null, false, false, 120, null));
        }
        Object object = this.run$aiplugin_v2_agent_sdk($completion);
        if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
            return object;
        }
        return Unit.INSTANCE;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Unable to fully structure code
     */
    @Nullable
    public final Object run$aiplugin_v2_agent_sdk(@NotNull Continuation<? super Unit> $completion) {
        if (!($completion instanceof run.1)) ** GOTO lbl-1000
        var5_2 = $completion;
        if ((var5_2.label & -2147483648) != 0) {
            var5_2.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ AgentExecutor this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.run$aiplugin_v2_agent_sdk((Continuation<? super Unit>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var6_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                harness = this.createHarness();
                $continuation.label = 1;
                v0 = harness.run(this.trajectory, this.context, this.toolProcessor, this.trajectoryUpdater, (Continuation<? super Unit>)$continuation);
                ** if (v0 != var6_4) goto lbl19
lbl18:
                // 1 sources

                return var6_4;
lbl19:
                // 1 sources

                ** GOTO lbl31
            }
            case 1: {
                try {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
                }
                catch (Throwable var3_6) {
                    throw var3_6;
                }
                finally {
                    this.trajectory.cleanUpEphemeralSteps();
                }
lbl31:
                // 2 sources

                return Unit.INSTANCE;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    @NotNull
    public final TrajectoryHarness createHarness() {
        return new DefaultTrajectoryHarness();
    }
}

