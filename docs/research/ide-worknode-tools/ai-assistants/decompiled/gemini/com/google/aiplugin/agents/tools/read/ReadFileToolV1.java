/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.JarFileSystem
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFileSystem
 *  com.intellij.util.concurrency.annotations.RequiresBackgroundThread
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.JvmStatic
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlinx.serialization.KSerializer
 *  kotlinx.serialization.Serializable
 *  kotlinx.serialization.descriptors.SerialDescriptor
 *  kotlinx.serialization.encoding.CompositeEncoder
 *  kotlinx.serialization.internal.PluginExceptionsKt
 *  kotlinx.serialization.internal.SerializationConstructorMarker
 *  org.jetbrains.annotations.Nls
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.read;

import com.android.tools.idea.studiobot.ToolFileInfo;
import com.google.aiplugin.agents.AgentsCoreBundle;
import com.google.aiplugin.agents.BasicToolIcon;
import com.google.aiplugin.agents.Response;
import com.google.aiplugin.agents.Tool;
import com.google.aiplugin.agents.ToolCallMetadata;
import com.google.aiplugin.agents.tools.ToolArgument;
import com.google.aiplugin.agents.tools.ToolContext;
import com.google.aiplugin.agents.tools.ToolDescription;
import com.google.aiplugin.agents.tools.ToolFileInfoFactory;
import com.google.aiplugin.agents.tools.ToolResult;
import com.google.aiplugin.agents.tools.read.ReadFileHandlerImpl;
import com.google.aiplugin.agents.tools.read.ReadFileToolV1;
import com.google.aiplugin.agents.tools.read.ReadFileToolV1$Args$;
import com.google.aiplugin.agents.tools.read.RestoredReadFileHandler;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.JarFileSystem;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFileSystem;
import com.intellij.util.concurrency.annotations.RequiresBackgroundThread;
import java.io.File;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.JvmStatic;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlinx.serialization.KSerializer;
import kotlinx.serialization.Serializable;
import kotlinx.serialization.descriptors.SerialDescriptor;
import kotlinx.serialization.encoding.CompositeEncoder;
import kotlinx.serialization.internal.PluginExceptionsKt;
import kotlinx.serialization.internal.SerializationConstructorMarker;
import org.jetbrains.annotations.Nls;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@ToolDescription(summary="Retrieves the text or image content of a file using its absolute path", description="Use this tool to read file contents when you have the file's absolute path. If you only need to read a specific range of lines, specify the startLine and endLine. Also supports reading files inside .jar files. Do not attempt to read a path that hasn't been previously mentioned.", examples={})
@ToolResult(description="Returns the file's content if the file exists")
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000L\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\b\u0007\u0018\u00002\b\u0012\u0004\u0012\u00020\u00020\u0001:\u0001\u001fB\u0011\u0012\b\b\u0002\u0010\u0003\u001a\u00020\u0004\u00a2\u0006\u0004\b\u0005\u0010\u0006J\u0010\u0010\u000f\u001a\u00020\b2\u0006\u0010\u0010\u001a\u00020\u0002H\u0017J\u0010\u0010\u0011\u001a\u00020\b2\u0006\u0010\u0010\u001a\u00020\u0002H\u0017J\u0018\u0010\u0012\u001a\u00020\u00132\u0006\u0010\u0014\u001a\u00020\u00152\u0006\u0010\u0010\u001a\u00020\u0002H\u0016J.\u0010\u0016\u001a\u00020\u00172\u0006\u0010\u0018\u001a\u00020\u00192\u0006\u0010\u0010\u001a\u00020\u00022\u0006\u0010\u001a\u001a\u00020\u001b2\u0006\u0010\u001c\u001a\u00020\u001dH\u0097@\u00a2\u0006\u0002\u0010\u001eR\u000e\u0010\u0003\u001a\u00020\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0007\u001a\u00020\bX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\nR\u0014\u0010\u000b\u001a\u00020\fX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000e\u00a8\u0006 "}, d2={"Lcom/google/aiplugin/agents/tools/read/ReadFileToolV1;", "Lcom/google/aiplugin/agents/Tool;", "Lcom/google/aiplugin/agents/tools/read/ReadFileToolV1$Args;", "localFileSystem", "Lcom/intellij/openapi/vfs/VirtualFileSystem;", "<init>", "(Lcom/intellij/openapi/vfs/VirtualFileSystem;)V", "name", "", "getName", "()Ljava/lang/String;", "icon", "Lcom/google/aiplugin/agents/BasicToolIcon;", "getIcon", "()Lcom/google/aiplugin/agents/BasicToolIcon;", "getRunningDisplayText", "args", "getCompletedDisplayText", "createHandler", "Lcom/google/aiplugin/agents/tools/read/ReadFileHandlerImpl;", "context", "Lcom/google/aiplugin/agents/tools/ToolContext;", "restoreHandler", "Lcom/google/aiplugin/agents/tools/read/RestoredReadFileHandler;", "project", "Lcom/intellij/openapi/project/Project;", "response", "Lcom/google/aiplugin/agents/Response;", "metadata", "Lcom/google/aiplugin/agents/ToolCallMetadata;", "(Lcom/intellij/openapi/project/Project;Lcom/google/aiplugin/agents/tools/read/ReadFileToolV1$Args;Lcom/google/aiplugin/agents/Response;Lcom/google/aiplugin/agents/ToolCallMetadata;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "Args", "aiplugin.agents.agents-core"})
@SourceDebugExtension(value={"SMAP\nReadFileToolV1.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ReadFileToolV1.kt\ncom/google/aiplugin/agents/tools/read/ReadFileToolV1\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,341:1\n1#2:342\n*E\n"})
public final class ReadFileToolV1
implements Tool<Args> {
    @NotNull
    private final VirtualFileSystem localFileSystem;
    @NotNull
    private final String name;
    @NotNull
    private final BasicToolIcon icon;

    public ReadFileToolV1(@NotNull VirtualFileSystem localFileSystem) {
        Intrinsics.checkNotNullParameter((Object)localFileSystem, (String)"localFileSystem");
        this.localFileSystem = localFileSystem;
        this.name = "read_file";
        this.icon = BasicToolIcon.READ;
    }

    public /* synthetic */ ReadFileToolV1(VirtualFileSystem virtualFileSystem, int n, DefaultConstructorMarker defaultConstructorMarker) {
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
    public BasicToolIcon getIcon() {
        return this.icon;
    }

    @Override
    @Nls
    @NotNull
    public String getRunningDisplayText(@NotNull Args args) {
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Object[] objectArray = new Object[1];
        Intrinsics.checkNotNullExpressionValue((Object)new File(args.getAbsolutePath()).getName(), (String)"getName(...)");
        return AgentsCoreBundle.message("sml.studiobot.agent.tool.readFile.running", objectArray);
    }

    @Override
    @Nls
    @NotNull
    public String getCompletedDisplayText(@NotNull Args args) {
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Object[] objectArray = new Object[1];
        Intrinsics.checkNotNullExpressionValue((Object)new File(args.getAbsolutePath()).getName(), (String)"getName(...)");
        return AgentsCoreBundle.message("sml.studiobot.agent.tool.readFile.completed", objectArray);
    }

    @NotNull
    public ReadFileHandlerImpl createHandler(@NotNull ToolContext context2, @NotNull Args args) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        return new ReadFileHandlerImpl(context2, this.localFileSystem, args, null, 8, null);
    }

    /*
     * Unable to fully structure code
     */
    @Override
    @RequiresBackgroundThread
    @Nullable
    public Object restoreHandler(@NotNull Project var1_1, @NotNull Args var2_2, @NotNull Response var3_3, @NotNull ToolCallMetadata var4_4, @NotNull Continuation<? super RestoredReadFileHandler> $completion) {
        block8: {
            if (!($completion instanceof restoreHandler.1)) ** GOTO lbl-1000
            var11_6 = $completion;
            if ((var11_6.label & -2147483648) != 0) {
                var11_6.label -= -2147483648;
            } else lbl-1000:
            // 2 sources

            {
                $continuation = new ContinuationImpl(this, $completion){
                    Object L$0;
                    Object L$1;
                    Object L$2;
                    /* synthetic */ Object result;
                    final /* synthetic */ ReadFileToolV1 this$0;
                    int label;
                    {
                        this.this$0 = this$0;
                        super($completion);
                    }

                    @Nullable
                    public final Object invokeSuspend(@NotNull Object $result) {
                        this.result = $result;
                        this.label |= Integer.MIN_VALUE;
                        return this.this$0.restoreHandler(null, null, null, null, (Continuation<? super RestoredReadFileHandler>)((Continuation)this));
                    }
                };
            }
            $result = $continuation.result;
            var12_8 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
            switch ($continuation.label) {
                case 0: {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = this.localFileSystem.findFileByPath(args.getAbsolutePath());
                    if (v0 == null) {
                        v0 = JarFileSystem.getInstance().findFileByPath(args.getAbsolutePath());
                    }
                    v1 = file = v0;
                    if (v1 == null) break;
                    it = v1;
                    $i$a$-let-ReadFileToolV1$restoreHandler$fileInfo$1 = false;
                    $continuation.L$0 = project;
                    $continuation.L$1 = args;
                    $continuation.L$2 = response;
                    $continuation.label = 1;
                    v2 = ToolFileInfoFactory.INSTANCE.fromVirtualFile(it, project, (Continuation<? super ToolFileInfo>)$continuation);
                    if (v2 == var12_8) {
                        return var12_8;
                    }
                    ** GOTO lbl34
                }
                case 1: {
                    $i$a$-let-ReadFileToolV1$restoreHandler$fileInfo$1 = false;
                    response = (Response)$continuation.L$2;
                    args = (Args)$continuation.L$1;
                    project = (Project)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v2 = $result;
lbl34:
                    // 2 sources

                    v3 = (ToolFileInfo)v2;
                    break block8;
                }
            }
            v3 = null;
        }
        fileInfo = v3;
        return new RestoredReadFileHandler(fileInfo, response.getExecutionStatus(), project, this.localFileSystem, args, null, 32, null);
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    public ReadFileToolV1() {
        this(null, 1, null);
    }

    @Serializable
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000>\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010\b\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u000b\n\u0002\u0010\u000b\n\u0002\b\u0004\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\b\u0087\b\u0018\u0000 $2\u00020\u0001:\u0002#$B%\u0012\b\b\u0001\u0010\u0002\u001a\u00020\u0003\u0012\b\b\u0003\u0010\u0004\u001a\u00020\u0005\u0012\b\b\u0003\u0010\u0006\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0007\u0010\bB5\b\u0010\u0012\u0006\u0010\t\u001a\u00020\u0005\u0012\b\u0010\u0002\u001a\u0004\u0018\u00010\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0005\u0012\b\u0010\n\u001a\u0004\u0018\u00010\u000b\u00a2\u0006\u0004\b\u0007\u0010\fJ\t\u0010\u0012\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u0013\u001a\u00020\u0005H\u00c6\u0003J\t\u0010\u0014\u001a\u00020\u0005H\u00c6\u0003J'\u0010\u0015\u001a\u00020\u00002\b\b\u0003\u0010\u0002\u001a\u00020\u00032\b\b\u0003\u0010\u0004\u001a\u00020\u00052\b\b\u0003\u0010\u0006\u001a\u00020\u0005H\u00c6\u0001J\u0014\u0010\u0016\u001a\u00020\u00172\b\u0010\u0018\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0019\u001a\u00020\u0005H\u00d6\u0081\u0004J\n\u0010\u001a\u001a\u00020\u0003H\u00d6\u0081\u0004J%\u0010\u001b\u001a\u00020\u001c2\u0006\u0010\u001d\u001a\u00020\u00002\u0006\u0010\u001e\u001a\u00020\u001f2\u0006\u0010 \u001a\u00020!H\u0001\u00a2\u0006\u0002\b\"R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000eR\u0011\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000f\u0010\u0010R\u0011\u0010\u0006\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0011\u0010\u0010\u00a8\u0006%"}, d2={"Lcom/google/aiplugin/agents/tools/read/ReadFileToolV1$Args;", "", "absolutePath", "", "startLine", "", "endLine", "<init>", "(Ljava/lang/String;II)V", "seen0", "serializationConstructorMarker", "Lkotlinx/serialization/internal/SerializationConstructorMarker;", "(ILjava/lang/String;IILkotlinx/serialization/internal/SerializationConstructorMarker;)V", "getAbsolutePath", "()Ljava/lang/String;", "getStartLine", "()I", "getEndLine", "component1", "component2", "component3", "copy", "equals", "", "other", "hashCode", "toString", "write$Self", "", "self", "output", "Lkotlinx/serialization/encoding/CompositeEncoder;", "serialDesc", "Lkotlinx/serialization/descriptors/SerialDescriptor;", "write$Self$aiplugin_agents_agents_core", "$serializer", "Companion", "aiplugin.agents.agents-core"})
    public static final class Args {
        @NotNull
        public static final Companion Companion = new Companion(null);
        @NotNull
        private final String absolutePath;
        private final int startLine;
        private final int endLine;

        public Args(@ToolArgument(description="The absolute path of the file to read") @NotNull String absolutePath, @ToolArgument(description="The first line number to read (1-based, inclusive). If not specified, content is read from the start of the file.") int startLine, @ToolArgument(description="The last line number to read (1-based, inclusive). If not specified, content is read till the end of the file.") int endLine) {
            Intrinsics.checkNotNullParameter((Object)absolutePath, (String)"absolutePath");
            this.absolutePath = absolutePath;
            this.startLine = startLine;
            this.endLine = endLine;
        }

        public /* synthetic */ Args(String string, int n, int n2, int n3, DefaultConstructorMarker defaultConstructorMarker) {
            if ((n3 & 2) != 0) {
                n = -1;
            }
            if ((n3 & 4) != 0) {
                n2 = -1;
            }
            this(string, n, n2);
        }

        @NotNull
        public final String getAbsolutePath() {
            return this.absolutePath;
        }

        public final int getStartLine() {
            return this.startLine;
        }

        public final int getEndLine() {
            return this.endLine;
        }

        @NotNull
        public final String component1() {
            return this.absolutePath;
        }

        public final int component2() {
            return this.startLine;
        }

        public final int component3() {
            return this.endLine;
        }

        @NotNull
        public final Args copy(@ToolArgument(description="The absolute path of the file to read") @NotNull String absolutePath, @ToolArgument(description="The first line number to read (1-based, inclusive). If not specified, content is read from the start of the file.") int startLine, @ToolArgument(description="The last line number to read (1-based, inclusive). If not specified, content is read till the end of the file.") int endLine) {
            Intrinsics.checkNotNullParameter((Object)absolutePath, (String)"absolutePath");
            return new Args(absolutePath, startLine, endLine);
        }

        public static /* synthetic */ Args copy$default(Args args, String string, int n, int n2, int n3, Object object) {
            if ((n3 & 1) != 0) {
                string = args.absolutePath;
            }
            if ((n3 & 2) != 0) {
                n = args.startLine;
            }
            if ((n3 & 4) != 0) {
                n2 = args.endLine;
            }
            return args.copy(string, n, n2);
        }

        @NotNull
        public String toString() {
            return "Args(absolutePath=" + this.absolutePath + ", startLine=" + this.startLine + ", endLine=" + this.endLine + ")";
        }

        public int hashCode() {
            int result2 = this.absolutePath.hashCode();
            result2 = result2 * 31 + Integer.hashCode(this.startLine);
            result2 = result2 * 31 + Integer.hashCode(this.endLine);
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof Args)) {
                return false;
            }
            Args args = (Args)other;
            if (!Intrinsics.areEqual((Object)this.absolutePath, (Object)args.absolutePath)) {
                return false;
            }
            if (this.startLine != args.startLine) {
                return false;
            }
            return this.endLine == args.endLine;
        }

        @JvmStatic
        public static final /* synthetic */ void write$Self$aiplugin_agents_agents_core(Args self, CompositeEncoder output, SerialDescriptor serialDesc) {
            output.encodeStringElement(serialDesc, 0, self.absolutePath);
            if (output.shouldEncodeElementDefault(serialDesc, 1) ? true : self.startLine != -1) {
                output.encodeIntElement(serialDesc, 1, self.startLine);
            }
            if (output.shouldEncodeElementDefault(serialDesc, 2) ? true : self.endLine != -1) {
                output.encodeIntElement(serialDesc, 2, self.endLine);
            }
        }

        public /* synthetic */ Args(int seen0, String absolutePath, int startLine, int endLine, SerializationConstructorMarker serializationConstructorMarker) {
            if (1 != (1 & seen0)) {
                PluginExceptionsKt.throwMissingFieldException((int)seen0, (int)1, (SerialDescriptor)Args$$serializer.INSTANCE.getDescriptor());
            }
            this.absolutePath = absolutePath;
            this.startLine = (seen0 & 2) == 0 ? -1 : startLine;
            this.endLine = (seen0 & 4) == 0 ? -1 : endLine;
        }

        @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a8\u0006\u0007"}, d2={"Lcom/google/aiplugin/agents/tools/read/ReadFileToolV1$Args$Companion;", "", "<init>", "()V", "serializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/aiplugin/agents/tools/read/ReadFileToolV1$Args;", "aiplugin.agents.agents-core"})
        public static final class Companion {
            private Companion() {
            }

            @NotNull
            public final KSerializer<Args> serializer() {
                return (KSerializer)Args$$serializer.INSTANCE;
            }

            public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
                this();
            }
        }
    }
}

