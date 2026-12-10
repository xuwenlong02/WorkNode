/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.coroutines.flow.Flow
 *  org.jetbrains.annotations.NotNull
 */
package com.google.aiplugin.agents;

import com.android.tools.idea.studiobot.Content;
import com.android.tools.idea.studiobot.configuration.ContextSharingSettingsProvider;
import com.android.tools.idea.studiobot.prompts.Prompt;
import com.android.tools.idea.studiobot.prompts.PromptBuilder;
import com.android.tools.idea.studiobot.prompts.impl.PromptBuilderImpl;
import com.google.aiplugin.agents.AgentTool;
import com.google.aiplugin.agents.AgentToolHandler;
import com.google.aiplugin.agents.InvocationContext;
import com.google.aiplugin.agents.LlmAgent;
import com.google.aiplugin.agents.LlmAgentTool;
import com.google.aiplugin.agents.LlmAgentToolArgs;
import com.google.aiplugin.agents.tools.ToolContext;
import com.intellij.openapi.project.Project;
import java.util.Collection;
import java.util.Iterator;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.coroutines.flow.Flow;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000,\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\u0018\u00002\b\u0012\u0004\u0012\u00020\u00020\u0001B\u001f\u0012\u0006\u0010\u0003\u001a\u00020\u0004\u0012\u0006\u0010\u0005\u001a\u00020\u0004\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\u0004\b\b\u0010\tJ\u0018\u0010\r\u001a\u00020\u000e2\u0006\u0010\u000f\u001a\u00020\u00102\u0006\u0010\u0011\u001a\u00020\u0002H\u0016R\u0014\u0010\u0003\u001a\u00020\u0004X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000bR\u0014\u0010\u0005\u001a\u00020\u0004X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\u000bR\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0012"}, d2={"Lcom/google/aiplugin/agents/LlmAgentTool;", "Lcom/google/aiplugin/agents/AgentTool;", "Lcom/google/aiplugin/agents/LlmAgentToolArgs;", "name", "", "description", "agent", "Lcom/google/aiplugin/agents/LlmAgent;", "<init>", "(Ljava/lang/String;Ljava/lang/String;Lcom/google/aiplugin/agents/LlmAgent;)V", "getName", "()Ljava/lang/String;", "getDescription", "createHandler", "Lcom/google/aiplugin/agents/AgentToolHandler;", "context", "Lcom/google/aiplugin/agents/tools/ToolContext;", "args", "aiplugin.agents.agents-core"})
public final class LlmAgentTool
implements AgentTool<LlmAgentToolArgs> {
    @NotNull
    private final String name;
    @NotNull
    private final String description;
    @NotNull
    private final LlmAgent agent;

    public LlmAgentTool(@NotNull String name, @NotNull String description, @NotNull LlmAgent agent2) {
        Intrinsics.checkNotNullParameter((Object)name, (String)"name");
        Intrinsics.checkNotNullParameter((Object)description, (String)"description");
        Intrinsics.checkNotNullParameter((Object)agent2, (String)"agent");
        this.name = name;
        this.description = description;
        this.agent = agent2;
    }

    @Override
    @NotNull
    public String getName() {
        return this.name;
    }

    @Override
    @NotNull
    public String getDescription() {
        return this.description;
    }

    @Override
    @NotNull
    public AgentToolHandler createHandler(@NotNull ToolContext context2, @NotNull LlmAgentToolArgs args) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        return new AgentToolHandler(this, args){
            final /* synthetic */ LlmAgentTool this$0;
            final /* synthetic */ LlmAgentToolArgs $args;
            {
                this.this$0 = $receiver;
                this.$args = $args;
            }

            /*
             * WARNING - void declaration
             * Enabled aggressive block sorting
             */
            public Object run(InvocationContext invocationContext, Continuation<? super Flow<? extends Content>> $completion) {
                boolean usedAnyFiles$iv;
                Prompt prompt$iv;
                void project$iv;
                block10: {
                    boolean bl;
                    boolean bl2;
                    Iterable $this$any$iv$iv;
                    block13: {
                        Project project2 = invocationContext.getProject();
                        LlmAgentToolArgs llmAgentToolArgs = this.$args;
                        Object existingPrompt$iv = null;
                        boolean $i$f$buildPrompt = false;
                        PromptBuilderImpl builder$iv = new PromptBuilderImpl((Project)project$iv);
                        PromptBuilderImpl promptBuilderImpl = builder$iv;
                        PromptBuilder $this$run_u24lambda_u240 = promptBuilderImpl;
                        boolean bl3 = false;
                        $this$run_u24lambda_u240.userMessage((Function1<? super PromptBuilder.UserMessageBuilder, Unit>)((Function1)arg_0 -> createHandler.1.run$lambda$0$0(llmAgentToolArgs, arg_0)));
                        prompt$iv = promptBuilderImpl.build();
                        $this$any$iv$iv = prompt$iv.getMessages();
                        boolean $i$f$any = false;
                        if (!($this$any$iv$iv instanceof Collection) || !((Collection)$this$any$iv$iv).isEmpty()) break block13;
                        bl2 = false;
                        break block10;
                    }
                    Iterator<T> iterator = $this$any$iv$iv.iterator();
                    do {
                        block18: {
                            block17: {
                                boolean bl4;
                                block12: {
                                    boolean bl5;
                                    boolean $i$f$any;
                                    Iterable $this$any$iv$iv2;
                                    Prompt.Message it$iv;
                                    block11: {
                                        Iterator<T> iterator2;
                                        block16: {
                                            block14: {
                                                block15: {
                                                    if (!iterator.hasNext()) break block14;
                                                    T element$iv$iv = iterator.next();
                                                    it$iv = (Prompt.Message)element$iv$iv;
                                                    boolean bl6 = false;
                                                    $this$any$iv$iv2 = it$iv.getChunks();
                                                    $i$f$any = false;
                                                    if (!($this$any$iv$iv2 instanceof Collection) || !((Collection)$this$any$iv$iv2).isEmpty()) break block15;
                                                    bl5 = false;
                                                    break block11;
                                                }
                                                iterator2 = $this$any$iv$iv2.iterator();
                                                break block16;
                                            }
                                            bl2 = false;
                                            break block10;
                                        }
                                        while (iterator2.hasNext()) {
                                            T element$iv$iv = iterator2.next();
                                            Prompt.Chunk chunk$iv = (Prompt.Chunk)element$iv$iv;
                                            boolean bl7 = false;
                                            boolean bl8 = !chunk$iv.getFilesUsed().isEmpty();
                                            if (!bl8) continue;
                                            bl5 = true;
                                            break block11;
                                        }
                                        bl5 = false;
                                    }
                                    if (bl5) break block17;
                                    if (!(it$iv instanceof Prompt.ContextMessage)) break block18;
                                    $this$any$iv$iv2 = ((Prompt.ContextMessage)it$iv).getFiles();
                                    $i$f$any = false;
                                    if ($this$any$iv$iv2 instanceof Collection && ((Collection)$this$any$iv$iv2).isEmpty()) {
                                        bl4 = false;
                                    } else {
                                        for (T element$iv$iv : $this$any$iv$iv2) {
                                            Prompt.ContextFile file$iv = (Prompt.ContextFile)element$iv$iv;
                                            boolean bl9 = false;
                                            if (!(!file$iv.getAttachedByUser())) continue;
                                            bl4 = true;
                                            break block12;
                                        }
                                        bl4 = false;
                                    }
                                }
                                if (!bl4) break block18;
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
                Prompt prompt2 = prompt$iv;
                return LlmAgentTool.access$getAgent$p(this.this$0).run(invocationContext, prompt2, $completion);
            }

            private static final Unit run$lambda$0$0(LlmAgentToolArgs $args, PromptBuilder.UserMessageBuilder $this$userMessage) {
                Intrinsics.checkNotNullParameter((Object)$this$userMessage, (String)"$this$userMessage");
                PromptBuilder.MessageBuilder.text$default($this$userMessage, $args.getPrompt(), CollectionsKt.emptyList(), null, null, 12, null);
                return Unit.INSTANCE;
            }
        };
    }

    public static final /* synthetic */ LlmAgent access$getAgent$p(LlmAgentTool $this) {
        return $this.agent;
    }
}

