/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.jvm.functions.Function0
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.read;

import com.google.aiplugin.agents.ToolHandlerWithApproval;
import com.google.aiplugin.agents.tools.SettableApprovalProvider;
import com.google.aiplugin.agents.tools.read.ReadFileHandlerImpl;
import com.google.aiplugin.agents.tools.read.ReadFileToolV1;
import com.google.aiplugin.agents.tools.read.RestoredReadFileHandler;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0010\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\bv\u0018\u00002\u00020\u0001R\u0012\u0010\u0002\u001a\u00020\u0003X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0004\u0010\u0005R\u0018\u0010\u0006\u001a\b\u0012\u0004\u0012\u00020\b0\u0007X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\t\u0010\nR\u0014\u0010\u000b\u001a\u0004\u0018\u00010\fX\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\r\u0010\u000e\u0082\u0001\u0002\u000f\u0010\u00a8\u0006\u0011\u00c0\u0006\u0003"}, d2={"Lcom/google/aiplugin/agents/tools/read/ReadFileToolHandlerV1;", "Lcom/google/aiplugin/agents/ToolHandlerWithApproval;", "args", "Lcom/google/aiplugin/agents/tools/read/ReadFileToolV1$Args;", "getArgs", "()Lcom/google/aiplugin/agents/tools/read/ReadFileToolV1$Args;", "onFileClick", "Lkotlin/Function0;", "", "getOnFileClick", "()Lkotlin/jvm/functions/Function0;", "approvalProvider", "Lcom/google/aiplugin/agents/tools/SettableApprovalProvider;", "getApprovalProvider", "()Lcom/google/aiplugin/agents/tools/SettableApprovalProvider;", "Lcom/google/aiplugin/agents/tools/read/ReadFileHandlerImpl;", "Lcom/google/aiplugin/agents/tools/read/RestoredReadFileHandler;", "aiplugin.agents.agents-core"})
public sealed interface ReadFileToolHandlerV1
extends ToolHandlerWithApproval
permits ReadFileHandlerImpl, RestoredReadFileHandler {
    @NotNull
    public ReadFileToolV1.Args getArgs();

    @NotNull
    public Function0<Unit> getOnFileClick();

    @Override
    @Nullable
    public SettableApprovalProvider getApprovalProvider();

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class DefaultImpls {
        @Deprecated
        @Nullable
        public static String getMessage(@NotNull ReadFileToolHandlerV1 $this) {
            return $this.getMessage();
        }
    }
}

