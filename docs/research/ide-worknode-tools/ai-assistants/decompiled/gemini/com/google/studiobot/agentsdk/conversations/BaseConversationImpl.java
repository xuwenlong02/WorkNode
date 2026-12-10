/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.annotation.VisibleForTesting
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlin.Pair
 *  kotlin.ResultKt
 *  kotlin.TuplesKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlinx.datetime.Clock
 *  kotlinx.datetime.Clock$System
 *  kotlinx.datetime.Instant
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.studiobot.agentsdk.conversations;

import androidx.annotation.VisibleForTesting;
import com.google.aiplugin.mcp.tools.SchemaKt;
import com.google.studiobot.agentsdk.agents.AgentConfiguration;
import com.google.studiobot.agentsdk.agents.AgentConfigurationsKt;
import com.google.studiobot.agentsdk.agentsmd.AgentsMdFileProvider;
import com.google.studiobot.agentsdk.conversations.AgentEnvironment;
import com.google.studiobot.agentsdk.conversations.BaseConversationImpl;
import com.google.studiobot.agentsdk.conversations.BaseConversationImplKt;
import com.google.studiobot.agentsdk.conversations.ConversationEvent;
import com.google.studiobot.agentsdk.conversations.ConversationState;
import com.google.studiobot.agentsdk.conversations.planning.ArtifactDirectory;
import com.google.studiobot.agentsdk.conversations.planning.prompts.ArtifactsKt;
import com.google.studiobot.agentsdk.conversations.planning.prompts.PlanningModeArtifactsKt;
import com.google.studiobot.agentsdk.conversations.planning.prompts.PlanningModeKt;
import com.google.studiobot.agentsdk.harness.ToolCallProcessorImpl;
import com.google.studiobot.agentsdk.impl.tools.McpToolWrapper;
import com.google.studiobot.agentsdk.io.AgentDocumentTracker;
import com.google.studiobot.agentsdk.io.AgentDocumentTrackerImpl;
import com.google.studiobot.agentsdk.prompt.ProjectStructureContext;
import com.google.studiobot.agentsdk.prompt.ProjectStructureContextProvider;
import com.google.studiobot.agentsdk.prompt.PromptSectionOp;
import com.google.studiobot.agentsdk.prompt.PromptSectionType;
import com.google.studiobot.agentsdk.prompt.SystemPromptBuilder;
import com.google.studiobot.agentsdk.prompt.UserPromptSectionProvider;
import com.google.studiobot.agentsdk.tools.Tool;
import com.google.studiobot.agentsdk.tools.ToolExtensionsKt;
import com.google.studiobot.agentsdk.tools.ToolsProviderKt;
import com.google.studiobot.agentsdk.trajectory.BasicContextStepImpl;
import com.google.studiobot.agentsdk.trajectory.FunctionStepImpl;
import com.google.studiobot.agentsdk.trajectory.MutableTrajectory;
import com.google.studiobot.agentsdk.trajectory.Severity;
import com.google.studiobot.agentsdk.trajectory.Step;
import com.google.studiobot.agentsdk.trajectory.SystemStep;
import com.google.studiobot.agentsdk.trajectory.SystemStepImpl;
import com.google.studiobot.agentsdk.trajectory.UserLogStepImpl;
import com.google.studiobot.datamodel.models.ToolFunction;
import com.google.studiobot.datamodel.skills.Skill;
import com.google.studiobot.datamodel.skills.SkillFolder;
import com.google.studiobot.datamodel.tools.ToolSetId;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import java.lang.invoke.LambdaMetafactory;
import java.nio.file.Path;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import kotlin.Metadata;
import kotlin.Pair;
import kotlin.ResultKt;
import kotlin.TuplesKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlinx.datetime.Clock;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000x\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\u0010\u001e\n\u0002\u0018\u0002\n\u0002\b\u0006\b \u0018\u00002\u00020\u0001B#\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\b\u0010\u0004\u001a\u0004\u0018\u00010\u0005\u0012\b\b\u0002\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\u0004\b\b\u0010\tJ\u0010\u0010-\u001a\u00020.2\u0006\u0010/\u001a\u000200H&J\u000e\u00101\u001a\u00020.H\u0084@\u00a2\u0006\u0002\u00102J\b\u00103\u001a\u00020.H\u0002J\u0010\u00104\u001a\u00020.H\u0081@\u00a2\u0006\u0004\b5\u00102J\u001c\u00106\u001a\b\u0012\u0004\u0012\u00020807*\f\u0012\b\u0012\u0006\u0012\u0002\b\u00030:09H\u0002J\u000e\u0010;\u001a\u00020.H\u0096@\u00a2\u0006\u0002\u00102J\u0016\u0010<\u001a\u00020.2\u0006\u0010=\u001a\u00020\u0013H\u0096@\u00a2\u0006\u0002\u0010>J\b\u0010?\u001a\u00020.H\u0004R\u0014\u0010\u0002\u001a\u00020\u0003X\u0080\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000bR\u0014\u0010\u0006\u001a\u00020\u0007X\u0084\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\rR\u0012\u0010\u000e\u001a\u00020\u000fX\u00a0\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0010\u0010\u0011R\u0012\u0010\u0012\u001a\u00020\u0013X\u00a4\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0012\u0010\u0014R\u0012\u0010\u0015\u001a\u00020\u0016X\u00a4\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0017\u0010\u0018R\u001a\u0010\u0019\u001a\u00020\u001aX\u0084.\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u001b\u0010\u001c\"\u0004\b\u001d\u0010\u001eR\u0012\u0010\u001f\u001a\u00020 X\u00a0\u0004\u00a2\u0006\u0006\u001a\u0004\b!\u0010\"R\u0014\u0010#\u001a\u00020$X\u0084\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b%\u0010&R\u001a\u0010'\u001a\u00020(8@X\u0081\u0004\u00a2\u0006\f\u0012\u0004\b)\u0010*\u001a\u0004\b+\u0010,\u00a8\u0006@"}, d2={"Lcom/google/studiobot/agentsdk/conversations/BaseConversationImpl;", "", "agentConfiguration", "Lcom/google/studiobot/agentsdk/agents/AgentConfiguration;", "initialState", "Lcom/google/studiobot/agentsdk/conversations/ConversationState;", "clock", "Lkotlinx/datetime/Clock;", "<init>", "(Lcom/google/studiobot/agentsdk/agents/AgentConfiguration;Lcom/google/studiobot/agentsdk/conversations/ConversationState;Lkotlinx/datetime/Clock;)V", "getAgentConfiguration$aiplugin_v2_agent_sdk", "()Lcom/google/studiobot/agentsdk/agents/AgentConfiguration;", "getClock", "()Lkotlinx/datetime/Clock;", "project", "Lcom/intellij/openapi/project/Project;", "getProject$aiplugin_v2_agent_sdk", "()Lcom/intellij/openapi/project/Project;", "isSubAgent", "", "()Z", "agentEnvironment", "Lcom/google/studiobot/agentsdk/conversations/AgentEnvironment;", "getAgentEnvironment", "()Lcom/google/studiobot/agentsdk/conversations/AgentEnvironment;", "toolCallProcessor", "Lcom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl;", "getToolCallProcessor", "()Lcom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl;", "setToolCallProcessor", "(Lcom/google/studiobot/agentsdk/harness/ToolCallProcessorImpl;)V", "trajectory", "Lcom/google/studiobot/agentsdk/trajectory/MutableTrajectory;", "getTrajectory$aiplugin_v2_agent_sdk", "()Lcom/google/studiobot/agentsdk/trajectory/MutableTrajectory;", "documentTracker", "Lcom/google/studiobot/agentsdk/io/AgentDocumentTrackerImpl;", "getDocumentTracker", "()Lcom/google/studiobot/agentsdk/io/AgentDocumentTrackerImpl;", "docTrackerForTest", "Lcom/google/studiobot/agentsdk/io/AgentDocumentTracker;", "getDocTrackerForTest$aiplugin_v2_agent_sdk$annotations", "()V", "getDocTrackerForTest$aiplugin_v2_agent_sdk", "()Lcom/google/studiobot/agentsdk/io/AgentDocumentTracker;", "dispatch", "", "event", "Lcom/google/studiobot/agentsdk/conversations/ConversationEvent;", "initialize", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "initializeToolProcessor", "initializeTrajectory", "initializeTrajectory$aiplugin_v2_agent_sdk", "toPromptFunctions", "", "Lcom/google/studiobot/datamodel/models/ToolFunction;", "", "Lcom/google/studiobot/agentsdk/tools/Tool;", "clear", "rollback", "removeLastUserQuery", "(ZLkotlin/coroutines/Continuation;)Ljava/lang/Object;", "insertCurrentTime", "aiplugin.v2.agent-sdk"})
@SourceDebugExtension(value={"SMAP\nBaseConversationImpl.kt\nKotlin\n*S Kotlin\n*F\n+ 1 BaseConversationImpl.kt\ncom/google/studiobot/agentsdk/conversations/BaseConversationImpl\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,262:1\n1586#2:263\n1661#2,3:264\n296#2,2:267\n1391#2:269\n1480#2,5:270\n1642#2,10:275\n1915#2:285\n1916#2:287\n1652#2:288\n1642#2,10:289\n1915#2:299\n1916#2:302\n1652#2:303\n1642#2,10:305\n1915#2:315\n1916#2:317\n1652#2:318\n1391#2:320\n1480#2,5:321\n1696#2,8:326\n1642#2,10:334\n1915#2:344\n1916#2:346\n1652#2:347\n777#2:348\n873#2,2:349\n1642#2,10:351\n1915#2:361\n1916#2:363\n1652#2:364\n1#3:286\n1#3:300\n1#3:301\n1#3:304\n1#3:316\n1#3:319\n1#3:345\n1#3:362\n*S KotlinDebug\n*F\n+ 1 BaseConversationImpl.kt\ncom/google/studiobot/agentsdk/conversations/BaseConversationImpl\n*L\n100#1:263\n100#1:264,3\n107#1:267,2\n113#1:269\n113#1:270,5\n159#1:275,10\n159#1:285\n159#1:287\n159#1:288\n163#1:289,10\n163#1:299\n163#1:302\n163#1:303\n170#1:305,10\n170#1:315\n170#1:317\n170#1:318\n177#1:320\n177#1:321,5\n178#1:326,8\n182#1:334,10\n182#1:344\n182#1:346\n182#1:347\n203#1:348\n203#1:349,2\n221#1:351,10\n221#1:361\n221#1:363\n221#1:364\n159#1:286\n163#1:301\n170#1:316\n182#1:345\n221#1:362\n*E\n"})
public abstract class BaseConversationImpl {
    @NotNull
    private final AgentConfiguration agentConfiguration;
    @NotNull
    private final Clock clock;
    protected ToolCallProcessorImpl toolCallProcessor;
    @NotNull
    private final AgentDocumentTrackerImpl documentTracker;

    public BaseConversationImpl(@NotNull AgentConfiguration agentConfiguration, @Nullable ConversationState initialState, @NotNull Clock clock) {
        Intrinsics.checkNotNullParameter((Object)agentConfiguration, (String)"agentConfiguration");
        Intrinsics.checkNotNullParameter((Object)clock, (String)"clock");
        this.agentConfiguration = agentConfiguration;
        this.clock = clock;
        this.documentTracker = new AgentDocumentTrackerImpl(null, 1, null);
    }

    public /* synthetic */ BaseConversationImpl(AgentConfiguration agentConfiguration, ConversationState conversationState, Clock clock, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 4) != 0) {
            clock = (Clock)Clock.System.INSTANCE;
        }
        this(agentConfiguration, conversationState, clock);
    }

    @NotNull
    public final AgentConfiguration getAgentConfiguration$aiplugin_v2_agent_sdk() {
        return this.agentConfiguration;
    }

    @NotNull
    protected final Clock getClock() {
        return this.clock;
    }

    @NotNull
    public abstract Project getProject$aiplugin_v2_agent_sdk();

    protected abstract boolean isSubAgent();

    @NotNull
    protected abstract AgentEnvironment getAgentEnvironment();

    @NotNull
    protected final ToolCallProcessorImpl getToolCallProcessor() {
        ToolCallProcessorImpl toolCallProcessorImpl = this.toolCallProcessor;
        if (toolCallProcessorImpl != null) {
            return toolCallProcessorImpl;
        }
        Intrinsics.throwUninitializedPropertyAccessException((String)"toolCallProcessor");
        return null;
    }

    protected final void setToolCallProcessor(@NotNull ToolCallProcessorImpl toolCallProcessorImpl) {
        Intrinsics.checkNotNullParameter((Object)toolCallProcessorImpl, (String)"<set-?>");
        this.toolCallProcessor = toolCallProcessorImpl;
    }

    @NotNull
    public abstract MutableTrajectory getTrajectory$aiplugin_v2_agent_sdk();

    @NotNull
    protected final AgentDocumentTrackerImpl getDocumentTracker() {
        return this.documentTracker;
    }

    @NotNull
    public final AgentDocumentTracker getDocTrackerForTest$aiplugin_v2_agent_sdk() {
        return this.documentTracker;
    }

    @VisibleForTesting
    public static /* synthetic */ void getDocTrackerForTest$aiplugin_v2_agent_sdk$annotations() {
    }

    public abstract void dispatch(@NotNull ConversationEvent var1);

    @Nullable
    protected final Object initialize(@NotNull Continuation<? super Unit> $completion) {
        this.initializeToolProcessor();
        Object object = this.initializeTrajectory$aiplugin_v2_agent_sdk($completion);
        if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
            return object;
        }
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    private final void initializeToolProcessor() {
        if (this.toolCallProcessor == null) {
            Collection<String> collection;
            void $this$mapTo$iv$iv;
            void $this$map$iv;
            this.dispatch(new ConversationEvent.ToolLoadingStarted(this.getTrajectory$aiplugin_v2_agent_sdk().getId(), false, null, 0L, 14, null));
            this.setToolCallProcessor(ToolCallProcessorImpl.Companion.createFrom(this.agentConfiguration, this.isSubAgent(), this.getProject$aiplugin_v2_agent_sdk(), this.getAgentEnvironment().getToolsProviders(), (Function1<? super ConversationEvent, Unit>)((Function1)new Function1<ConversationEvent, Unit>((Object)this){

                public final void invoke(ConversationEvent p0) {
                    Intrinsics.checkNotNullParameter((Object)p0, (String)"p0");
                    ((BaseConversationImpl)this.receiver).dispatch(p0);
                }
            }), this.clock));
            Iterable iterable = this.getToolCallProcessor().getToolList$aiplugin_v2_agent_sdk();
            String string = this.getTrajectory$aiplugin_v2_agent_sdk().getId();
            BaseConversationImpl baseConversationImpl = this;
            boolean $i$f$map = false;
            void var3_5 = $this$map$iv;
            Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            for (Object item$iv$iv : $this$mapTo$iv$iv) {
                void it;
                Tool tool = (Tool)item$iv$iv;
                collection = destination$iv$iv;
                boolean bl = false;
                collection.add(it.getName());
            }
            collection = (List)destination$iv$iv;
            DefaultConstructorMarker defaultConstructorMarker = null;
            int n = 28;
            long l2 = 0L;
            String string2 = null;
            boolean bl = false;
            List list = collection;
            String string3 = string;
            baseConversationImpl.dispatch(new ConversationEvent.ToolLoadingFinished(string3, list, bl, string2, l2, n, defaultConstructorMarker));
        }
    }

    /*
     * Unable to fully structure code
     * Could not resolve type clashes
     */
    @VisibleForTesting
    @Nullable
    public final Object initializeTrajectory$aiplugin_v2_agent_sdk(@NotNull Continuation<? super Unit> $completion) {
        if (!($completion instanceof initializeTrajectory.1)) ** GOTO lbl-1000
        var30_2 = $completion;
        if ((var30_2.label & -2147483648) != 0) {
            var30_2.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                Object L$1;
                Object L$2;
                Object L$3;
                Object L$4;
                Object L$5;
                Object L$6;
                Object L$7;
                Object L$8;
                Object L$9;
                /* synthetic */ Object result;
                final /* synthetic */ BaseConversationImpl this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.initializeTrajectory$aiplugin_v2_agent_sdk((Continuation<? super Unit>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var31_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $this$firstOrNull$iv = this.getTrajectory$aiplugin_v2_agent_sdk().getSteps();
                $i$f$firstOrNull = false;
                for (T element$iv : $this$firstOrNull$iv) {
                    it = (Step)element$iv;
                    $i$a$-firstOrNull-BaseConversationImpl$initializeTrajectory$2 = false;
                    if (!(it instanceof SystemStep)) continue;
                    v0 = element$iv;
                    ** GOTO lbl21
                }
                v0 = null;
lbl21:
                // 2 sources

                if (v0 != null) {
                    return Unit.INSTANCE;
                }
                $continuation.label = 1;
                v1 = this.getAgentEnvironment().getCurrentEditorFile((Continuation<? super VirtualFile>)$continuation);
                if (v1 == var31_4) {
                    return var31_4;
                }
                ** GOTO lbl31
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v1 = $result;
lbl31:
                // 2 sources

                currentEditorFile = (VirtualFile)v1;
                builder = new SystemPromptBuilder(this.getAgentEnvironment().getDefaultPromptSections());
                $this$flatMap$iv = this.getAgentEnvironment().getUserPromptSectionProviders();
                $i$f$flatMap = false;
                $i$a$-firstOrNull-BaseConversationImpl$initializeTrajectory$2 = $this$flatMap$iv;
                destination$iv$iv = new ArrayList<E>();
                $i$f$flatMapTo = false;
                var10_21 = $this$flatMapTo$iv$iv.iterator();
lbl39:
                // 2 sources

                while (var10_21.hasNext()) {
                    element$iv$iv /* !! */  = var10_21.next();
                    it = (UserPromptSectionProvider)element$iv$iv /* !! */ ;
                    $i$a$-flatMap-BaseConversationImpl$initializeTrajectory$userOps$1 = false;
                    $continuation.L$0 = currentEditorFile;
                    $continuation.L$1 = builder;
                    $continuation.L$2 = destination$iv$iv;
                    $continuation.L$3 = var10_21;
                    $continuation.label = 2;
                    v2 = it.getUserPromptSections(this.getProject$aiplugin_v2_agent_sdk(), currentEditorFile, (Continuation<? super List<? extends Map<PromptSectionType, PromptSectionOp.Replace>>>)$continuation);
                    if (v2 == var31_4) {
                        return var31_4;
                    }
                    ** GOTO lbl63
                }
                break;
            }
            case 2: {
                $i$f$flatMap = false;
                $i$f$flatMapTo = false;
                $i$a$-flatMap-BaseConversationImpl$initializeTrajectory$userOps$1 = false;
                var10_21 = (Object[])$continuation.L$3;
                destination$iv$iv = (Collection)$continuation.L$2;
                builder = (SystemPromptBuilder)$continuation.L$1;
                currentEditorFile = (VirtualFile)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v2 = $result;
lbl63:
                // 2 sources

                list$iv$iv = (Iterable)v2;
                CollectionsKt.addAll((Collection)destination$iv$iv, (Iterable)list$iv$iv);
                ** GOTO lbl39
            }
        }
        userOps = (List)destination$iv$iv;
        $this$initializeTrajectory_u24lambda_u242 = $i$f$flatMap = CollectionsKt.createListBuilder();
        $i$a$-buildList-BaseConversationImpl$initializeTrajectory$agentOps$1 = false;
        $this$initializeTrajectory_u24lambda_u242.add(this.agentConfiguration.getPromptSectionOperations());
        if (this.isSubAgent()) {
            $this$initializeTrajectory_u24lambda_u242.add(MapsKt.mapOf((Pair)TuplesKt.to((Object)PromptSectionType.SYSTEM_INSTRUCTIONS, (Object)new PromptSectionOp.Append(PromptSectionType.SYSTEM_INSTRUCTIONS, "## Sub Agent Handling\n* You are a sub-agent running a task requested from another agent. You **MUST** complete the task and return a result.\n* **Exiting the sub-agent**:  You **MUST** use the 'hand_off' tool to return the result. Failure to do so will result in a FAILURE with the parent agent NOT RECEIVING the result of this agent."))));
        }
        if (this.agentConfiguration.getEnablePlanningMode()) {
            artifactDirectoryPath = ArtifactDirectory.INSTANCE.getArtifactDirectoryPath(this.getProject$aiplugin_v2_agent_sdk(), this.getTrajectory$aiplugin_v2_agent_sdk().getId());
            var10_21 = new String[]{ArtifactsKt.artifactsSystemPrompt(artifactDirectoryPath), PlanningModeKt.getPLANNING_MODE_SYSTEM_PROMPT(), PlanningModeArtifactsKt.planningModeArtifactsSystemPrompt(artifactDirectoryPath)};
            $this$initializeTrajectory_u24lambda_u242.add(MapsKt.mapOf((Pair)TuplesKt.to((Object)PromptSectionType.SYSTEM_INSTRUCTIONS, (Object)new PromptSectionOp.Append(PromptSectionType.SYSTEM_INSTRUCTIONS, CollectionsKt.joinToString$default((Iterable)CollectionsKt.listOf((Object[])var10_21), (CharSequence)"\n\n", null, null, (int)0, null, null, (int)62, null)))));
        }
        agentOps = CollectionsKt.build((List)$i$f$flatMap);
        this.dispatch(new ConversationEvent.SkillLoadingStarted(this.getTrajectory$aiplugin_v2_agent_sdk().getId(), false, null, 0L, 14, null));
        $continuation.L$0 = currentEditorFile;
        $continuation.L$1 = builder;
        $continuation.L$2 = userOps;
        $continuation.L$3 = agentOps;
        $continuation.label = 3;
        v3 = this.getAgentEnvironment().getSkillRegistry().getSkills((Continuation<? super List<Skill>>)$continuation);
        if (v3 == var31_4) {
            return var31_4;
        }
        ** GOTO lbl99
        {
            case 3: {
                agentOps = (List)$continuation.L$3;
                userOps = (List)$continuation.L$2;
                builder = (SystemPromptBuilder)$continuation.L$1;
                currentEditorFile = (VirtualFile)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v3 = $result;
lbl99:
                // 2 sources

                skills = (List)v3;
                skillContent = BaseConversationImplKt.toText(skills);
                this.dispatch(new ConversationEvent.SkillLoadingFinished(this.getTrajectory$aiplugin_v2_agent_sdk().getId(), skills, false, null, 0L, 28, null));
                $this$mapNotNull$iv = this.getAgentEnvironment().getProjectStructureContextProviders();
                $i$f$mapNotNull = false;
                element$iv$iv /* !! */  = $this$mapNotNull$iv;
                destination$iv$iv = new ArrayList<E>();
                $i$f$mapNotNullTo = false;
                $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
                $i$f$forEach = false;
                for (Object element$iv$iv$iv : $this$forEach$iv$iv$iv) {
                    element$iv$iv /* !! */  = element$iv$iv$iv;
                    $i$a$-forEach-CollectionsKt___CollectionsKt$mapNotNullTo$1$iv$iv = false;
                    it = (ProjectStructureContextProvider)element$iv$iv /* !! */ ;
                    $i$a$-mapNotNull-BaseConversationImpl$initializeTrajectory$projectStructureContexts$1 = false;
                    if (it.getProjectStructureContext(this.getProject$aiplugin_v2_agent_sdk()) == null) continue;
                    $i$a$-let-CollectionsKt___CollectionsKt$mapNotNullTo$1$1$iv$iv = false;
                    destination$iv$iv.add(it$iv$iv);
                }
                projectStructureContexts = (List)destination$iv$iv;
                $this$mapNotNull$iv = projectStructureContexts;
                $i$f$mapNotNull = false;
                destination$iv$iv = $this$mapNotNull$iv;
                destination$iv$iv /* !! */  = new ArrayList<E>();
                $i$f$mapNotNullTo = false;
                $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
                $i$f$forEach = false;
                for (Object element$iv$iv$iv : $this$forEach$iv$iv$iv) {
                    element$iv$iv = element$iv$iv$iv;
                    $i$a$-forEach-CollectionsKt___CollectionsKt$mapNotNullTo$1$iv$iv = false;
                    it = (ProjectStructureContext)element$iv$iv;
                    $i$a$-mapNotNull-BaseConversationImpl$initializeTrajectory$projectStructureContent$1 = false;
                    s = $i$a$-let-CollectionsKt___CollectionsKt$mapNotNullTo$1$1$iv$iv = it.getStructureInfo();
                    $i$a$-takeIf-BaseConversationImpl$initializeTrajectory$projectStructureContent$1$1 = false;
                    if ((((CharSequence)s).length() > 0 ? $i$a$-let-CollectionsKt___CollectionsKt$mapNotNullTo$1$1$iv$iv : null) == null) continue;
                    it$iv$iv = it$iv$iv;
                    $i$a$-let-CollectionsKt___CollectionsKt$mapNotNullTo$1$1$iv$iv = false;
                    destination$iv$iv /* !! */ .add(it$iv$iv);
                }
                it = $this$mapNotNull$iv = CollectionsKt.joinToString$default((Iterable)((List)destination$iv$iv /* !! */ ), (CharSequence)"\n\n", null, null, (int)0, null, null, (int)62, null);
                $i$a$-takeIf-BaseConversationImpl$initializeTrajectory$projectStructureContent$2 = false;
                projectStructureContent = ((CharSequence)it).length() > 0 != false ? $this$mapNotNull$iv : null;
                $this$mapNotNull$iv = projectStructureContexts;
                $i$f$mapNotNull = false;
                destination$iv$iv /* !! */  = $this$mapNotNull$iv;
                destination$iv$iv /* !! */  = new ArrayList<E>();
                $i$f$mapNotNullTo = false;
                $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
                $i$f$forEach = false;
                element$iv$iv$iv = $this$forEach$iv$iv$iv.iterator();
                while (element$iv$iv$iv.hasNext()) {
                    element$iv$iv = element$iv$iv$iv = element$iv$iv$iv.next();
                    $i$a$-forEach-CollectionsKt___CollectionsKt$mapNotNullTo$1$iv$iv = false;
                    it = (ProjectStructureContext)element$iv$iv;
                    $i$a$-mapNotNull-BaseConversationImpl$initializeTrajectory$systemInstructionsContent$1 = false;
                    if (it.getSystemInstructions() != null) {
                        s = s;
                        $i$a$-takeIf-BaseConversationImpl$initializeTrajectory$systemInstructionsContent$1$1 = false;
                        v4 = ((CharSequence)s).length() > 0 ? s : null;
                    } else {
                        v4 = null;
                    }
                    if (v4 == null) continue;
                    it$iv$iv = v4;
                    $i$a$-let-CollectionsKt___CollectionsKt$mapNotNullTo$1$1$iv$iv = false;
                    destination$iv$iv /* !! */ .add(it$iv$iv);
                }
                it = $this$mapNotNull$iv = CollectionsKt.joinToString$default((Iterable)((List)destination$iv$iv /* !! */ ), (CharSequence)"\n\n", null, null, (int)0, null, null, (int)62, null);
                $i$a$-takeIf-BaseConversationImpl$initializeTrajectory$systemInstructionsContent$2 = false;
                systemInstructionsContent = ((CharSequence)it).length() > 0 != false ? $this$mapNotNull$iv : null;
                $this$flatMap$iv = this.getAgentEnvironment().getAgentsMdFileProviders();
                $i$f$flatMap = false;
                destination$iv$iv /* !! */  = $this$flatMap$iv;
                destination$iv$iv = new ArrayList<E>();
                $i$f$flatMapTo = false;
                $i$f$forEach = $this$flatMapTo$iv$iv.iterator();
lbl177:
                // 2 sources

                while ($i$f$forEach.hasNext()) {
                    element$iv$iv /* !! */  = $i$f$forEach.next();
                    provider = (AgentsMdFileProvider)element$iv$iv /* !! */ ;
                    $i$a$-flatMap-BaseConversationImpl$initializeTrajectory$userInstructionsContent$1 = false;
                    $continuation.L$0 = currentEditorFile;
                    $continuation.L$1 = builder;
                    $continuation.L$2 = userOps;
                    $continuation.L$3 = agentOps;
                    $continuation.L$4 = skills;
                    $continuation.L$5 = skillContent;
                    $continuation.L$6 = projectStructureContent;
                    $continuation.L$7 = systemInstructionsContent;
                    $continuation.L$8 = destination$iv$iv;
                    $continuation.L$9 = $i$f$forEach;
                    $continuation.label = 4;
                    v5 = provider.getAgentsMdFiles(this.getProject$aiplugin_v2_agent_sdk(), currentEditorFile, (Continuation<? super Map<Path, String>>)$continuation);
                    if (v5 == var31_4) {
                        return var31_4;
                    }
                    ** GOTO lbl213
                }
                break;
            }
            case 4: {
                $i$f$flatMap = false;
                $i$f$flatMapTo = false;
                $i$a$-flatMap-BaseConversationImpl$initializeTrajectory$userInstructionsContent$1 = false;
                $i$f$forEach = (Iterator<T>)$continuation.L$9;
                destination$iv$iv = (Collection)$continuation.L$8;
                systemInstructionsContent = (String)$continuation.L$7;
                projectStructureContent = (String)$continuation.L$6;
                skillContent = (String)$continuation.L$5;
                skills = (List)$continuation.L$4;
                agentOps = (List)$continuation.L$3;
                userOps = (List)$continuation.L$2;
                builder = (SystemPromptBuilder)$continuation.L$1;
                currentEditorFile = (VirtualFile)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v5 = $result;
lbl213:
                // 2 sources

                list$iv$iv = ((Map)v5).entrySet();
                CollectionsKt.addAll((Collection)destination$iv$iv, (Iterable)list$iv$iv);
                ** GOTO lbl177
            }
        }
        $this$distinctBy$iv = (List)destination$iv$iv;
        $i$f$distinctBy = false;
        set$iv = new HashSet<Path>();
        list$iv /* !! */  = new ArrayList<T>();
        $i$f$flatMapTo = $this$distinctBy$iv.iterator();
        while ($i$f$flatMapTo.hasNext()) {
            e$iv = $i$f$flatMapTo.next();
            it = (Map.Entry)e$iv;
            $i$a$-distinctBy-BaseConversationImpl$initializeTrajectory$userInstructionsContent$2 = false;
            key$iv = (Path)it.getKey();
            if (!set$iv.add(key$iv)) continue;
            list$iv /* !! */ .add(e$iv);
        }
        it = $this$distinctBy$iv = CollectionsKt.joinToString$default((Iterable)list$iv /* !! */ , (CharSequence)"\n\n", null, null, (int)0, null, (Function1)(Function1)LambdaMetafactory.metafactory(null, null, null, (Ljava/lang/Object;)Ljava/lang/Object;, initializeTrajectory$lambda$10(java.util.Map$Entry ), (Ljava/util/Map$Entry;)Ljava/lang/CharSequence;)(), (int)30, null);
        $i$a$-takeIf-BaseConversationImpl$initializeTrajectory$userInstructionsContent$4 = false;
        userInstructionsContent = ((CharSequence)it).length() > 0 != false ? $this$distinctBy$iv : null;
        $this$mapNotNull$iv = AgentConfigurationsKt.resolveTools(this.agentConfiguration);
        $i$f$mapNotNull = false;
        list$iv /* !! */  = $this$mapNotNull$iv;
        destination$iv$iv = new ArrayList<E>();
        $i$f$mapNotNullTo = false;
        $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
        $i$f$forEach = false;
        var20_65 = $this$forEach$iv$iv$iv.iterator();
        while (var20_65.hasNext()) {
            element$iv$iv = element$iv$iv$iv = var20_65.next();
            $i$a$-forEach-CollectionsKt___CollectionsKt$mapNotNullTo$1$iv$iv = false;
            id = (ToolSetId)element$iv$iv;
            $i$a$-mapNotNull-BaseConversationImpl$initializeTrajectory$toolSetList$1 = false;
            if (ToolsProviderKt.getToolSet(this.getAgentEnvironment().getToolsProviders(), this.getProject$aiplugin_v2_agent_sdk(), id) == null) continue;
            $i$a$-let-CollectionsKt___CollectionsKt$mapNotNullTo$1$1$iv$iv = false;
            destination$iv$iv.add(it$iv$iv);
        }
        toolSetList = (List)destination$iv$iv;
        finalPrompt = var3_7.buildPrompt(userOps, agentOps, (String)projectStructureContent, (String)systemInstructionsContent, skillContent, (String)userInstructionsContent, toolSetList);
        this.getTrajectory$aiplugin_v2_agent_sdk().addStep(new SystemStepImpl(this.getTrajectory$aiplugin_v2_agent_sdk().newStepId(), finalPrompt));
        if (this.getToolCallProcessor().getToolList$aiplugin_v2_agent_sdk().isEmpty() == false) {
            this.getTrajectory$aiplugin_v2_agent_sdk().addStep(new FunctionStepImpl(this.getTrajectory$aiplugin_v2_agent_sdk().newStepId(), this.toPromptFunctions(this.getToolCallProcessor().getToolList$aiplugin_v2_agent_sdk())));
        }
        $this$filter$iv = skills;
        $i$f$filter = false;
        $i$f$mapNotNullTo = $this$filter$iv;
        destination$iv$iv = new ArrayList<E>();
        $i$f$filterTo = false;
        for (T element$iv$iv : $this$filterTo$iv$iv) {
            it = (Skill)element$iv$iv;
            $i$a$-filter-BaseConversationImpl$initializeTrajectory$skillsInOldLoc$1 = false;
            v6 = it.getSource();
            if (!((v6 != null ? v6.getFolder() : null) == SkillFolder.DOT_SKILLS)) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        skillsInOldLoc = (List)destination$iv$iv;
        if (((Collection)skillsInOldLoc).isEmpty() == false) {
            this.getTrajectory$aiplugin_v2_agent_sdk().addStep(new UserLogStepImpl(this.getTrajectory$aiplugin_v2_agent_sdk().newStepId(), StringsKt.trimIndent((String)("\n          The following skills were found in a '.skills' folder: " + CollectionsKt.joinToString$default((Iterable)skillsInOldLoc, (CharSequence)", ", null, null, (int)0, null, (Function1)(Function1)LambdaMetafactory.metafactory(null, null, null, (Ljava/lang/Object;)Ljava/lang/Object;, initializeTrajectory$lambda$14(com.google.studiobot.datamodel.skills.Skill ), (Lcom/google/studiobot/datamodel/skills/Skill;)Ljava/lang/CharSequence;)(), (int)30, null) + "\n\n          Discovery of skills in this folder (" + skillsInOldLoc + ") is deprecated and will stop working in a future version of Android Studio.\n          Move them to '.android-studio/skills' or '.agents/skills'.\n          ")), Severity.WARNING, false, null, 24, null));
        }
        return Unit.INSTANCE;
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * WARNING - void declaration
     */
    private final List<ToolFunction> toPromptFunctions(Collection<? extends Tool<?>> $this$toPromptFunctions) {
        void $this$mapNotNullTo$iv$iv;
        Iterable $this$mapNotNull$iv = $this$toPromptFunctions;
        boolean $i$f$mapNotNull = false;
        Iterable iterable = $this$mapNotNull$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$mapNotNullTo = false;
        void $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
        boolean $i$f$forEach = false;
        Iterator iterator = $this$forEach$iv$iv$iv.iterator();
        while (iterator.hasNext()) {
            ToolFunction it$iv$iv;
            Object element$iv$iv$iv;
            Object element$iv$iv = element$iv$iv$iv = iterator.next();
            boolean bl = false;
            Tool it = (Tool)element$iv$iv;
            boolean bl2 = false;
            if ((it instanceof McpToolWrapper ? SchemaKt.toToolFunction(((McpToolWrapper)it).getMcpTool(), ((McpToolWrapper)it).getClient()) : ToolExtensionsKt.toPromptFunction(it)) == null) continue;
            it$iv$iv = it$iv$iv;
            boolean bl3 = false;
            destination$iv$iv.add(it$iv$iv);
        }
        return (List)destination$iv$iv;
    }

    @Nullable
    public Object clear(@NotNull Continuation<? super Unit> $completion) {
        return BaseConversationImpl.clear$suspendImpl(this, $completion);
    }

    static /* synthetic */ Object clear$suspendImpl(BaseConversationImpl $this, Continuation<? super Unit> $completion) {
        $this.getTrajectory$aiplugin_v2_agent_sdk().clear();
        return Unit.INSTANCE;
    }

    @Nullable
    public Object rollback(boolean removeLastUserQuery, @NotNull Continuation<? super Unit> $completion) {
        return BaseConversationImpl.rollback$suspendImpl(this, removeLastUserQuery, $completion);
    }

    static /* synthetic */ Object rollback$suspendImpl(BaseConversationImpl $this, boolean removeLastUserQuery, Continuation<? super Unit> $completion) {
        Object object = $this.getTrajectory$aiplugin_v2_agent_sdk().rollback(removeLastUserQuery, $completion);
        if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
            return object;
        }
        return Unit.INSTANCE;
    }

    protected final void insertCurrentTime() {
        kotlinx.datetime.Instant now = this.clock.now();
        Instant javaInstant = Instant.ofEpochSecond(now.getEpochSeconds(), now.getNanosecondsOfSecond());
        OffsetDateTime nowWithOffset = OffsetDateTime.ofInstant(javaInstant, ZoneId.systemDefault());
        String string = nowWithOffset.toString();
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toString(...)");
        String isoString = string;
        this.getTrajectory$aiplugin_v2_agent_sdk().addStep(new BasicContextStepImpl(this.getTrajectory$aiplugin_v2_agent_sdk().newStepId(), "The current time in ISO 8601 format: " + isoString, false, 4, null));
    }

    private static final CharSequence initializeTrajectory$lambda$10(Map.Entry entry) {
        Intrinsics.checkNotNullParameter((Object)entry, (String)"<destruct>");
        Path path2 = (Path)entry.getKey();
        String content2 = (String)entry.getValue();
        return "## Location: " + path2 + "\n" + content2;
    }

    private static final CharSequence initializeTrajectory$lambda$14(Skill it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        return it.getFrontmatter().getName();
    }
}

