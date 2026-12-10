/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFileSystem
 *  com.intellij.util.concurrency.annotations.RequiresBackgroundThread
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.Nls
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.write;

import com.google.aiplugin.agents.AgentsCoreBundle;
import com.google.aiplugin.agents.Response;
import com.google.aiplugin.agents.Tool;
import com.google.aiplugin.agents.ToolCallMetadata;
import com.google.aiplugin.agents.tools.ToolContext;
import com.google.aiplugin.agents.tools.ToolDescription;
import com.google.aiplugin.agents.tools.write.ActiveReplacementChunkHandler;
import com.google.aiplugin.agents.tools.write.ReplaceFileContentV1Args;
import com.google.aiplugin.agents.tools.write.ReplacementChunkHandlerV1;
import com.google.aiplugin.agents.tools.write.ReplacementChunkV1Args;
import com.google.aiplugin.agents.tools.write.RestoredReplacementChunkHandler;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFileSystem;
import com.intellij.util.concurrency.annotations.RequiresBackgroundThread;
import java.io.File;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.Nls;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@ToolDescription(summary="Replaces specific text occurrences in a file with new text", instructions="Use this tool to make targeted changes without replacing the entire file content. Follow these rules:\n1. Before editing, use read_file to see the file's current content. Do not assume content based on templates or prior knowledge.\n2. Use this tool ONLY when you are making a SINGLE CONTIGUOUS block of edits to the same file (i.e. replacing a single contiguous block of text). If you are making edits to multiple non-adjacent lines of code in the same file, use the multi_replace_file_content tool instead.\n3. Do NOT make multiple parallel calls to this tool or the multi_replace_file_content_tool for the same file.\nDO NOT try to replace the entire existing content with the new content, this is very expensive\n4. In targetContent, specify the precise lines to edit. These lines MUST EXACTLY MATCH text in the existing file content.\n5. The replacementContent must be a complete drop-in replacement of the targetContent, with necessary modifications made.\n6. Use startLine and endLine to limit the search scope for each chunk if needed. startLine and endLine should specify a range of lines containing precisely the instances of targetContent that you wish to edit. To edit a single instance of the targetContent, the range should be such that it contains that specific instance of the targetContent and no other instances. When applicable, provide a range that matches the range viewed in a previous read_file call. If not specified, the entire file is searched for that chunk.\n7. If allowMultiple is true (default), all occurrences of targetContent within the specified range will be replaced. If false, only one occurrence is expected within the specified range. If multiple occurrences are found when allowMultiple is false, an error is returned. If you intend to replace only one specific instance when multiple similar blocks exist, use startLine/endLine to configure the correct range.\n", examples={})
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000F\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\b\u0007\u0018\u00002\b\u0012\u0004\u0012\u00020\u00020\u0001B\u0011\u0012\b\b\u0002\u0010\u0003\u001a\u00020\u0004\u00a2\u0006\u0004\b\u0005\u0010\u0006J\u0010\u0010\u000b\u001a\u00020\b2\u0006\u0010\f\u001a\u00020\u0002H\u0017J\u0010\u0010\r\u001a\u00020\b2\u0006\u0010\f\u001a\u00020\u0002H\u0017J\u0018\u0010\u000e\u001a\u00020\u000f2\u0006\u0010\u0010\u001a\u00020\u00112\u0006\u0010\f\u001a\u00020\u0002H\u0016J.\u0010\u0012\u001a\u00020\u000f2\u0006\u0010\u0013\u001a\u00020\u00142\u0006\u0010\f\u001a\u00020\u00022\u0006\u0010\u0015\u001a\u00020\u00162\u0006\u0010\u0017\u001a\u00020\u0018H\u0097@\u00a2\u0006\u0002\u0010\u0019J\f\u0010\u001a\u001a\u00020\u001b*\u00020\u0002H\u0002R\u000e\u0010\u0003\u001a\u00020\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0007\u001a\u00020\bX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\n\u00a8\u0006\u001c"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplaceFileContentToolV1;", "Lcom/google/aiplugin/agents/Tool;", "Lcom/google/aiplugin/agents/tools/write/ReplaceFileContentV1Args;", "fileSystem", "Lcom/intellij/openapi/vfs/VirtualFileSystem;", "<init>", "(Lcom/intellij/openapi/vfs/VirtualFileSystem;)V", "name", "", "getName", "()Ljava/lang/String;", "getRunningDisplayText", "args", "getCompletedDisplayText", "createHandler", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkHandlerV1;", "context", "Lcom/google/aiplugin/agents/tools/ToolContext;", "restoreHandler", "project", "Lcom/intellij/openapi/project/Project;", "response", "Lcom/google/aiplugin/agents/Response;", "metadata", "Lcom/google/aiplugin/agents/ToolCallMetadata;", "(Lcom/intellij/openapi/project/Project;Lcom/google/aiplugin/agents/tools/write/ReplaceFileContentV1Args;Lcom/google/aiplugin/agents/Response;Lcom/google/aiplugin/agents/ToolCallMetadata;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "toReplacementChunkV1Args", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkV1Args;", "aiplugin.agents.agents-core"})
public final class ReplaceFileContentToolV1
implements Tool<ReplaceFileContentV1Args> {
    @NotNull
    private final VirtualFileSystem fileSystem;
    @NotNull
    private final String name;

    public ReplaceFileContentToolV1(@NotNull VirtualFileSystem fileSystem) {
        Intrinsics.checkNotNullParameter((Object)fileSystem, (String)"fileSystem");
        this.fileSystem = fileSystem;
        this.name = "replace_file_content";
    }

    public /* synthetic */ ReplaceFileContentToolV1(VirtualFileSystem virtualFileSystem, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 1) != 0) {
            LocalFileSystem localFileSystem = LocalFileSystem.getInstance();
            Intrinsics.checkNotNullExpressionValue((Object)localFileSystem, (String)"getInstance(...)");
            virtualFileSystem = (VirtualFileSystem)localFileSystem;
        }
        this(virtualFileSystem);
    }

    @Override
    @NotNull
    public String getName() {
        return this.name;
    }

    @Override
    @Nls
    @NotNull
    public String getRunningDisplayText(@NotNull ReplaceFileContentV1Args args) {
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Object[] objectArray = new Object[1];
        Intrinsics.checkNotNullExpressionValue((Object)new File(args.getAbsolutePath()).getName(), (String)"getName(...)");
        return AgentsCoreBundle.message("sml.studiobot.agent.tool.editFile.running", objectArray);
    }

    @Override
    @Nls
    @NotNull
    public String getCompletedDisplayText(@NotNull ReplaceFileContentV1Args args) {
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Object[] objectArray = new Object[1];
        Intrinsics.checkNotNullExpressionValue((Object)new File(args.getAbsolutePath()).getName(), (String)"getName(...)");
        return AgentsCoreBundle.message("sml.studiobot.agent.tool.editFile.completed", objectArray);
    }

    @NotNull
    public ReplacementChunkHandlerV1 createHandler(@NotNull ToolContext context2, @NotNull ReplaceFileContentV1Args args) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        return new ActiveReplacementChunkHandler(this.getName(), context2, this.fileSystem, this.toReplacementChunkV1Args(args));
    }

    @Override
    @RequiresBackgroundThread
    @Nullable
    public Object restoreHandler(@NotNull Project project2, @NotNull ReplaceFileContentV1Args args, @NotNull Response response2, @NotNull ToolCallMetadata metadata, @NotNull Continuation<? super ReplacementChunkHandlerV1> $completion) {
        return new RestoredReplacementChunkHandler(this.getName(), project2, this.toReplacementChunkV1Args(args), response2, metadata);
    }

    private final ReplacementChunkV1Args toReplacementChunkV1Args(ReplaceFileContentV1Args $this$toReplacementChunkV1Args) {
        return new ReplacementChunkV1Args($this$toReplacementChunkV1Args.getAbsolutePath(), CollectionsKt.listOf((Object)$this$toReplacementChunkV1Args.getReplacementChunk()));
    }

    public ReplaceFileContentToolV1() {
        this(null, 1, null);
    }
}

