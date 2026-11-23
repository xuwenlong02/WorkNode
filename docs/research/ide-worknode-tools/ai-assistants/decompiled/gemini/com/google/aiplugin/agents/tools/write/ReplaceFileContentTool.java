/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFileSystem
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.serialization.KSerializer
 *  org.jetbrains.annotations.NotNull
 */
package com.google.aiplugin.agents.tools.write;

import com.google.aiplugin.agents.tools.write.ReplaceFileContentArgs;
import com.google.aiplugin.agents.tools.write.ReplacementChunkArgs;
import com.google.aiplugin.agents.tools.write.ReplacementChunkHandler;
import com.google.aiplugin.agents.tools.write.ReplacementChunkPayload;
import com.google.studiobot.agentsdk.tools.Tool;
import com.google.studiobot.agentsdk.tools.ToolCallPayload;
import com.google.studiobot.agentsdk.tools.ToolContext;
import com.google.studiobot.agentsdk.tools.ToolDescription;
import com.google.studiobot.agentsdk.tools.ToolHandler;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFileSystem;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.serialization.KSerializer;
import org.jetbrains.annotations.NotNull;

@ToolDescription(summary="Replaces specific text occurrences in a file with new text", instructions="Use this tool to make targeted changes without replacing the entire file content. Follow these rules:\n1. Before editing, use read_file to see the file's current content. Do not assume content based on templates or prior knowledge.\n2. Use this tool ONLY when you are making a SINGLE CONTIGUOUS block of edits to the same file (i.e. replacing a single contiguous block of text). If you are making edits to multiple non-adjacent lines of code in the same file, use the multi_replace_file_content tool instead.\n3. Do NOT make multiple parallel calls to this tool or the multi_replace_file_content_tool for the same file.\nDO NOT try to replace the entire existing content with the new content, this is very expensive\n4. In targetContent, specify the precise lines to edit. These lines MUST EXACTLY MATCH text in the existing file content.\n5. The replacementContent must be a complete drop-in replacement of the targetContent, with necessary modifications made.\n6. Use startLine and endLine to limit the search scope for each chunk if needed. startLine and endLine should specify a range of lines containing precisely the instances of targetContent that you wish to edit. To edit a single instance of the targetContent, the range should be such that it contains that specific instance of the targetContent and no other instances. When applicable, provide a range that matches the range viewed in a previous read_file call. If not specified, the entire file is searched for that chunk.\n7. If allowMultiple is true (default), all occurrences of targetContent within the specified range will be replaced. If false, only one occurrence is expected within the specified range. If multiple occurrences are found when allowMultiple is false, an error is returned. If you intend to replace only one specific instance when multiple similar blocks exist, use startLine/endLine to configure the correct range.\n", examples={})
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000<\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\b\u0007\u0018\u00002\b\u0012\u0004\u0012\u00020\u00020\u0001B\u0011\u0012\b\b\u0002\u0010\u0003\u001a\u00020\u0004\u00a2\u0006\u0004\b\u0005\u0010\u0006J\u0016\u0010\r\u001a\u0010\u0012\f\b\u0001\u0012\b\u0012\u0004\u0012\u00020\u00020\u000f0\u000eH\u0016J\u0018\u0010\u0010\u001a\u00020\u00112\u0006\u0010\u0012\u001a\u00020\u00132\u0006\u0010\u0014\u001a\u00020\u0002H\u0016J\f\u0010\u0015\u001a\u00020\u0016*\u00020\u0002H\u0002R\u000e\u0010\u0003\u001a\u00020\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0007\u001a\u00020\bX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\nR\u0014\u0010\u000b\u001a\u00020\bX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\n\u00a8\u0006\u0017"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplaceFileContentTool;", "Lcom/google/studiobot/agentsdk/tools/Tool;", "Lcom/google/aiplugin/agents/tools/write/ReplaceFileContentArgs;", "localFileSystem", "Lcom/intellij/openapi/vfs/VirtualFileSystem;", "<init>", "(Lcom/intellij/openapi/vfs/VirtualFileSystem;)V", "name", "", "getName", "()Ljava/lang/String;", "serializationId", "getSerializationId", "getPayloadSerializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/studiobot/agentsdk/tools/ToolCallPayload;", "createHandler", "Lcom/google/studiobot/agentsdk/tools/ToolHandler;", "context", "Lcom/google/studiobot/agentsdk/tools/ToolContext;", "args", "toReplacementChunkArgs", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkArgs;", "aiplugin.agents.agents-core"})
public final class ReplaceFileContentTool
implements Tool<ReplaceFileContentArgs> {
    @NotNull
    private final VirtualFileSystem localFileSystem;
    @NotNull
    private final String name;
    @NotNull
    private final String serializationId;

    public ReplaceFileContentTool(@NotNull VirtualFileSystem localFileSystem) {
        Intrinsics.checkNotNullParameter((Object)localFileSystem, (String)"localFileSystem");
        this.localFileSystem = localFileSystem;
        this.name = "replace_file_content";
        this.serializationId = "ReplacementChunkPayload_ReplaceFileContentTool_v1";
    }

    public /* synthetic */ ReplaceFileContentTool(VirtualFileSystem virtualFileSystem, int n, DefaultConstructorMarker defaultConstructorMarker) {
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
    @NotNull
    public String getSerializationId() {
        return this.serializationId;
    }

    @Override
    @NotNull
    public KSerializer<? extends ToolCallPayload<ReplaceFileContentArgs>> getPayloadSerializer() {
        KSerializer<ReplacementChunkPayload> kSerializer = ReplacementChunkPayload.Companion.serializer();
        Intrinsics.checkNotNull(kSerializer, (String)"null cannot be cast to non-null type kotlinx.serialization.KSerializer<out com.google.studiobot.agentsdk.tools.ToolCallPayload<com.google.aiplugin.agents.tools.write.ReplaceFileContentArgs>>");
        return kSerializer;
    }

    @Override
    @NotNull
    public ToolHandler createHandler(@NotNull ToolContext context2, @NotNull ReplaceFileContentArgs args) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        return new ReplacementChunkHandler(context2, this.toReplacementChunkArgs(args), this.localFileSystem);
    }

    private final ReplacementChunkArgs toReplacementChunkArgs(ReplaceFileContentArgs $this$toReplacementChunkArgs) {
        return new ReplacementChunkArgs($this$toReplacementChunkArgs.getAbsolutePath(), CollectionsKt.listOf((Object)$this$toReplacementChunkArgs.getReplacementChunk()));
    }

    public ReplaceFileContentTool() {
        this(null, 1, null);
    }
}

