/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.SetsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function4
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlinx.coroutines.flow.Flow
 *  kotlinx.coroutines.flow.FlowCollector
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents;

import com.android.studio.ml.bot.StudioBotFlags;
import com.android.tools.idea.studiobot.Content;
import com.android.tools.idea.studiobot.configuration.ContextSharingSettingsProvider;
import com.android.tools.idea.studiobot.prompts.Prompt;
import com.android.tools.idea.studiobot.prompts.PromptBuilder;
import com.android.tools.idea.studiobot.prompts.PromptBuilderKt;
import com.android.tools.idea.studiobot.prompts.impl.PromptBuilderImpl;
import com.google.aiplugin.agents.Agent;
import com.google.aiplugin.agents.AgentTool;
import com.google.aiplugin.agents.InvocationContext;
import com.google.aiplugin.agents.LlmAgent;
import com.google.aiplugin.agents.McpToolWrapper;
import com.google.aiplugin.agents.MemoryProvider;
import com.google.aiplugin.agents.Tool;
import com.google.aiplugin.agents.harness.AgentHarnessFactory;
import com.google.aiplugin.agents.harness.ToolCallProcessor;
import com.google.aiplugin.agents.logs.AgentLogger;
import com.google.aiplugin.agents.prompts.DefaultPromptProvider;
import com.google.aiplugin.agents.prompts.PromptProvider;
import com.google.aiplugin.mcp.McpHost;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import io.modelcontextprotocol.kotlin.sdk.client.Client;
import java.lang.invoke.LambdaMetafactory;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.collections.SetsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function4;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlinx.coroutines.flow.Flow;
import kotlinx.coroutines.flow.FlowCollector;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000f\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\"\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\b\u0016\u0018\u00002\u00020\u0001B[\u0012\b\b\u0002\u0010\u0002\u001a\u00020\u0003\u0012\u0012\b\u0002\u0010\u0004\u001a\f\u0012\b\u0012\u0006\u0012\u0002\b\u00030\u00060\u0005\u0012\u0012\b\u0002\u0010\u0007\u001a\f\u0012\b\u0012\u0006\u0012\u0002\b\u00030\b0\u0005\u0012\n\b\u0002\u0010\t\u001a\u0004\u0018\u00010\n\u0012\b\b\u0002\u0010\u000b\u001a\u00020\f\u0012\n\b\u0002\u0010\r\u001a\u0004\u0018\u00010\u000e\u00a2\u0006\u0004\b\u000f\u0010\u0010J,\u0010\u0013\u001a\u00020\u00122\u0006\u0010\u0014\u001a\u00020\u00152\u0006\u0010\u0016\u001a\u00020\u00122\f\u0010\u0017\u001a\b\u0012\u0004\u0012\u00020\u00190\u0018H\u0096@\u00a2\u0006\u0002\u0010\u001aJ$\u0010\u001b\u001a\b\u0012\u0004\u0012\u00020\u00190\u001c2\u0006\u0010\u0014\u001a\u00020\u00152\u0006\u0010\u0016\u001a\u00020\u0012H\u0096@\u00a2\u0006\u0002\u0010\u001dJ&\u0010\u001e\u001a\u00020\u00122\u0006\u0010\u0016\u001a\u00020\u00122\u0006\u0010\u001f\u001a\u00020 2\f\u0010!\u001a\b\u0012\u0004\u0012\u00020\"0\u0005H\u0002J\b\u0010#\u001a\u00020\fH\u0002R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0018\u0010\u0004\u001a\f\u0012\b\u0012\u0006\u0012\u0002\b\u00030\u00060\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0018\u0010\u0007\u001a\f\u0012\b\u0012\u0006\u0012\u0002\b\u00030\b0\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0010\u0010\t\u001a\u0004\u0018\u00010\nX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u000b\u001a\u00020\fX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0011\u001a\u00020\u0012X\u0082.\u00a2\u0006\u0002\n\u0000R\u0010\u0010\r\u001a\u0004\u0018\u00010\u000eX\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006$"}, d2={"Lcom/google/aiplugin/agents/LlmAgent;", "Lcom/google/aiplugin/agents/Agent;", "promptProvider", "Lcom/google/aiplugin/agents/prompts/PromptProvider;", "tools", "", "Lcom/google/aiplugin/agents/Tool;", "agentTools", "Lcom/google/aiplugin/agents/AgentTool;", "memoryProvider", "Lcom/google/aiplugin/agents/MemoryProvider;", "usePromptHistory", "", "agentLogger", "Lcom/google/aiplugin/agents/logs/AgentLogger;", "<init>", "(Lcom/google/aiplugin/agents/prompts/PromptProvider;Ljava/util/Set;Ljava/util/Set;Lcom/google/aiplugin/agents/MemoryProvider;ZLcom/google/aiplugin/agents/logs/AgentLogger;)V", "agentPrompt", "Lcom/android/tools/idea/studiobot/prompts/Prompt;", "processEphemeralMessages", "context", "Lcom/google/aiplugin/agents/InvocationContext;", "prompt", "flowCollector", "Lkotlinx/coroutines/flow/FlowCollector;", "Lcom/android/tools/idea/studiobot/Content;", "(Lcom/google/aiplugin/agents/InvocationContext;Lcom/android/tools/idea/studiobot/prompts/Prompt;Lkotlinx/coroutines/flow/FlowCollector;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "run", "Lkotlinx/coroutines/flow/Flow;", "(Lcom/google/aiplugin/agents/InvocationContext;Lcom/android/tools/idea/studiobot/prompts/Prompt;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "addRecentlyRevertedFiles", "project", "Lcom/intellij/openapi/project/Project;", "filesWithRecentlyRevertedChanges", "Lcom/intellij/openapi/vfs/VirtualFile;", "isAgentLoggingEnabled", "aiplugin.agents.agents-core"})
@SourceDebugExtension(value={"SMAP\nLlmAgent.kt\nKotlin\n*S Kotlin\n*F\n+ 1 LlmAgent.kt\ncom/google/aiplugin/agents/LlmAgent\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 PromptBuilder.kt\ncom/android/tools/idea/studiobot/prompts/PromptBuilderKt\n+ 4 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 5 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n*L\n1#1,162:1\n1586#2:163\n1661#2,3:164\n1807#2,2:175\n1809#2:178\n1807#2,3:180\n1807#2,2:206\n1809#2:209\n79#3,6:167\n86#3:174\n87#3:177\n88#3:179\n85#3,15:183\n79#3,8:198\n87#3:208\n88#3:210\n85#3,15:211\n1#4:173\n23#5:226\n*S KotlinDebug\n*F\n+ 1 LlmAgent.kt\ncom/google/aiplugin/agents/LlmAgent\n*L\n68#1:163\n68#1:164,3\n85#1:175,2\n85#1:178\n85#1:180,3\n123#1:206,2\n123#1:209\n85#1:167,6\n85#1:174\n85#1:177\n85#1:179\n85#1:183,15\n123#1:198,8\n123#1:208\n123#1:210\n123#1:211,15\n147#1:226\n*E\n"})
public class LlmAgent
implements Agent {
    @NotNull
    private final PromptProvider promptProvider;
    @NotNull
    private final Set<Tool<?>> tools;
    @NotNull
    private final Set<AgentTool<?>> agentTools;
    @Nullable
    private final MemoryProvider memoryProvider;
    private final boolean usePromptHistory;
    private Prompt agentPrompt;
    @Nullable
    private final AgentLogger agentLogger;

    public LlmAgent(@NotNull PromptProvider promptProvider, @NotNull Set<? extends Tool<?>> tools2, @NotNull Set<? extends AgentTool<?>> agentTools, @Nullable MemoryProvider memoryProvider, boolean usePromptHistory, @Nullable AgentLogger agentLogger) {
        Intrinsics.checkNotNullParameter((Object)promptProvider, (String)"promptProvider");
        Intrinsics.checkNotNullParameter(tools2, (String)"tools");
        Intrinsics.checkNotNullParameter(agentTools, (String)"agentTools");
        this.promptProvider = promptProvider;
        this.tools = tools2;
        this.agentTools = agentTools;
        this.memoryProvider = memoryProvider;
        this.usePromptHistory = usePromptHistory;
        this.agentLogger = this.isAgentLoggingEnabled() ? agentLogger : null;
    }

    public /* synthetic */ LlmAgent(PromptProvider promptProvider, Set set, Set set2, MemoryProvider memoryProvider, boolean bl, AgentLogger agentLogger, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 1) != 0) {
            promptProvider = new DefaultPromptProvider();
        }
        if ((n & 2) != 0) {
            set = SetsKt.emptySet();
        }
        if ((n & 4) != 0) {
            set2 = SetsKt.emptySet();
        }
        if ((n & 8) != 0) {
            memoryProvider = null;
        }
        if ((n & 0x10) != 0) {
            bl = false;
        }
        if ((n & 0x20) != 0) {
            agentLogger = null;
        }
        this(promptProvider, set, set2, memoryProvider, bl, agentLogger);
    }

    @Nullable
    public Object processEphemeralMessages(@NotNull InvocationContext context2, @NotNull Prompt prompt2, @NotNull FlowCollector<? super Content> flowCollector, @NotNull Continuation<? super Prompt> $completion) {
        return prompt2;
    }

    @Override
    @Nullable
    public Object run(@NotNull InvocationContext context2, @NotNull Prompt prompt2, @NotNull Continuation<? super Flow<? extends Content>> $completion) {
        return LlmAgent.run$suspendImpl(this, context2, prompt2, $completion);
    }

    /*
     * Unable to fully structure code
     */
    static /* synthetic */ Object run$suspendImpl(LlmAgent var0, InvocationContext var1_1, Prompt var2_2, Continuation<? super Flow<? extends Content>> $completion) {
        if (!($completion instanceof run.1)) ** GOTO lbl-1000
        var33_4 = $completion;
        if ((var33_4.label & -2147483648) != 0) {
            var33_4.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(var0, $completion){
                Object L$0;
                Object L$1;
                Object L$2;
                Object L$3;
                Object L$4;
                Object L$5;
                Object L$6;
                Object L$7;
                /* synthetic */ Object result;
                final /* synthetic */ LlmAgent this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return LlmAgent.run$suspendImpl(this.this$0, null, null, (Continuation<? super Flow<? extends Content>>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var34_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                project = context.getProject();
                if (StudioBotFlags.Companion.getInstance().isMcpHostEnabled()) {
                    $this$map$iv = McpHost.Companion.getInstance(project).getTools().entrySet();
                    $i$f$map = false;
                    var8_11 = $this$map$iv;
                    destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                    $i$f$mapTo = false;
                    for (Object item$iv$iv : $this$mapTo$iv$iv) {
                        var13_18 = (Map.Entry)item$iv$iv;
                        var31_20 = destination$iv$iv;
                        $i$a$-map-LlmAgent$run$mcpTools$1 = false;
                        var31_20.add(new McpToolWrapper((Client)it.getValue(), (io.modelcontextprotocol.kotlin.sdk.types.Tool)it.getKey()));
                    }
                    v0 = (List)destination$iv$iv;
                } else {
                    v0 = CollectionsKt.emptyList();
                }
                mcpTools = v0;
                callProcessor = new ToolCallProcessor(SetsKt.plus($this.tools, (Iterable)mcpTools), $this.agentTools, project, $this.agentLogger);
                v1 = context.getAgentTaskId();
                if (v1 == null) {
                    v2 = UUID.randomUUID().toString();
                    v1 = v2;
                    Intrinsics.checkNotNullExpressionValue((Object)v2, (String)"toString(...)");
                }
                userPromptId = v1;
                v3 = $this;
                if (!$this.usePromptHistory || $this.agentPrompt == null) ** GOTO lbl45
                v4 = $this.agentPrompt;
                if (v4 == null) {
                    Intrinsics.throwUninitializedPropertyAccessException((String)"agentPrompt");
                    v4 = null;
                }
                ** GOTO lbl142
lbl45:
                // 1 sources

                $this$mapTo$iv$iv = project;
                var31_20 = v3;
                $continuation.L$0 = $this;
                $continuation.L$1 = context;
                $continuation.L$2 = prompt;
                $continuation.L$3 = project;
                $continuation.L$4 = callProcessor;
                $continuation.L$5 = userPromptId;
                $continuation.L$6 = $this$mapTo$iv$iv;
                $continuation.L$7 = var31_20;
                $continuation.label = 1;
                v5 = $this.promptProvider.prompt(context, (Continuation<? super Prompt>)$continuation);
                if (v5 == var34_6) {
                    return var34_6;
                }
                ** GOTO lbl71
            }
            case 1: {
                var31_20 = (LlmAgent)$continuation.L$7;
                $this$mapTo$iv$iv = (Project)$continuation.L$6;
                userPromptId = (String)$continuation.L$5;
                callProcessor = (ToolCallProcessor)$continuation.L$4;
                project = (Project)$continuation.L$3;
                prompt = (Prompt)$continuation.L$2;
                context = (InvocationContext)$continuation.L$1;
                $this = (LlmAgent)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v5 = $result;
lbl71:
                // 2 sources

                destination$iv$iv = (Prompt)v5;
                $i$f$buildPrompt = false;
                builder$iv = new PromptBuilderImpl((Project)project$iv);
                if (existingPrompt$iv != null) {
                    builder$iv.addAll((Prompt)existingPrompt$iv);
                    builder$iv.addAllFunctions(existingPrompt$iv.getFunctions());
                }
                item$iv$iv = builder$iv;
                $this$run_u24lambda_u241 = (PromptBuilder)item$iv$iv;
                $i$a$-buildPrompt-LlmAgent$run$2 = false;
                v6 = $this.memoryProvider;
                if (v6 != null) {
                    it = v6;
                    $i$a$-let-LlmAgent$run$2$1 = false;
                    $this$run_u24lambda_u241.memoryMessage((Function1<? super PromptBuilder.MessageBuilder, Unit>)(Function1)LambdaMetafactory.metafactory(null, null, null, (Ljava/lang/Object;)Ljava/lang/Object;, run$lambda$1$0$0(com.google.aiplugin.agents.MemoryProvider com.google.aiplugin.agents.InvocationContext com.android.tools.idea.studiobot.prompts.PromptBuilder$MessageBuilder ), (Lcom/android/tools/idea/studiobot/prompts/PromptBuilder$MessageBuilder;)Lkotlin/Unit;)((MemoryProvider)it, (InvocationContext)context));
                }
                newMetadata = new Prompt.PromptMetadata(project, userPromptId);
                $this$run_u24lambda_u241.metadata((Function1<? super PromptBuilder.MetadataBuilder, Unit>)(Function1)LambdaMetafactory.metafactory(null, null, null, (Ljava/lang/Object;)Ljava/lang/Object;, run$lambda$1$1(com.android.tools.idea.studiobot.prompts.Prompt$PromptMetadata com.android.tools.idea.studiobot.prompts.PromptBuilder$MetadataBuilder ), (Lcom/android/tools/idea/studiobot/prompts/PromptBuilder$MetadataBuilder;)Lkotlin/Unit;)((Prompt.PromptMetadata)newMetadata));
                $this$run_u24lambda_u241.functions((Function1<? super PromptBuilder.FunctionsBuilder, Unit>)(Function1)LambdaMetafactory.metafactory(null, null, null, (Ljava/lang/Object;)Ljava/lang/Object;, run$lambda$1$2(com.google.aiplugin.agents.harness.ToolCallProcessor com.android.tools.idea.studiobot.prompts.PromptBuilder$FunctionsBuilder ), (Lcom/android/tools/idea/studiobot/prompts/PromptBuilder$FunctionsBuilder;)Lkotlin/Unit;)((ToolCallProcessor)callProcessor));
                prompt$iv = item$iv$iv.build();
                $this$any$iv$iv = prompt$iv.getMessages();
                $i$f$any = false;
                if (!($this$any$iv$iv instanceof Collection) || !((Collection)$this$any$iv$iv).isEmpty()) ** GOTO lbl96
                v7 = false;
                ** GOTO lbl134
lbl96:
                // 2 sources

                for (T element$iv$iv : $this$any$iv$iv) {
                    it$iv = (Prompt.Message)element$iv$iv;
                    $i$a$-any-PromptBuilderKt$buildPrompt$usedAnyFiles$1$iv = false;
                    $this$any$iv$iv = it$iv.getChunks();
                    $i$f$any = false;
                    if (!($this$any$iv$iv instanceof Collection) || !((Collection)$this$any$iv$iv).isEmpty()) ** GOTO lbl104
                    v8 = false;
                    ** GOTO lbl112
lbl104:
                    // 2 sources

                    for (T element$iv$iv : $this$any$iv$iv) {
                        chunk$iv = (Prompt.Chunk)element$iv$iv;
                        $i$a$-any-PromptBuilderKt$buildPrompt$usedAnyFiles$1$1$iv = false;
                        v9 = !chunk$iv.getFilesUsed().isEmpty();
                        if (!v9) continue;
                        v8 = true;
                        ** GOTO lbl112
                    }
                    v8 = false;
lbl112:
                    // 3 sources

                    if (v8) ** GOTO lbl-1000
                    if (!(it$iv instanceof Prompt.ContextMessage)) ** GOTO lbl-1000
                    $this$any$iv$iv = ((Prompt.ContextMessage)it$iv).getFiles();
                    $i$f$any = false;
                    if (!($this$any$iv$iv instanceof Collection) || !((Collection)$this$any$iv$iv).isEmpty()) ** GOTO lbl119
                    v10 = false;
                    ** GOTO lbl126
lbl119:
                    // 2 sources

                    for (T element$iv$iv : $this$any$iv$iv) {
                        file$iv = (Prompt.ContextFile)element$iv$iv;
                        $i$a$-any-PromptBuilderKt$buildPrompt$usedAnyFiles$1$2$iv = false;
                        if (!(file$iv.getAttachedByUser() == false)) continue;
                        v10 = true;
                        ** GOTO lbl126
                    }
                    v10 = false;
lbl126:
                    // 3 sources

                    if (v10) lbl-1000:
                    // 2 sources

                    {
                        v11 = true;
                    } else lbl-1000:
                    // 2 sources

                    {
                        v11 = false;
                    }
                    if (!v11) continue;
                    v7 = true;
                    ** GOTO lbl134
                }
                v7 = usedAnyFiles$iv = false;
lbl134:
                // 3 sources

                if (usedAnyFiles$iv && !ContextSharingSettingsProvider.Companion.isContextSharingAllowed((Project)project$iv)) {
                    $i$a$-check-PromptBuilderKt$buildPrompt$2$iv = false;
                    var20_28 = "User has not enabled context sharing. This setting must be checked before building a prompt that used any files as context.";
                    throw new IllegalStateException(var20_28.toString());
                }
                if (existingPrompt$iv != null) {
                    PromptBuilderKt.adjustTokenEstimate(prompt$iv, (Prompt)existingPrompt$iv);
                }
                v4 = prompt$iv;
                v3 = var31_20;
lbl142:
                // 2 sources

                v3.agentPrompt = v4;
                v12 = $this.agentPrompt;
                if (v12 == null) {
                    Intrinsics.throwUninitializedPropertyAccessException((String)"agentPrompt");
                    v12 = null;
                }
                $this.agentPrompt = PromptBuilderKt.appendPrompt(project, v12, prompt);
                promptUpdater = (Function1)LambdaMetafactory.metafactory(null, null, null, (Ljava/lang/Object;)Ljava/lang/Object;, run$lambda$2(com.google.aiplugin.agents.LlmAgent com.google.aiplugin.agents.InvocationContext com.intellij.openapi.project.Project com.android.tools.idea.studiobot.prompts.Prompt ), (Lcom/android/tools/idea/studiobot/prompts/Prompt;)Lcom/android/tools/idea/studiobot/prompts/Prompt;)((LlmAgent)$this, (InvocationContext)context, (Project)project);
                promptCollector = (Function1)LambdaMetafactory.metafactory(null, null, null, (Ljava/lang/Object;)Ljava/lang/Object;, run$lambda$3(com.google.aiplugin.agents.LlmAgent com.android.tools.idea.studiobot.prompts.Prompt ), (Lcom/android/tools/idea/studiobot/prompts/Prompt;)Lkotlin/Unit;)((LlmAgent)$this);
                harness = AgentHarnessFactory.Companion.getInstance().getDefaultHarness();
                v13 = $this.agentPrompt;
                if (v13 == null) {
                    Intrinsics.throwUninitializedPropertyAccessException((String)"agentPrompt");
                    v13 = null;
                }
                $continuation.L$0 = null;
                $continuation.L$1 = null;
                $continuation.L$2 = null;
                $continuation.L$3 = null;
                $continuation.L$4 = null;
                $continuation.L$5 = null;
                $continuation.L$6 = null;
                $continuation.L$7 = null;
                $continuation.label = 2;
                v14 = harness.run(v13, var1_1, callProcessor, (Function1<? super Prompt, ? extends Prompt>)promptUpdater, (Function4<? super InvocationContext, ? super Prompt, ? super FlowCollector<? super Content>, ? super Continuation<? super Prompt>, ? extends Object>)((Function4)new Function4<InvocationContext, Prompt, FlowCollector<? super Content>, Continuation<? super Prompt>, Object>((Object)$this){

                    public final Object invoke(InvocationContext p0, Prompt p1, FlowCollector<? super Content> p2, Continuation<? super Prompt> $completion) {
                        return ((LlmAgent)this.receiver).processEphemeralMessages(p0, p1, p2, $completion);
                    }
                }), (Function1<? super Prompt, Unit>)promptCollector, $this.agentLogger, null, (Continuation<? super Flow<? extends Content>>)$continuation);
                if (v14 == var34_6) {
                    return var34_6;
                }
                ** GOTO lbl171
            }
            case 2: {
                ResultKt.throwOnFailure((Object)$result);
                v14 = $result;
lbl171:
                // 2 sources

                return v14;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * WARNING - void declaration
     * Enabled aggressive block sorting
     */
    private final Prompt addRecentlyRevertedFiles(Prompt prompt2, Project project2, Set<? extends VirtualFile> filesWithRecentlyRevertedChanges) {
        boolean usedAnyFiles$iv;
        Prompt prompt$iv;
        void project$iv;
        Prompt existingPrompt$iv;
        block13: {
            boolean bl;
            boolean bl2;
            Iterable $this$any$iv$iv;
            block16: {
                if (filesWithRecentlyRevertedChanges.isEmpty()) {
                    return prompt2;
                }
                Project project3 = project2;
                existingPrompt$iv = prompt2;
                boolean $i$f$buildPrompt = false;
                PromptBuilderImpl builder$iv = new PromptBuilderImpl((Project)project$iv);
                if (existingPrompt$iv != null) {
                    builder$iv.addAll(existingPrompt$iv);
                    builder$iv.addAllFunctions(existingPrompt$iv.getFunctions());
                }
                PromptBuilderImpl promptBuilderImpl = builder$iv;
                PromptBuilder $this$addRecentlyRevertedFiles_u24lambda_u240 = promptBuilderImpl;
                boolean bl3 = false;
                $this$addRecentlyRevertedFiles_u24lambda_u240.userMessage((Function1<? super PromptBuilder.UserMessageBuilder, Unit>)((Function1)arg_0 -> LlmAgent.addRecentlyRevertedFiles$lambda$0$0(filesWithRecentlyRevertedChanges, arg_0)));
                prompt$iv = promptBuilderImpl.build();
                $this$any$iv$iv = prompt$iv.getMessages();
                boolean $i$f$any = false;
                if (!($this$any$iv$iv instanceof Collection) || !((Collection)$this$any$iv$iv).isEmpty()) break block16;
                bl2 = false;
                break block13;
            }
            Iterator iterator = $this$any$iv$iv.iterator();
            do {
                block21: {
                    block20: {
                        boolean bl4;
                        block15: {
                            boolean bl5;
                            boolean $i$f$any;
                            Iterable $this$any$iv$iv2;
                            Prompt.Message it$iv;
                            block14: {
                                Iterator iterator2;
                                block19: {
                                    block17: {
                                        block18: {
                                            if (!iterator.hasNext()) break block17;
                                            Object element$iv$iv = iterator.next();
                                            it$iv = (Prompt.Message)element$iv$iv;
                                            boolean bl6 = false;
                                            $this$any$iv$iv2 = it$iv.getChunks();
                                            $i$f$any = false;
                                            if (!($this$any$iv$iv2 instanceof Collection) || !((Collection)$this$any$iv$iv2).isEmpty()) break block18;
                                            bl5 = false;
                                            break block14;
                                        }
                                        iterator2 = $this$any$iv$iv2.iterator();
                                        break block19;
                                    }
                                    bl2 = false;
                                    break block13;
                                }
                                while (iterator2.hasNext()) {
                                    Object element$iv$iv = iterator2.next();
                                    Prompt.Chunk chunk$iv = (Prompt.Chunk)element$iv$iv;
                                    boolean bl7 = false;
                                    boolean bl8 = !chunk$iv.getFilesUsed().isEmpty();
                                    if (!bl8) continue;
                                    bl5 = true;
                                    break block14;
                                }
                                bl5 = false;
                            }
                            if (bl5) break block20;
                            if (!(it$iv instanceof Prompt.ContextMessage)) break block21;
                            $this$any$iv$iv2 = ((Prompt.ContextMessage)it$iv).getFiles();
                            $i$f$any = false;
                            if ($this$any$iv$iv2 instanceof Collection && ((Collection)$this$any$iv$iv2).isEmpty()) {
                                bl4 = false;
                            } else {
                                for (Object element$iv$iv : $this$any$iv$iv2) {
                                    Prompt.ContextFile file$iv = (Prompt.ContextFile)element$iv$iv;
                                    boolean bl9 = false;
                                    if (!(!file$iv.getAttachedByUser())) continue;
                                    bl4 = true;
                                    break block15;
                                }
                                bl4 = false;
                            }
                        }
                        if (!bl4) break block21;
                    }
                    bl = true;
                    continue;
                }
                bl = false;
            } while (!bl);
            bl2 = usedAnyFiles$iv = true;
        }
        if (usedAnyFiles$iv && !ContextSharingSettingsProvider.Companion.isContextSharingAllowed((Project)project$iv)) {
            boolean bl = false;
            String string = "User has not enabled context sharing. This setting must be checked before building a prompt that used any files as context.";
            throw new IllegalStateException(string.toString());
        }
        if (existingPrompt$iv != null) {
            PromptBuilderKt.adjustTokenEstimate(prompt$iv, existingPrompt$iv);
        }
        return prompt$iv;
    }

    private final boolean isAgentLoggingEnabled() {
        LlmAgent $this$thisLogger$iv = this;
        boolean $i$f$thisLogger = false;
        Logger logger = Logger.getInstance(LlmAgent.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        return logger.isTraceEnabled() || StudioBotFlags.Companion.getInstance().isVerboseBackendTracingEnabled();
    }

    private static final Unit run$lambda$1$0$0(MemoryProvider $it, InvocationContext $context, PromptBuilder.MessageBuilder $this$memoryMessage) {
        Intrinsics.checkNotNullParameter((Object)$this$memoryMessage, (String)"$this$memoryMessage");
        PromptBuilder.MessageBuilder.text$default($this$memoryMessage, $it.getMemoryPrompt($context), CollectionsKt.emptyList(), null, null, 12, null);
        return Unit.INSTANCE;
    }

    private static final Unit run$lambda$1$1(Prompt.PromptMetadata $newMetadata, PromptBuilder.MetadataBuilder $this$metadata) {
        Intrinsics.checkNotNullParameter((Object)$this$metadata, (String)"$this$metadata");
        $this$metadata.metadata($newMetadata);
        return Unit.INSTANCE;
    }

    private static final Unit run$lambda$1$2(ToolCallProcessor $callProcessor, PromptBuilder.FunctionsBuilder $this$functions) {
        Intrinsics.checkNotNullParameter((Object)$this$functions, (String)"$this$functions");
        $this$functions.functions($callProcessor.getFunctionDeclaration());
        return Unit.INSTANCE;
    }

    private static final Prompt run$lambda$2(LlmAgent this$0, InvocationContext $context, Project $project, Prompt it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        Prompt updatedPrompt = null;
        updatedPrompt = it;
        MemoryProvider memoryProvider = this$0.memoryProvider;
        if (memoryProvider != null) {
            MemoryProvider it2 = memoryProvider;
            boolean bl = false;
            updatedPrompt = PromptBuilderKt.updateMemoryInPrompt($project, updatedPrompt, it2.getMemoryPrompt($context));
        }
        Set filesWithRecentlyRevertedChanges = (Set)$context.getGetFilesWithRecentlyRevertedChanges().invoke();
        if (!((Collection)filesWithRecentlyRevertedChanges).isEmpty()) {
            updatedPrompt = this$0.addRecentlyRevertedFiles(updatedPrompt, $project, filesWithRecentlyRevertedChanges);
        }
        return updatedPrompt;
    }

    private static final Unit run$lambda$3(LlmAgent this$0, Prompt it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        this$0.agentPrompt = it;
        return Unit.INSTANCE;
    }

    private static final CharSequence addRecentlyRevertedFiles$lambda$0$0$0(VirtualFile it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        String string = it.getPath();
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getPath(...)");
        return string;
    }

    private static final Unit addRecentlyRevertedFiles$lambda$0$0(Set $filesWithRecentlyRevertedChanges, PromptBuilder.UserMessageBuilder $this$userMessage) {
        Intrinsics.checkNotNullParameter((Object)$this$userMessage, (String)"$this$userMessage");
        PromptBuilder.MessageBuilder.text$default($this$userMessage, StringsKt.trimIndent((String)("\n              Some of the previous changes made to these files have been rolled back by the user:\n\n              " + CollectionsKt.joinToString$default((Iterable)$filesWithRecentlyRevertedChanges, (CharSequence)", ", null, null, (int)0, null, LlmAgent::addRecentlyRevertedFiles$lambda$0$0$0, (int)30, null) + "\n\n              If you need to edit these files, you should read their contents again before\n              proceeding to see which changes have been rolled back. You must not restore these\n              changes.\n            ")), CollectionsKt.emptyList(), null, null, 12, null);
        return Unit.INSTANCE;
    }

    public LlmAgent() {
        this(null, null, null, null, false, null, 63, null);
    }
}

