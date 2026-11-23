/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.tools.idea.flags.StudioFlags
 *  com.android.tools.sherlock.common.perfetto.ai.PerfettoAiService
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.idea.profilers.perfetto.ai;

import com.android.tools.idea.flags.StudioFlags;
import com.android.tools.idea.gemini.GeminiPluginApi;
import com.android.tools.idea.gemini.GeminiPluginApiV2;
import com.android.tools.idea.gemini.LlmChatInToolWindowResult;
import com.android.tools.idea.gemini.LlmPrompt;
import com.android.tools.idea.gemini.LlmPromptBuilder;
import com.android.tools.idea.gemini.LlmPromptKt;
import com.android.tools.sherlock.common.perfetto.ai.PerfettoAiService;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0006\u0018\u0000 \u00102\u00020\u0001:\u0001\u0010B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\u0018\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000b2\u0006\u0010\f\u001a\u00020\u000bH\u0016J\u0018\u0010\r\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000b2\u0006\u0010\f\u001a\u00020\u000bH\u0016J\u0018\u0010\u000e\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000b2\u0006\u0010\u000f\u001a\u00020\u000bH\u0002J\u0010\u0010\u000e\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000bH\u0002R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0011"}, d2={"Lcom/android/tools/idea/profilers/perfetto/ai/GeminiPerfettoAiService;", "Lcom/android/tools/sherlock/common/perfetto/ai/PerfettoAiService;", "project", "Lcom/intellij/openapi/project/Project;", "scope", "Lkotlinx/coroutines/CoroutineScope;", "<init>", "(Lcom/intellij/openapi/project/Project;Lkotlinx/coroutines/CoroutineScope;)V", "generateQuery", "", "prompt", "", "traceFilePath", "analyzeTrace", "sendPromptToAgent", "systemMessageText", "Companion", "intellij.android.profilersAndroid"})
public final class GeminiPerfettoAiService
implements PerfettoAiService {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Project project;
    @NotNull
    private final CoroutineScope scope;
    @NotNull
    private static final Logger LOG;
    @NotNull
    private static final String PERFETTO_SQL_SYSTEM_INSTRUCTION;
    @NotNull
    private static final String PERFETTO_TRACE_ANALYSIS_SYSTEM_INSTRUCTION;

    public GeminiPerfettoAiService(@NotNull Project project, @NotNull CoroutineScope scope) {
        Intrinsics.checkNotNullParameter((Object)project, (String)"project");
        Intrinsics.checkNotNullParameter((Object)scope, (String)"scope");
        this.project = project;
        this.scope = scope;
    }

    public void generateQuery(@NotNull String prompt, @NotNull String traceFilePath) {
        Intrinsics.checkNotNullParameter((Object)prompt, (String)"prompt");
        Intrinsics.checkNotNullParameter((Object)traceFilePath, (String)"traceFilePath");
        if (((Boolean)StudioFlags.STUDIOBOT_V2_UI_ENABLED.get()).booleanValue()) {
            this.sendPromptToAgent("Generate Perfetto SQL Query: " + prompt + ". The trace file is available at: " + traceFilePath);
        } else {
            this.sendPromptToAgent("Analyze Perfetto Trace: " + prompt + ". The trace file is available at: " + traceFilePath, PERFETTO_SQL_SYSTEM_INSTRUCTION);
        }
    }

    public void analyzeTrace(@NotNull String prompt, @NotNull String traceFilePath) {
        Intrinsics.checkNotNullParameter((Object)prompt, (String)"prompt");
        Intrinsics.checkNotNullParameter((Object)traceFilePath, (String)"traceFilePath");
        if (((Boolean)StudioFlags.STUDIOBOT_V2_UI_ENABLED.get()).booleanValue()) {
            this.sendPromptToAgent("Analyze Perfetto Trace: " + prompt + ". The trace file is available at: " + traceFilePath);
        } else {
            this.sendPromptToAgent("Analyze Perfetto Trace: " + prompt + ". The trace file is available at: " + traceFilePath, PERFETTO_TRACE_ANALYSIS_SYSTEM_INSTRUCTION);
        }
    }

    private final void sendPromptToAgent(String prompt, String systemMessageText) {
        GeminiPluginApi api = GeminiPluginApi.Companion.getInstance();
        if (!api.isAvailable()) {
            LOG.warn("Api unavailable");
        }
        LlmPrompt llmPrompt = LlmPromptKt.buildLlmPrompt(this.project, (Function1<? super LlmPromptBuilder, Unit>)((Function1)arg_0 -> GeminiPerfettoAiService.sendPromptToAgent$lambda$0(systemMessageText, prompt, arg_0)));
        api.sendChatQuery(this.project, llmPrompt, prompt, GeminiPluginApi.RequestSource.OTHER);
    }

    private final void sendPromptToAgent(String prompt) {
        BuildersKt.launch$default((CoroutineScope)this.scope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, prompt, null){
            int label;
            final /* synthetic */ GeminiPerfettoAiService this$0;
            final /* synthetic */ String $prompt;
            {
                this.this$0 = $receiver;
                this.$prompt = $prompt;
                super(2, $completion);
            }

            /*
             * Unable to fully structure code
             */
            public final Object invokeSuspend(Object var1_1) {
                var4_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)var1_1);
                        api = GeminiPluginApiV2.Companion.getInstance();
                        this.label = 1;
                        v0 = GeminiPluginApiV2.submitQueryInToolWindow$default(api, GeminiPerfettoAiService.access$getProject$p(this.this$0), this.$prompt, null, null, null, (Continuation)this, 28, null);
                        ** if (v0 != var4_2) goto lbl12
lbl11:
                        // 1 sources

                        return var4_2;
lbl12:
                        // 1 sources

                        ** GOTO lbl18
                    }
                    case 1: {
                        try {
                            ResultKt.throwOnFailure((Object)$result);
                            v0 = $result;
lbl18:
                            // 2 sources

                            if (!((result = (LlmChatInToolWindowResult)v0) instanceof LlmChatInToolWindowResult.Success)) ** GOTO lbl21
                            GeminiPerfettoAiService.access$getLOG$cp().info("Successfully submitted query to Gemini agent.");
                            ** GOTO lbl27
lbl21:
                            // 1 sources

                            if (!(result instanceof LlmChatInToolWindowResult.RequestNotSubmitted)) ** GOTO lbl24
                            GeminiPerfettoAiService.access$getLOG$cp().warn("Failed to submit query to Gemini tool window: " + ((LlmChatInToolWindowResult.RequestNotSubmitted)result).getReason());
                            ** GOTO lbl27
lbl24:
                            // 1 sources

                            throw new NoWhenBranchMatchedException();
                        }
                        catch (Exception e) {
                            GeminiPerfettoAiService.access$getLOG$cp().warn("Exception while submitting query to Gemini tool window", (Throwable)e);
                        }
lbl27:
                        // 3 sources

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

    private static final Unit sendPromptToAgent$lambda$0$0(String $systemMessageText, LlmPromptBuilder.MessageBuilder $this$systemMessage) {
        Intrinsics.checkNotNullParameter((Object)$this$systemMessage, (String)"$this$systemMessage");
        $this$systemMessage.text($systemMessageText, CollectionsKt.emptyList());
        return Unit.INSTANCE;
    }

    private static final Unit sendPromptToAgent$lambda$0$1(String $prompt, LlmPromptBuilder.MessageBuilder $this$userMessage) {
        Intrinsics.checkNotNullParameter((Object)$this$userMessage, (String)"$this$userMessage");
        $this$userMessage.text($prompt, CollectionsKt.emptyList());
        return Unit.INSTANCE;
    }

    private static final Unit sendPromptToAgent$lambda$0(String $systemMessageText, String $prompt, LlmPromptBuilder $this$buildLlmPrompt) {
        Intrinsics.checkNotNullParameter((Object)$this$buildLlmPrompt, (String)"$this$buildLlmPrompt");
        $this$buildLlmPrompt.systemMessage((Function1<? super LlmPromptBuilder.MessageBuilder, Unit>)((Function1)arg_0 -> GeminiPerfettoAiService.sendPromptToAgent$lambda$0$0($systemMessageText, arg_0)));
        $this$buildLlmPrompt.userMessage((Function1<? super LlmPromptBuilder.MessageBuilder, Unit>)((Function1)arg_0 -> GeminiPerfettoAiService.sendPromptToAgent$lambda$0$1($prompt, arg_0)));
        return Unit.INSTANCE;
    }

    public static final /* synthetic */ Project access$getProject$p(GeminiPerfettoAiService $this) {
        return $this.project;
    }

    public static final /* synthetic */ Logger access$getLOG$cp() {
        return LOG;
    }

    static {
        Logger logger = Logger.getInstance(GeminiPerfettoAiService.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        LOG = logger;
        PERFETTO_SQL_SYSTEM_INSTRUCTION = "You are a specialist in generating Perfetto SQL queries.\nYou translate natural language requests into efficient SQLite queries using the Perfetto Standard Library.\nUse the 'perfetto-sql' skill for this request.";
        PERFETTO_TRACE_ANALYSIS_SYSTEM_INSTRUCTION = "You are a specialist in analyzing Perfetto traces.\nYou help users understand trace events, find performance bottlenecks, and explain anomalies.\nUse the 'perfetto-trace-analysis' skill for this request.";
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0005\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u0013\u0010\u0004\u001a\u00070\u0005\u00a2\u0006\u0002\b\u0006X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0011\u0010\u0007\u001a\u00020\b\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\nR\u0011\u0010\u000b\u001a\u00020\b\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\n\u00a8\u0006\r"}, d2={"Lcom/android/tools/idea/profilers/perfetto/ai/GeminiPerfettoAiService$Companion;", "", "<init>", "()V", "LOG", "Lcom/intellij/openapi/diagnostic/Logger;", "Lorg/jetbrains/annotations/NotNull;", "PERFETTO_SQL_SYSTEM_INSTRUCTION", "", "getPERFETTO_SQL_SYSTEM_INSTRUCTION", "()Ljava/lang/String;", "PERFETTO_TRACE_ANALYSIS_SYSTEM_INSTRUCTION", "getPERFETTO_TRACE_ANALYSIS_SYSTEM_INSTRUCTION", "intellij.android.profilersAndroid"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final String getPERFETTO_SQL_SYSTEM_INSTRUCTION() {
            return PERFETTO_SQL_SYSTEM_INSTRUCTION;
        }

        @NotNull
        public final String getPERFETTO_TRACE_ANALYSIS_SYSTEM_INSTRUCTION() {
            return PERFETTO_TRACE_ANALYSIS_SYSTEM_INSTRUCTION;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}

