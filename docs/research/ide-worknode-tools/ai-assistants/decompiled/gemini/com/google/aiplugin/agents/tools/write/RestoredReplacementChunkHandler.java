/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.coroutines.flow.FlowKt
 *  kotlinx.coroutines.flow.MutableStateFlow
 *  kotlinx.coroutines.flow.StateFlow
 *  kotlinx.coroutines.flow.StateFlowKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.write;

import com.google.aiplugin.agents.Response;
import com.google.aiplugin.agents.ToolCallMetadata;
import com.google.aiplugin.agents.tools.analyze.FileModificationAnalysisResult;
import com.google.aiplugin.agents.tools.write.ReplacementChunkHandlerV1;
import com.google.aiplugin.agents.tools.write.ReplacementChunkV1Args;
import com.google.aiplugin.agents.tools.write.SingleFileEditHandlerState;
import com.google.studiobot.agentsdk.tools.CriticIssue;
import com.google.studiobot.agentsdk.utils.PathUtilsKt;
import com.intellij.openapi.project.Project;
import java.io.File;
import java.util.List;
import kotlin.Metadata;
import kotlin.coroutines.Continuation;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.MutableStateFlow;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000<\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\t\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\u0018\u00002\u00020\u0001B/\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u0012\u0006\u0010\b\u001a\u00020\t\u0012\u0006\u0010\n\u001a\u00020\u000b\u00a2\u0006\u0004\b\f\u0010\rJ\u000e\u0010\u001b\u001a\u00020\tH\u0096@\u00a2\u0006\u0002\u0010\u001cR\u0014\u0010\u0002\u001a\u00020\u0003X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000fR\u0014\u0010\u0006\u001a\u00020\u0007X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\u0011R\u0011\u0010\n\u001a\u00020\u000b\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0012\u0010\u0013R\u0014\u0010\u0014\u001a\b\u0012\u0004\u0012\u00020\u00160\u0015X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010\u0017\u001a\b\u0012\u0004\u0012\u00020\u00160\u0018X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0019\u0010\u001a\u00a8\u0006\u001d"}, d2={"Lcom/google/aiplugin/agents/tools/write/RestoredReplacementChunkHandler;", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkHandlerV1;", "toolName", "", "project", "Lcom/intellij/openapi/project/Project;", "args", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkV1Args;", "response", "Lcom/google/aiplugin/agents/Response;", "metadata", "Lcom/google/aiplugin/agents/ToolCallMetadata;", "<init>", "(Ljava/lang/String;Lcom/intellij/openapi/project/Project;Lcom/google/aiplugin/agents/tools/write/ReplacementChunkV1Args;Lcom/google/aiplugin/agents/Response;Lcom/google/aiplugin/agents/ToolCallMetadata;)V", "getToolName", "()Ljava/lang/String;", "getArgs", "()Lcom/google/aiplugin/agents/tools/write/ReplacementChunkV1Args;", "getMetadata", "()Lcom/google/aiplugin/agents/ToolCallMetadata;", "_state", "Lkotlinx/coroutines/flow/MutableStateFlow;", "Lcom/google/aiplugin/agents/tools/write/SingleFileEditHandlerState;", "state", "Lkotlinx/coroutines/flow/StateFlow;", "getState", "()Lkotlinx/coroutines/flow/StateFlow;", "handle", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.agents.agents-core"})
public final class RestoredReplacementChunkHandler
implements ReplacementChunkHandlerV1 {
    @NotNull
    private final String toolName;
    @NotNull
    private final ReplacementChunkV1Args args;
    @NotNull
    private final ToolCallMetadata metadata;
    @NotNull
    private final MutableStateFlow<SingleFileEditHandlerState> _state;
    @NotNull
    private final StateFlow<SingleFileEditHandlerState> state;

    public RestoredReplacementChunkHandler(@NotNull String toolName, @NotNull Project project2, @NotNull ReplacementChunkV1Args args, @NotNull Response response2, @NotNull ToolCallMetadata metadata) {
        Intrinsics.checkNotNullParameter((Object)toolName, (String)"toolName");
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Intrinsics.checkNotNullParameter((Object)response2, (String)"response");
        Intrinsics.checkNotNullParameter((Object)metadata, (String)"metadata");
        this.toolName = toolName;
        this.args = args;
        this.metadata = metadata;
        this._state = StateFlowKt.MutableStateFlow((Object)SingleFileEditHandlerState.Initializing.INSTANCE);
        this.state = FlowKt.asStateFlow(this._state);
        boolean applied = response2.getExecutionStatus() == Response.ToolExecutionStatus.OK;
        boolean rejected = response2.getExecutionStatus() == Response.ToolExecutionStatus.ERR_USER_REJECTED_PROPOSAL;
        String status2 = response2.getStatus();
        List<CriticIssue> newErrors = applied && status2 != null && status2.length() > 16 ? FileModificationAnalysisResult.Companion.getErrorsFromDescription(status2) : null;
        this._state.setValue((Object)new SingleFileEditHandlerState.Restored(new File(this.getArgs().getAbsolutePath()), this.metadata.getFileEditDiff(), applied, rejected, project2, newErrors, null, null, null, PathUtilsKt.getDisplayFileName(this.getArgs().getAbsolutePath(), project2), 448, null));
    }

    @Override
    @NotNull
    public String getToolName() {
        return this.toolName;
    }

    @Override
    @NotNull
    public ReplacementChunkV1Args getArgs() {
        return this.args;
    }

    @NotNull
    public final ToolCallMetadata getMetadata() {
        return this.metadata;
    }

    @Override
    @NotNull
    public StateFlow<SingleFileEditHandlerState> getState() {
        return this.state;
    }

    @Override
    @Nullable
    public Object handle(@NotNull Continuation<? super Response> $completion) {
        throw new IllegalStateException("RestoredReplaceTextHandler should not be invoked".toString());
    }
}

