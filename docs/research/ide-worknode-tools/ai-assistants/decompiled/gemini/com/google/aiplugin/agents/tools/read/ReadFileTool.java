/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFileSystem
 *  kotlin.Metadata
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.serialization.KSerializer
 *  org.jetbrains.annotations.NotNull
 */
package com.google.aiplugin.agents.tools.read;

import com.google.aiplugin.agents.tools.read.ReadFileArgs;
import com.google.aiplugin.agents.tools.read.ReadFilePayload;
import com.google.aiplugin.agents.tools.read.ReadFileToolHandler;
import com.google.studiobot.agentsdk.tools.Tool;
import com.google.studiobot.agentsdk.tools.ToolContext;
import com.google.studiobot.agentsdk.tools.ToolDescription;
import com.google.studiobot.agentsdk.tools.ToolHandler;
import com.google.studiobot.agentsdk.tools.ToolResult;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFileSystem;
import kotlin.Metadata;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.serialization.KSerializer;
import org.jetbrains.annotations.NotNull;

@ToolDescription(summary="Retrieves the text or image content of a file using its absolute path", description="Use this tool to read file contents when you have the file's absolute path. If you only need to read a specific range of lines, specify the startLine and endLine. Also supports reading files inside .jar files. Do not attempt to read a path that hasn't been previously mentioned.", examples={})
@ToolResult(description="Returns the file's content if the file exists")
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00006\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0007\u0018\u00002\b\u0012\u0004\u0012\u00020\u00020\u0001B\u0011\u0012\b\b\u0002\u0010\u0003\u001a\u00020\u0004\u00a2\u0006\u0004\b\u0005\u0010\u0006J\u0018\u0010\r\u001a\u00020\u000e2\u0006\u0010\u000f\u001a\u00020\u00102\u0006\u0010\u0011\u001a\u00020\u0002H\u0016J\u000e\u0010\u0012\u001a\b\u0012\u0004\u0012\u00020\u00140\u0013H\u0016R\u000e\u0010\u0003\u001a\u00020\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0007\u001a\u00020\bX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\nR\u0014\u0010\u000b\u001a\u00020\bX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\n\u00a8\u0006\u0015"}, d2={"Lcom/google/aiplugin/agents/tools/read/ReadFileTool;", "Lcom/google/studiobot/agentsdk/tools/Tool;", "Lcom/google/aiplugin/agents/tools/read/ReadFileArgs;", "localFileSystem", "Lcom/intellij/openapi/vfs/VirtualFileSystem;", "<init>", "(Lcom/intellij/openapi/vfs/VirtualFileSystem;)V", "name", "", "getName", "()Ljava/lang/String;", "serializationId", "getSerializationId", "createHandler", "Lcom/google/studiobot/agentsdk/tools/ToolHandler;", "context", "Lcom/google/studiobot/agentsdk/tools/ToolContext;", "args", "getPayloadSerializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/aiplugin/agents/tools/read/ReadFilePayload;", "aiplugin.agents.agents-core"})
public final class ReadFileTool
implements Tool<ReadFileArgs> {
    @NotNull
    private final VirtualFileSystem localFileSystem;
    @NotNull
    private final String name;
    @NotNull
    private final String serializationId;

    public ReadFileTool(@NotNull VirtualFileSystem localFileSystem) {
        Intrinsics.checkNotNullParameter((Object)localFileSystem, (String)"localFileSystem");
        this.localFileSystem = localFileSystem;
        this.name = "read_file";
        this.serializationId = "ReadFilePayload_ReadFileTool_v1";
    }

    public /* synthetic */ ReadFileTool(VirtualFileSystem virtualFileSystem, int n, DefaultConstructorMarker defaultConstructorMarker) {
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
    public ToolHandler createHandler(@NotNull ToolContext context2, @NotNull ReadFileArgs args) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        return new ReadFileToolHandler(context2, args, this.localFileSystem);
    }

    @Override
    @NotNull
    public KSerializer<ReadFilePayload> getPayloadSerializer() {
        return ReadFilePayload.Companion.serializer();
    }

    public ReadFileTool() {
        this(null, 1, null);
    }
}

