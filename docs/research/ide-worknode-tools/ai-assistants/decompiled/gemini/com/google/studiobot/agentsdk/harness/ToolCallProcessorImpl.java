/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.Pair
 *  kotlin.ResultKt
 *  kotlin.TuplesKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.time.Duration
 *  kotlin.time.DurationKt
 *  kotlin.time.DurationUnit
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.DelayKt
 *  kotlinx.coroutines.Job
 *  kotlinx.coroutines.Job$DefaultImpls
 *  kotlinx.datetime.Clock
 *  kotlinx.datetime.Clock$System
 *  kotlinx.datetime.Instant
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.studiobot.agentsdk.harness;

import com.android.studio.ml.bot.StudioBotFlags;
import com.google.aiplugin.mcp.McpHost;
import com.google.studiobot.agentsdk.agents.AgentConfiguration;
import com.google.studiobot.agentsdk.agents.AgentConfigurationsKt;
import com.google.studiobot.agentsdk.conversations.ConversationEvent;
import com.google.studiobot.agentsdk.harness.ToolCallProcessor;
import com.google.studiobot.agentsdk.harness.ToolCallProcessorImpl;
import com.google.studiobot.agentsdk.harness.ToolCallProcessorImplKt;
import com.google.studiobot.agentsdk.impl.tools.HandOffTool;
import com.google.studiobot.agentsdk.impl.tools.McpToolWrapper;
import com.google.studiobot.agentsdk.impl.tools.SubAgentTool;
import com.google.studiobot.agentsdk.tools.InvocationContextImpl;
import com.google.studiobot.agentsdk.tools.RedirectToolHandler;
import com.google.studiobot.agentsdk.tools.Tool;
import com.google.studiobot.agentsdk.tools.ToolContext;
import com.google.studiobot.agentsdk.tools.ToolHandler;
import com.google.studiobot.agentsdk.tools.ToolSet;
import com.google.studiobot.agentsdk.tools.ToolsProvider;
import com.google.studiobot.agentsdk.tools.ToolsProviderKt;
import com.google.studiobot.agentsdk.trajectory.MutableToolCallStep;
import com.google.studiobot.agentsdk.trajectory.MutableToolCallStepImpl;
import com.google.studiobot.agentsdk.trajectory.MutableTrajectory;
import com.google.studiobot.agentsdk.trajectory.OriginalCallInfo;
import com.google.studiobot.agentsdk.trajectory.Step;
import com.google.studiobot.agentsdk.trajectory.StepStatus;
import com.google.studiobot.agentsdk.trajectory.ToolCallStep;
import com.google.studiobot.agentsdk.trajectory.Trajectory;
import com.google.studiobot.datamodel.harness.HarnessException;
import com.google.studiobot.datamodel.tools.Response;
import com.google.studiobot.datamodel.tools.ToolExecutionStatus;
import com.google.studiobot.datamodel.tools.ToolSetId;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import io.modelcontextprotocol.kotlin.sdk.client.Client;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CancellationException;
import java.util.concurrent.atomic.AtomicReference;
import kotlin.Metadata;
import kotlin.Pair;
import kotlin.ResultKt;
import kotlin.TuplesKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.time.Duration;
import kotlin.time.DurationKt;
import kotlin.time.DurationUnit;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.DelayKt;
import kotlinx.coroutines.Job;
import kotlinx.datetime.Clock;
import kotlinx.datetime.Instant;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000n\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u001e\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0010$\n\u0002\u0010\u0000\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0003\u0018\u0000 *2\u00020\u0001:\u0001*B9\u0012\u0010\u0010\u0002\u001a\f\u0012\b\u0012\u0006\u0012\u0002\b\u00030\u00040\u0003\u0012\u0014\b\u0002\u0010\u0005\u001a\u000e\u0012\u0004\u0012\u00020\u0007\u0012\u0004\u0012\u00020\b0\u0006\u0012\b\b\u0002\u0010\t\u001a\u00020\n\u00a2\u0006\u0004\b\u000b\u0010\fJ&\u0010\u000f\u001a\u00020\b2\u0006\u0010\u0010\u001a\u00020\u00112\u0006\u0010\u0012\u001a\u00020\u00132\u0006\u0010\u0014\u001a\u00020\u0015H\u0096@\u00a2\u0006\u0002\u0010\u0016JF\u0010\u0017\u001a\u00020\u00182\u0006\u0010\u0019\u001a\u00020\u001a2\u0006\u0010\u0010\u001a\u00020\u00112\u0006\u0010\u001b\u001a\u00020\u001c2\u0006\u0010\u001d\u001a\u00020\u001c2\u0014\u0010\u001e\u001a\u0010\u0012\u0004\u0012\u00020\u001c\u0012\u0006\u0012\u0004\u0018\u00010 0\u001f2\u0006\u0010\u0014\u001a\u00020\u0015H\u0016J4\u0010!\u001a\u00020\u00132\u0006\u0010\"\u001a\u00020#2\u0006\u0010\u0012\u001a\u00020\u00132\u0006\u0010\u0010\u001a\u00020\u00112\u0012\u0010$\u001a\u000e\u0012\u0004\u0012\u00020\u0007\u0012\u0004\u0012\u00020\b0\u0006H\u0002J&\u0010%\u001a\u0004\u0018\u00010#2\n\u0010&\u001a\u0006\u0012\u0002\b\u00030\u00042\u0006\u0010\u0014\u001a\u00020\u00152\u0006\u0010\u0012\u001a\u00020\u0013H\u0002J.\u0010'\u001a\u00020\b2\u0006\u0010\u001b\u001a\u00020\u001c2\u0006\u0010\u0010\u001a\u00020(2\u0006\u0010\u0012\u001a\u00020\u00132\u0006\u0010\"\u001a\u00020#H\u0082@\u00a2\u0006\u0002\u0010)R\u001e\u0010\u0002\u001a\f\u0012\b\u0012\u0006\u0012\u0002\b\u00030\u00040\u0003X\u0080\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000eR\u001a\u0010\u0005\u001a\u000e\u0012\u0004\u0012\u00020\u0007\u0012\u0004\u0012\u00020\b0\u0006X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\t\u001a\u00020\nX\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006+"}, d2={"Lcom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl;", "Lcom/google/studiobot/agentsdk/harness/ToolCallProcessor;", "toolList", "", "Lcom/google/studiobot/agentsdk/tools/Tool;", "eventDispatcher", "Lkotlin/Function1;", "Lcom/google/studiobot/agentsdk/conversations/ConversationEvent;", "", "clock", "Lkotlinx/datetime/Clock;", "<init>", "(Ljava/util/Collection;Lkotlin/jvm/functions/Function1;Lkotlinx/datetime/Clock;)V", "getToolList$aiplugin_v2_agent_sdk", "()Ljava/util/Collection;", "handleToolCall", "trajectory", "Lcom/google/studiobot/agentsdk/trajectory/MutableTrajectory;", "step", "Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;", "context", "Lcom/google/studiobot/agentsdk/tools/ToolContext;", "(Lcom/google/studiobot/agentsdk/trajectory/MutableTrajectory;Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;Lcom/google/studiobot/agentsdk/tools/ToolContext;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "handleToolCallAsync", "Lkotlinx/coroutines/Job;", "scope", "Lkotlinx/coroutines/CoroutineScope;", "toolName", "", "id", "argsMap", "", "", "resolveToolRedirection", "toolHandler", "Lcom/google/studiobot/agentsdk/tools/ToolHandler;", "dispatcher", "getHandler", "tool", "runHandler", "Lcom/google/studiobot/agentsdk/trajectory/Trajectory;", "(Ljava/lang/String;Lcom/google/studiobot/agentsdk/trajectory/Trajectory;Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;Lcom/google/studiobot/agentsdk/tools/ToolHandler;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "Companion", "aiplugin.v2.agent-sdk"})
@SourceDebugExtension(value={"SMAP\nToolCallProcessorImpl.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ToolCallProcessorImpl.kt\ncom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n*L\n1#1,286:1\n296#2,2:287\n23#3:289\n*S KotlinDebug\n*F\n+ 1 ToolCallProcessorImpl.kt\ncom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl\n*L\n140#1:287,2\n272#1:289\n*E\n"})
public final class ToolCallProcessorImpl
implements ToolCallProcessor {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Collection<Tool<?>> toolList;
    @NotNull
    private final Function1<ConversationEvent, Unit> eventDispatcher;
    @NotNull
    private final Clock clock;

    public ToolCallProcessorImpl(@NotNull Collection<? extends Tool<?>> toolList, @NotNull Function1<? super ConversationEvent, Unit> eventDispatcher, @NotNull Clock clock) {
        Intrinsics.checkNotNullParameter(toolList, (String)"toolList");
        Intrinsics.checkNotNullParameter(eventDispatcher, (String)"eventDispatcher");
        Intrinsics.checkNotNullParameter((Object)clock, (String)"clock");
        this.toolList = toolList;
        this.eventDispatcher = eventDispatcher;
        this.clock = clock;
    }

    public /* synthetic */ ToolCallProcessorImpl(Collection collection, Function1 function1, Clock clock, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 2) != 0) {
            function1 = ToolCallProcessorImpl::_init_$lambda$0;
        }
        if ((n & 4) != 0) {
            clock = (Clock)Clock.System.INSTANCE;
        }
        this(collection, (Function1<? super ConversationEvent, Unit>)function1, clock);
    }

    @NotNull
    public final Collection<Tool<?>> getToolList$aiplugin_v2_agent_sdk() {
        return this.toolList;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Unable to fully structure code
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    @Override
    @Nullable
    public Object handleToolCall(@NotNull MutableTrajectory var1_1, @NotNull MutableToolCallStep var2_2, @NotNull ToolContext var3_3, @NotNull Continuation<? super Unit> $completion) {
        if (!($completion instanceof handleToolCall.1)) ** GOTO lbl-1000
        var17_5 = $completion;
        if ((var17_5.label & -2147483648) != 0) {
            var17_5.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                Object L$1;
                Object L$2;
                long J$0;
                /* synthetic */ Object result;
                final /* synthetic */ ToolCallProcessorImpl this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.handleToolCall(null, null, null, (Continuation<? super Unit>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var18_7 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                dispatcher = this.eventDispatcher;
                dispatcher.invoke((Object)new ConversationEvent.ToolCallStarted(trajectory.getId(), (ToolCallStep)step, false, null, 0L, 28, null));
                startTime = this.clock.now().toEpochMilliseconds();
                resolvedToolStep = step;
                $this$firstOrNull$iv = this.toolList;
                $i$f$firstOrNull = false;
                for (T element$iv : $this$firstOrNull$iv) {
                    it = (Tool)element$iv;
                    $i$a$-firstOrNull-ToolCallProcessorImpl$handleToolCall$tool$1 = false;
                    if (!Intrinsics.areEqual((Object)it.getName(), (Object)step.getToolName())) continue;
                    v0 = element$iv;
                    ** GOTO lbl28
                }
                v0 = null;
lbl28:
                // 2 sources

                tool = v0;
                if (tool == null) break;
                v1 /* !! */  = context instanceof InvocationContextImpl != false ? (InvocationContextImpl)context : null;
                toolContext = v1 /* !! */  != null && (v1 /* !! */  = v1 /* !! */ .withNewScope()) != null ? (ToolContext)v1 /* !! */  : var3_3;
                toolHandler = this.getHandler(tool, toolContext, resolvedToolStep);
                if (toolHandler == null) return Unit.INSTANCE;
                resolvedToolStep = this.resolveToolRedirection(toolHandler, (MutableToolCallStep)step, trajectory, (Function1<? super ConversationEvent, Unit>)dispatcher);
                $continuation.L$0 = trajectory;
                $continuation.L$1 = dispatcher;
                $continuation.L$2 = resolvedToolStep;
                $continuation.J$0 = startTime;
                $continuation.label = 1;
                v2 = this.runHandler(tool.getName(), trajectory, resolvedToolStep, toolHandler, (Continuation<? super Unit>)$continuation);
                v3 = v2;
                if (v2 != var18_7) return Unit.INSTANCE;
                return var18_7;
            }
            case 1: {
                startTime = $continuation.J$0;
                resolvedToolStep = (MutableToolCallStep)$continuation.L$2;
                dispatcher = (Function1)$continuation.L$1;
                trajectory = (MutableTrajectory)$continuation.L$0;
                ** try [egrp 1[TRYBLOCK] [1 : 401->450)] { 
lbl53:
                // 1 sources

                ResultKt.throwOnFailure((Object)$result);
                v3 = $result;
                return Unit.INSTANCE;
            }
        }
        resolvedToolStep.setStatus(StepStatus.INVALID);
        resolvedToolStep.setResponse(Response.Companion.error("Tool " + step.getToolName() + " not found", ToolExecutionStatus.MALFORMATTED_TOOL_CALL));
        return Unit.INSTANCE;
lbl60:
        // 1 sources

        finally {
            totalDurationMs = this.clock.now().toEpochMilliseconds() - startTime;
            blockedDurationMs = resolvedToolStep.getBlockedDurationMs();
            immutableStep = trajectory.finalizeToolCallInTrajectory(resolvedToolStep);
            dispatcher.invoke((Object)new ConversationEvent.ToolCallFinished(trajectory.getId(), immutableStep, false, null, totalDurationMs, blockedDurationMs, 0L, 76, null));
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    @Override
    @NotNull
    public Job handleToolCallAsync(@NotNull CoroutineScope scope, @NotNull MutableTrajectory trajectory2, @NotNull String toolName, @NotNull String id, @NotNull Map<String, ? extends Object> argsMap2, @NotNull ToolContext context2) {
        Intrinsics.checkNotNullParameter((Object)scope, (String)"scope");
        Intrinsics.checkNotNullParameter((Object)trajectory2, (String)"trajectory");
        Intrinsics.checkNotNullParameter((Object)toolName, (String)"toolName");
        Intrinsics.checkNotNullParameter((Object)id, (String)"id");
        Intrinsics.checkNotNullParameter(argsMap2, (String)"argsMap");
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        AtomicReference<Pair<Instant, StepStatus>> stateRef = new AtomicReference<Pair<Instant, StepStatus>>(TuplesKt.to((Object)this.clock.now(), (Object)((Object)StepStatus.INVALID)));
        MutableToolCallStepImpl newStep = new MutableToolCallStepImpl(toolName, argsMap2, null, id, false, arg_0 -> ToolCallProcessorImpl.handleToolCallAsync$lambda$0(stateRef, this, trajectory2, arg_0), (arg_0, arg_1, arg_2) -> ToolCallProcessorImpl.handleToolCallAsync$lambda$1(this, trajectory2, arg_0, arg_1, arg_2), null, 148, null);
        trajectory2.addStep(newStep);
        Job job2 = BuildersKt.launch$default((CoroutineScope)scope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, trajectory2, newStep, context2, null){
            int label;
            final /* synthetic */ ToolCallProcessorImpl this$0;
            final /* synthetic */ MutableTrajectory $trajectory;
            final /* synthetic */ MutableToolCallStepImpl $newStep;
            final /* synthetic */ ToolContext $context;
            {
                this.this$0 = $receiver;
                this.$trajectory = $trajectory;
                this.$newStep = $newStep;
                this.$context = $context;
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
                        Object object3 = this.this$0.handleToolCall(this.$trajectory, this.$newStep, this.$context, (Continuation<? super Unit>)((Continuation)this));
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

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
        if (StudioBotFlags.Companion.getInstance().isToolTimeoutMonitorEnabled()) {
            int timeOutMinutes = 5;
            Job monitorJob2 = BuildersKt.launch$default((CoroutineScope)scope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(stateRef, this, timeOutMinutes, newStep, job2, null){
                int label;
                private /* synthetic */ Object L$0;
                final /* synthetic */ AtomicReference<Pair<Instant, StepStatus>> $stateRef;
                final /* synthetic */ ToolCallProcessorImpl this$0;
                final /* synthetic */ int $timeOutMinutes;
                final /* synthetic */ MutableToolCallStepImpl $newStep;
                final /* synthetic */ Job $job;
                {
                    this.$stateRef = $stateRef;
                    this.this$0 = $receiver;
                    this.$timeOutMinutes = $timeOutMinutes;
                    this.$newStep = $newStep;
                    this.$job = $job;
                    super(2, $completion);
                }

                /*
                 * Unable to fully structure code
                 */
                public final Object invokeSuspend(Object var1_1) {
                    var8_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                    switch (this.label) {
                        case 0: {
                            ResultKt.throwOnFailure((Object)var1_1);
                            $this$launch = (CoroutineScope)this.L$0;
                            while (true) {
                                this.L$0 = $this$launch;
                                this.label = 1;
                                v0 = DelayKt.delay-VtjQ1oo((long)DurationKt.toDuration((int)30, (DurationUnit)DurationUnit.SECONDS), (Continuation)((Continuation)this));
                                if (v0 == var8_2) {
                                    return var8_2;
                                }
                                ** GOTO lbl19
                                break;
                            }
                        }
                        case 1: {
                            $this$launch = (CoroutineScope)this.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            v0 = $result;
lbl19:
                            // 2 sources

                            var3_4 = this.$stateRef.get();
                            time = (Instant)var3_4.component1();
                            state = (StepStatus)var3_4.component2();
                            if (Duration.compareTo-LRDsOJo((long)ToolCallProcessorImpl.access$getClock$p(this.this$0).now().minus-5sfh64U(time), (long)DurationKt.toDuration((int)this.$timeOutMinutes, (DurationUnit)DurationUnit.MINUTES)) <= 0 || state == StepStatus.WAITING_FOR_USER) ** continue;
                            message = "Tool (" + this.$newStep.getToolName() + ") execution timed out due to inactivity (" + this.$timeOutMinutes + " minutes).";
                            this.$job.cancel(new CancellationException(message));
                            $i$f$thisLogger = false;
                            v1 = Logger.getInstance(CoroutineScope.class);
                            Intrinsics.checkNotNullExpressionValue((Object)v1, (String)"getInstance(...)");
                            v1.info(message);
                            return Unit.INSTANCE;
                        }
                    }
                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                }

                public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                    var var3_3 = new /* invalid duplicate definition of identical inner class */;
                    var3_3.L$0 = value;
                    return (Continuation)var3_3;
                }

                public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }
            }), (int)3, null);
            job2.invokeOnCompletion(arg_0 -> ToolCallProcessorImpl.handleToolCallAsync$lambda$2(monitorJob2, arg_0));
        }
        return job2;
    }

    private final MutableToolCallStep resolveToolRedirection(ToolHandler toolHandler, MutableToolCallStep step2, MutableTrajectory trajectory2, Function1<? super ConversationEvent, Unit> dispatcher2) {
        MutableToolCallStep mutableToolCallStep;
        if (toolHandler instanceof RedirectToolHandler && step2 instanceof MutableToolCallStepImpl) {
            OriginalCallInfo originalCallInfo = new OriginalCallInfo(((MutableToolCallStepImpl)step2).getToolName(), ((MutableToolCallStepImpl)step2).getArgs());
            MutableToolCallStepImpl mutableToolCallStepImpl = (MutableToolCallStepImpl)step2;
            String string = ((RedirectToolHandler)toolHandler).getRedirectToolName();
            Map<String, String> map2 = ((RedirectToolHandler)toolHandler).getRedirectedArgs();
            MutableToolCallStepImpl newStep = MutableToolCallStepImpl.copy$default(mutableToolCallStepImpl, string, null, map2, null, false, null, null, originalCallInfo, 120, null);
            trajectory2.replaceStep(step2, newStep);
            dispatcher2.invoke((Object)new ConversationEvent.ToolCallRemapped(trajectory2.getId(), newStep, false, null, 0L, 28, null));
            mutableToolCallStep = newStep;
        } else {
            mutableToolCallStep = step2;
        }
        return mutableToolCallStep;
    }

    private final ToolHandler getHandler(Tool<?> tool, ToolContext context2, MutableToolCallStep step2) {
        ToolHandler toolHandler;
        Map<String, Object> map2 = step2.getRawArgs();
        if (map2 == null) {
            throw new HarnessException("step " + step2.getId() + " does not have rawArgs", null, 2, null);
        }
        Map<String, Object> rawArgs = map2;
        try {
            toolHandler = tool.createToolHandler(context2, rawArgs);
        }
        catch (CancellationException e) {
            ToolCallProcessorImplKt.access$handleCancellation(step2, e);
            throw e;
        }
        catch (Throwable e) {
            step2.setStatus(StepStatus.INVALID);
            step2.setResponse(Response.Companion.error("Invalid argument for tool " + step2.getToolName() + ": " + e.getMessage(), ToolExecutionStatus.MALFORMATTED_TOOL_CALL));
            toolHandler = null;
        }
        return toolHandler;
    }

    /*
     * Unable to fully structure code
     */
    private final Object runHandler(String var1_1, Trajectory var2_2, MutableToolCallStep var3_3, ToolHandler var4_4, Continuation<? super Unit> $completion) {
        if (!($completion instanceof runHandler.1)) ** GOTO lbl-1000
        var9_6 = $completion;
        if ((var9_6.label & -2147483648) != 0) {
            var9_6.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                Object L$1;
                /* synthetic */ Object result;
                final /* synthetic */ ToolCallProcessorImpl this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return ToolCallProcessorImpl.access$runHandler(this.this$0, null, null, null, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var10_8 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                step.setStatus(StepStatus.RUNNING);
                $continuation.L$0 = toolName;
                $continuation.L$1 = step;
                $continuation.label = 1;
                v0 = toolHandler.run(step, (Trajectory)trajectory, (Continuation<? super Unit>)$continuation);
                ** if (v0 != var10_8) goto lbl21
lbl20:
                // 1 sources

                return var10_8;
lbl21:
                // 1 sources

                ** GOTO lbl29
            }
            case 1: {
                step = (MutableToolCallStep)$continuation.L$1;
                toolName = (String)$continuation.L$0;
                try {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl29:
                    // 2 sources

                    if (step.getResponse().getExecutionStatus() == ToolExecutionStatus.UNDEFINED_STATUS) {
                        step.setStatus(StepStatus.INVALID);
                        step.setResponse(Response.Companion.error("Tool " + toolName + " returned without a response", ToolExecutionStatus.UNDEFINED_STATUS));
                        throw new HarnessException("Tool " + toolName + " returned without a response", null, 2, null);
                    }
                    step.setStatus(StepStatus.DONE);
                }
                catch (CancellationException e) {
                    ToolCallProcessorImplKt.access$handleCancellation(step, e);
                    throw e;
                }
                catch (HarnessException e) {
                    throw e;
                }
                catch (Throwable e) {
                    $i$f$thisLogger = false;
                    v1 = Logger.getInstance(ToolCallProcessorImpl.class);
                    Intrinsics.checkNotNullExpressionValue((Object)v1, (String)"getInstance(...)");
                    v1.warn("Error executing tool " + step.getToolName(), e);
                    step.setResponse(Response.Companion.error("Tool " + toolName + " threw exception '" + e.getClass().getName() + "': " + e.getMessage(), ToolExecutionStatus.ERROR_OCCURRED));
                    step.setStatus(StepStatus.INVALID);
                }
                return Unit.INSTANCE;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private static final Unit _init_$lambda$0(ConversationEvent it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        return Unit.INSTANCE;
    }

    private static final Unit handleToolCallAsync$lambda$0(AtomicReference $stateRef, ToolCallProcessorImpl this$0, MutableTrajectory $trajectory, StepStatus stepStatus) {
        Intrinsics.checkNotNullParameter((Object)((Object)stepStatus), (String)"stepStatus");
        $stateRef.set(TuplesKt.to((Object)this$0.clock.now(), (Object)((Object)stepStatus)));
        $trajectory.notifyStepChanged();
        return Unit.INSTANCE;
    }

    private static final Unit handleToolCallAsync$lambda$1(ToolCallProcessorImpl this$0, MutableTrajectory $trajectory, ToolCallStep s, StepStatus old2, StepStatus stepStatus) {
        Intrinsics.checkNotNullParameter((Object)s, (String)"s");
        Intrinsics.checkNotNullParameter((Object)((Object)old2), (String)"old");
        Intrinsics.checkNotNullParameter((Object)((Object)stepStatus), (String)"new");
        this$0.eventDispatcher.invoke((Object)new ConversationEvent.ToolCallStatusChanged($trajectory.getId(), s, old2, stepStatus, false, null, 0L, 112, null));
        return Unit.INSTANCE;
    }

    private static final Unit handleToolCallAsync$lambda$2(Job $monitorJob, Throwable it) {
        Job.DefaultImpls.cancel$default((Job)$monitorJob, null, (int)1, null);
        return Unit.INSTANCE;
    }

    public static final /* synthetic */ Clock access$getClock$p(ToolCallProcessorImpl $this) {
        return $this.clock;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000Z\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003JL\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000b2\f\u0010\f\u001a\b\u0012\u0004\u0012\u00020\u000e0\r2\u0014\b\u0002\u0010\u000f\u001a\u000e\u0012\u0004\u0012\u00020\u0011\u0012\u0004\u0012\u00020\u00120\u00102\b\b\u0002\u0010\u0013\u001a\u00020\u0014JT\u0010\u0015\u001a\u00020\u0012\"\b\b\u0000\u0010\u0016*\u00020\u00012\f\u0010\u0017\u001a\b\u0012\u0004\u0012\u0002H\u00160\u00182\u0006\u0010\u0019\u001a\u00020\u001a2\u0006\u0010\u001b\u001a\u0002H\u00162\u0006\u0010\u001c\u001a\u00020\u001d2\u0014\b\u0002\u0010\u000f\u001a\u000e\u0012\u0004\u0012\u00020\u0011\u0012\u0004\u0012\u00020\u00120\u0010H\u0086@\u00a2\u0006\u0002\u0010\u001e\u00a8\u0006\u001f"}, d2={"Lcom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl$Companion;", "", "<init>", "()V", "createFrom", "Lcom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl;", "agentConfiguration", "Lcom/google/studiobot/agentsdk/agents/AgentConfiguration;", "isSubAgent", "", "project", "Lcom/intellij/openapi/project/Project;", "toolsProviders", "", "Lcom/google/studiobot/agentsdk/tools/ToolsProvider;", "eventDispatcher", "Lkotlin/Function1;", "Lcom/google/studiobot/agentsdk/conversations/ConversationEvent;", "", "clock", "Lkotlinx/datetime/Clock;", "callTool", "T", "tool", "Lcom/google/studiobot/agentsdk/tools/Tool;", "step", "Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;", "args", "context", "Lcom/google/studiobot/agentsdk/tools/ToolContext;", "(Lcom/google/studiobot/agentsdk/tools/Tool;Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;Ljava/lang/Object;Lcom/google/studiobot/agentsdk/tools/ToolContext;Lkotlin/jvm/functions/Function1;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.v2.agent-sdk"})
    @SourceDebugExtension(value={"SMAP\nToolCallProcessorImpl.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ToolCallProcessorImpl.kt\ncom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl$Companion\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,286:1\n1642#2,10:287\n1915#2:297\n1916#2:299\n1652#2:300\n1391#2:301\n1480#2,5:302\n1586#2:307\n1661#2,3:308\n1586#2:311\n1661#2,3:312\n1#3:298\n*S KotlinDebug\n*F\n+ 1 ToolCallProcessorImpl.kt\ncom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl$Companion\n*L\n79#1:287,10\n79#1:297\n79#1:299\n79#1:300\n79#1:301\n79#1:302,5\n80#1:307\n80#1:308,3\n86#1:311\n86#1:312,3\n79#1:298\n*E\n"})
    public static final class Companion {
        private Companion() {
        }

        /*
         * WARNING - void declaration
         */
        @NotNull
        public final ToolCallProcessorImpl createFrom(@NotNull AgentConfiguration agentConfiguration, boolean isSubAgent, @NotNull Project project2, @NotNull List<? extends ToolsProvider> toolsProviders, @NotNull Function1<? super ConversationEvent, Unit> eventDispatcher, @NotNull Clock clock) {
            Collection collection;
            Iterable $this$mapTo$iv$iv;
            Iterable $this$map$iv;
            Object list$iv$iv;
            Object it;
            void $this$flatMapTo$iv$iv;
            Iterable $this$flatMap$iv;
            void $this$mapNotNullTo$iv$iv;
            Iterable $this$mapNotNull$iv;
            List list;
            Intrinsics.checkNotNullParameter((Object)agentConfiguration, (String)"agentConfiguration");
            Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
            Intrinsics.checkNotNullParameter(toolsProviders, (String)"toolsProviders");
            Intrinsics.checkNotNullParameter(eventDispatcher, (String)"eventDispatcher");
            Intrinsics.checkNotNullParameter((Object)clock, (String)"clock");
            List $this$createFrom_u24lambda_u241 = list = CollectionsKt.createListBuilder();
            boolean bl = false;
            Iterable iterable = AgentConfigurationsKt.resolveTools(agentConfiguration);
            List list2 = $this$createFrom_u24lambda_u241;
            boolean $i$f$mapNotNull = false;
            void var14_13 = $this$mapNotNull$iv;
            Collection destination$iv$iv = new ArrayList();
            boolean $i$f$mapNotNullTo = false;
            void $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
            boolean $i$f$forEach = false;
            Iterator iterator = $this$forEach$iv$iv$iv.iterator();
            while (iterator.hasNext()) {
                ToolSet it$iv$iv;
                Object element$iv$iv$iv;
                Object element$iv$iv = element$iv$iv$iv = iterator.next();
                boolean bl2 = false;
                ToolSetId it2 = (ToolSetId)element$iv$iv;
                boolean bl3 = false;
                if (ToolsProviderKt.getToolSet(toolsProviders, project2, it2) == null) continue;
                boolean bl4 = false;
                destination$iv$iv.add(it$iv$iv);
            }
            $this$mapNotNull$iv = (List)destination$iv$iv;
            boolean $i$f$flatMap = false;
            $this$mapNotNullTo$iv$iv = $this$flatMap$iv;
            destination$iv$iv = new ArrayList();
            boolean $i$f$flatMapTo = false;
            for (Object element$iv$iv : $this$flatMapTo$iv$iv) {
                it = (ToolSet)element$iv$iv;
                boolean bl5 = false;
                list$iv$iv = it.getTools(project2);
                CollectionsKt.addAll((Collection)destination$iv$iv, (Iterable)list$iv$iv);
            }
            list2.addAll((List)destination$iv$iv);
            $this$flatMap$iv = agentConfiguration.getSubAgents();
            list2 = $this$createFrom_u24lambda_u241;
            boolean $i$f$map = false;
            $this$flatMapTo$iv$iv = $this$map$iv;
            destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            for (Object item$iv$iv : $this$mapTo$iv$iv) {
                list$iv$iv = (AgentConfiguration)item$iv$iv;
                collection = destination$iv$iv;
                boolean bl6 = false;
                collection.add(SubAgentTool.Companion.create((AgentConfiguration)it));
            }
            list2.addAll((List)destination$iv$iv);
            if (isSubAgent) {
                $this$createFrom_u24lambda_u241.add(new HandOffTool());
            }
            if (agentConfiguration.getIncludeMcpTools() && StudioBotFlags.Companion.getInstance().isMcpHostEnabled()) {
                $this$map$iv = McpHost.Companion.getInstance(project2).getTools().entrySet();
                list2 = $this$createFrom_u24lambda_u241;
                $i$f$map = false;
                $this$mapTo$iv$iv = $this$map$iv;
                destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                $i$f$mapTo = false;
                for (Object item$iv$iv : $this$mapTo$iv$iv) {
                    it = (Map.Entry)item$iv$iv;
                    collection = destination$iv$iv;
                    boolean bl7 = false;
                    collection.add(new McpToolWrapper((Client)it.getValue(), (io.modelcontextprotocol.kotlin.sdk.types.Tool)it.getKey()));
                }
                list2.addAll((List)destination$iv$iv);
            }
            List toolList = CollectionsKt.build((List)list);
            return new ToolCallProcessorImpl(toolList, eventDispatcher, clock);
        }

        public static /* synthetic */ ToolCallProcessorImpl createFrom$default(Companion companion, AgentConfiguration agentConfiguration, boolean bl, Project project2, List list, Function1 function1, Clock clock, int n, Object object) {
            if ((n & 0x10) != 0) {
                function1 = Companion::createFrom$lambda$0;
            }
            if ((n & 0x20) != 0) {
                clock = (Clock)Clock.System.INSTANCE;
            }
            return companion.createFrom(agentConfiguration, bl, project2, list, (Function1<? super ConversationEvent, Unit>)function1, clock);
        }

        @Nullable
        public final <T> Object callTool(@NotNull Tool<T> tool, @NotNull MutableToolCallStep step2, @NotNull T args, @NotNull ToolContext context2, @NotNull Function1<? super ConversationEvent, Unit> eventDispatcher, @NotNull Continuation<? super Unit> $completion) {
            ToolHandler toolHandler = tool.createHandler(context2, args);
            Trajectory trajectory2 = new Trajectory(step2){
                final /* synthetic */ MutableToolCallStep $step;
                {
                    this.$step = $step;
                }

                public String getId() {
                    return "trajector_id";
                }

                public List<Step> getSteps() {
                    return CollectionsKt.listOf((Object)this.$step);
                }

                public List<Step> getExecutionSteps() {
                    return this.getSteps();
                }

                public List<Step> getTimelineSteps() {
                    return this.getSteps();
                }
            };
            ToolCallProcessorImpl processor = new ToolCallProcessorImpl(CollectionsKt.listOf(tool), eventDispatcher, null, 4, null);
            Object object = processor.runHandler(tool.getName(), trajectory2, step2, toolHandler, (Continuation<? super Unit>)$completion);
            if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                return object;
            }
            return Unit.INSTANCE;
        }

        public static /* synthetic */ Object callTool$default(Companion companion, Tool tool, MutableToolCallStep mutableToolCallStep, Object object, ToolContext toolContext, Function1 function1, Continuation continuation, int n, Object object2) {
            if ((n & 0x10) != 0) {
                function1 = Companion::callTool$lambda$0;
            }
            return companion.callTool(tool, mutableToolCallStep, object, toolContext, (Function1<? super ConversationEvent, Unit>)function1, (Continuation<? super Unit>)continuation);
        }

        private static final Unit createFrom$lambda$0(ConversationEvent it) {
            Intrinsics.checkNotNullParameter((Object)it, (String)"it");
            return Unit.INSTANCE;
        }

        private static final Unit callTool$lambda$0(ConversationEvent it) {
            Intrinsics.checkNotNullParameter((Object)it, (String)"it");
            return Unit.INSTANCE;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}

