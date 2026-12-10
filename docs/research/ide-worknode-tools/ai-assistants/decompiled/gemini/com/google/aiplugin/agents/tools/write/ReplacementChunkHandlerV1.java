/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.write;

import com.google.aiplugin.agents.tools.SettableApprovalProvider;
import com.google.aiplugin.agents.tools.write.ActiveReplacementChunkHandler;
import com.google.aiplugin.agents.tools.write.ReplacementChunkV1Args;
import com.google.aiplugin.agents.tools.write.RestoredReplacementChunkHandler;
import com.google.aiplugin.agents.tools.write.SingleFileEditHandler;
import kotlin.Metadata;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001c\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\bv\u0018\u00002\u00020\u0001R\u0012\u0010\u0002\u001a\u00020\u0003X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0004\u0010\u0005\u0082\u0001\u0002\u0006\u0007\u00a8\u0006\b\u00c0\u0006\u0003"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplacementChunkHandlerV1;", "Lcom/google/aiplugin/agents/tools/write/SingleFileEditHandler;", "args", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkV1Args;", "getArgs", "()Lcom/google/aiplugin/agents/tools/write/ReplacementChunkV1Args;", "Lcom/google/aiplugin/agents/tools/write/ActiveReplacementChunkHandler;", "Lcom/google/aiplugin/agents/tools/write/RestoredReplacementChunkHandler;", "aiplugin.agents.agents-core"})
public sealed interface ReplacementChunkHandlerV1
extends SingleFileEditHandler
permits ActiveReplacementChunkHandler, RestoredReplacementChunkHandler {
    @Override
    @NotNull
    public ReplacementChunkV1Args getArgs();

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class DefaultImpls {
        @Deprecated
        @Nullable
        public static SettableApprovalProvider getApprovalProvider(@NotNull ReplacementChunkHandlerV1 $this) {
            return $this.getApprovalProvider();
        }

        @Deprecated
        @Nullable
        public static String getMessage(@NotNull ReplacementChunkHandlerV1 $this) {
            return $this.getMessage();
        }
    }
}

