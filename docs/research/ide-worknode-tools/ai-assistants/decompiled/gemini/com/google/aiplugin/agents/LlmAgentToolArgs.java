/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents;

import com.google.aiplugin.agents.tools.ToolArgument;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\"\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0007\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0002\b\u0086\b\u0018\u00002\u00020\u0001B\u0011\u0012\b\b\u0001\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\t\u0010\b\u001a\u00020\u0003H\u00c6\u0003J\u0013\u0010\t\u001a\u00020\u00002\b\b\u0003\u0010\u0002\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\n\u001a\u00020\u000b2\b\u0010\f\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\r\u001a\u00020\u000eH\u00d6\u0081\u0004J\n\u0010\u000f\u001a\u00020\u0003H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007\u00a8\u0006\u0010"}, d2={"Lcom/google/aiplugin/agents/LlmAgentToolArgs;", "", "prompt", "", "<init>", "(Ljava/lang/String;)V", "getPrompt", "()Ljava/lang/String;", "component1", "copy", "equals", "", "other", "hashCode", "", "toString", "aiplugin.agents.agents-core"})
public final class LlmAgentToolArgs {
    @NotNull
    private final String prompt;

    public LlmAgentToolArgs(@ToolArgument(description="The prompt to send to the sub-agent.") @NotNull String prompt2) {
        Intrinsics.checkNotNullParameter((Object)prompt2, (String)"prompt");
        this.prompt = prompt2;
    }

    @NotNull
    public final String getPrompt() {
        return this.prompt;
    }

    @NotNull
    public final String component1() {
        return this.prompt;
    }

    @NotNull
    public final LlmAgentToolArgs copy(@ToolArgument(description="The prompt to send to the sub-agent.") @NotNull String prompt2) {
        Intrinsics.checkNotNullParameter((Object)prompt2, (String)"prompt");
        return new LlmAgentToolArgs(prompt2);
    }

    public static /* synthetic */ LlmAgentToolArgs copy$default(LlmAgentToolArgs llmAgentToolArgs, String string, int n, Object object) {
        if ((n & 1) != 0) {
            string = llmAgentToolArgs.prompt;
        }
        return llmAgentToolArgs.copy(string);
    }

    @NotNull
    public String toString() {
        return "LlmAgentToolArgs(prompt=" + this.prompt + ")";
    }

    public int hashCode() {
        return this.prompt.hashCode();
    }

    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof LlmAgentToolArgs)) {
            return false;
        }
        LlmAgentToolArgs llmAgentToolArgs = (LlmAgentToolArgs)other;
        return Intrinsics.areEqual((Object)this.prompt, (Object)llmAgentToolArgs.prompt);
    }
}

