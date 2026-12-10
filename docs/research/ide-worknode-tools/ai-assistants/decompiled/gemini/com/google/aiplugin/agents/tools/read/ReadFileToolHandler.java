/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.ActionsKt
 *  com.intellij.openapi.application.CoroutinesKt
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.util.TextRange
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.openapi.vfs.VirtualFileSystem
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.Ref$ObjectRef
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.ranges.RangesKt
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.read;

import com.android.tools.idea.studiobot.ToolFileInfo;
import com.android.tools.idea.studiobot.mimetype.MimeTypeUtilsKt;
import com.google.aiplugin.agents.PathUtilsKt;
import com.google.aiplugin.agents.tools.ToolFileInfoFactory;
import com.google.aiplugin.agents.tools.read.ReadFileArgs;
import com.google.aiplugin.agents.tools.read.ReadFilePayload;
import com.google.aiplugin.agents.tools.read.ReadFileToolHandler;
import com.google.studiobot.agentsdk.io.AgentDocumentTracker;
import com.google.studiobot.agentsdk.permissions.FilePermission;
import com.google.studiobot.agentsdk.permissions.FilePermissionRequest;
import com.google.studiobot.agentsdk.permissions.PermissionChecker;
import com.google.studiobot.agentsdk.skills.SkillParser;
import com.google.studiobot.agentsdk.tools.ToolContext;
import com.google.studiobot.agentsdk.tools.ToolHandler;
import com.google.studiobot.agentsdk.trajectory.MutableToolCallStep;
import com.google.studiobot.agentsdk.trajectory.Trajectory;
import com.google.studiobot.datamodel.data.Blob;
import com.google.studiobot.datamodel.data.MimeType;
import com.google.studiobot.datamodel.tools.Response;
import com.google.studiobot.datamodel.tools.ToolExecutionStatus;
import com.intellij.openapi.application.ActionsKt;
import com.intellij.openapi.application.CoroutinesKt;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.util.TextRange;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.openapi.vfs.VirtualFileSystem;
import java.lang.invoke.LambdaMetafactory;
import java.util.Collection;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.Ref;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.ranges.RangesKt;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000F\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\u0018\u00002\u00020\u0001B\u001f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\u0004\b\b\u0010\tJ\u001e\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u000f2\u0006\u0010\u0010\u001a\u00020\u0011H\u0096@\u00a2\u0006\u0002\u0010\u0012J \u0010\u0013\u001a\u00020\u00142\u0006\u0010\u0015\u001a\u00020\u00162\b\b\u0002\u0010\u0017\u001a\u00020\u000bH\u0082@\u00a2\u0006\u0002\u0010\u0018R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\n\u001a\u00020\u000bX\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0019"}, d2={"Lcom/google/aiplugin/agents/tools/read/ReadFileToolHandler;", "Lcom/google/studiobot/agentsdk/tools/ToolHandler;", "context", "Lcom/google/studiobot/agentsdk/tools/ToolContext;", "args", "Lcom/google/aiplugin/agents/tools/read/ReadFileArgs;", "localFileSystem", "Lcom/intellij/openapi/vfs/VirtualFileSystem;", "<init>", "(Lcom/google/studiobot/agentsdk/tools/ToolContext;Lcom/google/aiplugin/agents/tools/read/ReadFileArgs;Lcom/intellij/openapi/vfs/VirtualFileSystem;)V", "isSkillFile", "", "run", "", "step", "Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;", "trajectory", "Lcom/google/studiobot/agentsdk/trajectory/Trajectory;", "(Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;Lcom/google/studiobot/agentsdk/trajectory/Trajectory;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "readTextFile", "Lcom/google/studiobot/datamodel/tools/Response;", "virtualFile", "Lcom/intellij/openapi/vfs/VirtualFile;", "forceFullRead", "(Lcom/intellij/openapi/vfs/VirtualFile;ZLkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.agents.agents-core"})
@SourceDebugExtension(value={"SMAP\nReadFileTool.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ReadFileTool.kt\ncom/google/aiplugin/agents/tools/read/ReadFileToolHandler\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 3 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,240:1\n1#2:241\n1807#3,3:242\n*S KotlinDebug\n*F\n+ 1 ReadFileTool.kt\ncom/google/aiplugin/agents/tools/read/ReadFileToolHandler\n*L\n188#1:242,3\n*E\n"})
public final class ReadFileToolHandler
implements ToolHandler {
    @NotNull
    private final ToolContext context;
    @NotNull
    private final ReadFileArgs args;
    @NotNull
    private final VirtualFileSystem localFileSystem;
    private final boolean isSkillFile;

    public ReadFileToolHandler(@NotNull ToolContext context2, @NotNull ReadFileArgs args, @NotNull VirtualFileSystem localFileSystem) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Intrinsics.checkNotNullParameter((Object)localFileSystem, (String)"localFileSystem");
        this.context = context2;
        this.args = args;
        this.localFileSystem = localFileSystem;
        this.isSkillFile = StringsKt.endsWith$default((String)this.args.getAbsolutePath(), (String)"SKILL.md", (boolean)false, (int)2, null);
    }

    /*
     * Unable to fully structure code
     */
    @Override
    @Nullable
    public Object run(@NotNull MutableToolCallStep var1_1, @NotNull Trajectory var2_2, @NotNull Continuation<? super Unit> $completion) {
        block26: {
            block27: {
                block25: {
                    if (!($completion instanceof run.1)) ** GOTO lbl-1000
                    var20_4 = $completion;
                    if ((var20_4.label & -2147483648) != 0) {
                        var20_4.label -= -2147483648;
                    } else lbl-1000:
                    // 2 sources

                    {
                        $continuation = new ContinuationImpl(this, $completion){
                            Object L$0;
                            Object L$1;
                            Object L$2;
                            /* synthetic */ Object result;
                            final /* synthetic */ ReadFileToolHandler this$0;
                            int label;
                            {
                                this.this$0 = this$0;
                                super($completion);
                            }

                            @Nullable
                            public final Object invokeSuspend(@NotNull Object $result) {
                                this.result = $result;
                                this.label |= Integer.MIN_VALUE;
                                return this.this$0.run(null, null, (Continuation<? super Unit>)((Continuation)this));
                            }
                        };
                    }
                    $result = $continuation.result;
                    var21_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                    switch ($continuation.label) {
                        case 0: {
                            ResultKt.throwOnFailure((Object)$result);
                            step.updatePayload(new ReadFilePayload(this.args, null, null, null, 14, null));
                            virtualFile = PathUtilsKt.findVirtualFile(this.args.getAbsolutePath(), this.localFileSystem, true);
                            if (virtualFile == null) {
                                step.setResponse(Response.Companion.error("File not found", ToolExecutionStatus.ERR_FILE_NOT_FOUND));
                                return Unit.INSTANCE;
                            }
                            if (virtualFile.isDirectory()) {
                                step.setResponse(Response.Companion.error("Given path is a directory, not a file", ToolExecutionStatus.ERR_FILE_NOT_FOUND));
                                return Unit.INSTANCE;
                            }
                            request = new FilePermissionRequest(new PermissionChecker.Context(this.context.getProject(), this.context.getPermissionChecker(), null, 4, null), this.args.getAbsolutePath(), null, FilePermission.FileOperation.READ, null, virtualFile, 20, null);
                            $continuation.L$0 = step;
                            $continuation.L$1 = virtualFile;
                            $continuation.label = 1;
                            v0 = this.context.isPermissionApproved(step, request, (Continuation<? super Boolean>)$continuation);
                            if (v0 == var21_6) {
                                return var21_6;
                            }
                            ** GOTO lbl33
                        }
                        case 1: {
                            virtualFile = (VirtualFile)$continuation.L$1;
                            step = (MutableToolCallStep)$continuation.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            v0 = $result;
lbl33:
                            // 2 sources

                            if (!((Boolean)v0).booleanValue()) {
                                return Unit.INSTANCE;
                            }
                            $continuation.L$0 = step;
                            $continuation.L$1 = virtualFile;
                            $continuation.label = 2;
                            v1 = ToolFileInfoFactory.INSTANCE.fromVirtualFile(virtualFile, this.context.getProject(), (Continuation<? super ToolFileInfo>)$continuation);
                            if (v1 == var21_6) {
                                return var21_6;
                            }
                            ** GOTO lbl47
                        }
                        case 2: {
                            virtualFile = (VirtualFile)$continuation.L$1;
                            step = (MutableToolCallStep)$continuation.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            v1 = $result;
lbl47:
                            // 2 sources

                            fileInfo = (ToolFileInfo)v1;
                            step.updatePayload(new ReadFilePayload(this.args, null, fileInfo.getDisplayName(), null, 10, null));
                            blob = null;
                            displayName = new Ref.ObjectRef();
                            displayName.element = fileInfo.getDisplayName();
                            v2 = MimeTypeUtilsKt.forVirtualFile(com.android.tools.idea.studiobot.MimeType.Companion, this.context.getProject(), virtualFile);
                            if (v2 == null) {
                                v2 = com.android.tools.idea.studiobot.MimeType.Companion.getUNKNOWN-i_3W7CY();
                            }
                            mimeType = v2;
                            if (!MimeTypeUtilsKt.isText-qru2Y28(mimeType) && !MimeTypeUtilsKt.isXml-qru2Y28(mimeType)) break;
                            $continuation.L$0 = step;
                            $continuation.L$1 = displayName;
                            $continuation.label = 3;
                            v3 = this.readTextFile(virtualFile, this.isSkillFile, (Continuation<? super Response>)$continuation);
                            if (v3 == var21_6) {
                                return var21_6;
                            }
                            ** GOTO lbl71
                        }
                        case 3: {
                            displayName = (Ref.ObjectRef)$continuation.L$1;
                            blob = null;
                            step = (MutableToolCallStep)$continuation.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            v3 = $result;
lbl71:
                            // 2 sources

                            var11_13 = v3;
                            response = (Response)var11_13;
                            $i$a$-also-ReadFileToolHandler$run$response$1 = false;
                            if (!this.isSkillFile || response.getExecutionStatus().isError()) ** GOTO lbl91
                            v4 = displayName;
                            v5 = response.getMessage();
                            if (v5 == null) ** GOTO lbl88
                            var14_19 = v5;
                            var15_20 = SkillParser.INSTANCE;
                            p0 = var14_19;
                            var17_23 = v4;
                            $i$a$-let-ReadFileToolHandler$run$response$1$1 = false;
                            v6 = var15_20.extractSkillName(p0);
                            v4 = var17_23;
                            v5 = v6;
                            if (v6 != null) ** GOTO lbl89
lbl88:
                            // 2 sources

                            v5 = (String)displayName.element;
lbl89:
                            // 2 sources

                            v4.element = v5;
lbl91:
                            // 2 sources

                            v7 = (Response)var11_13;
                            break block26;
                        }
                    }
                    $this$any$iv = this.context.getModelConfig().getSupportedBlobTypes();
                    $i$f$any = false;
                    if ($this$any$iv instanceof Collection && ((Collection)$this$any$iv).isEmpty()) {
                        v8 = false;
                    } else {
                        for (T element$iv : $this$any$iv) {
                            it = ((MimeType)element$iv).unbox-impl();
                            $i$a$-any-ReadFileToolHandler$run$response$2 = false;
                            if (!Intrinsics.areEqual((Object)it, (Object)mimeType)) continue;
                            v8 = true;
                            break block25;
                        }
                        v8 = false;
                    }
                }
                if (!v8) break block27;
                var12_16 = virtualFile.contentsToByteArray();
                Intrinsics.checkNotNullExpressionValue((Object)var12_16, (String)"contentsToByteArray(...)");
                bytes = var12_16;
                $continuation.L$0 = step;
                $continuation.L$1 = displayName;
                $continuation.L$2 = bytes;
                $continuation.label = 4;
                v9 = this.context.getBlobFactory().createBlob(bytes, mimeType, (Continuation<? super Blob>)$continuation);
                if (v9 == var21_6) {
                    return var21_6;
                }
                ** GOTO lbl124
                {
                    case 4: {
                        bytes = (byte[])$continuation.L$2;
                        displayName = (Ref.ObjectRef)$continuation.L$1;
                        step = (MutableToolCallStep)$continuation.L$0;
                        ResultKt.throwOnFailure((Object)$result);
                        v9 = $result;
lbl124:
                        // 2 sources

                        blob = (Blob)v9;
                        v7 = Response.Companion.success("Read " + bytes.length + " bytes successfully.", CollectionsKt.listOfNotNull((Object)blob), ToolExecutionStatus.OK);
                        break block26;
                    }
                }
            }
            v7 = Response.Companion.success$default(Response.Companion, "Could not serialize " + virtualFile.getPath() + " of mime type " + mimeType, null, 2, null);
        }
        response = v7;
        step.updatePayload(new ReadFilePayload(this.args, null, (String)displayName.element, blob, 2, null));
        step.setResponse(response);
        return Unit.INSTANCE;
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    private final Object readTextFile(VirtualFile var1_1, boolean var2_2, Continuation<? super Response> $completion) {
        if (!($completion instanceof readTextFile.1)) ** GOTO lbl-1000
        var12_4 = $completion;
        if ((var12_4.label & -2147483648) != 0) {
            var12_4.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                boolean Z$0;
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ ReadFileToolHandler this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return ReadFileToolHandler.access$readTextFile(this.this$0, null, false, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var13_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.Z$0 = forceFullRead;
                $continuation.label = 1;
                v0 = CoroutinesKt.readAction((Function0)(Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, readTextFile$lambda$0(com.intellij.openapi.vfs.VirtualFile ), ()Lcom/intellij/openapi/editor/Document;)((VirtualFile)virtualFile), (Continuation)$continuation);
                if (v0 == var13_6) {
                    return var13_6;
                }
                ** GOTO lbl22
            }
            case 1: {
                forceFullRead = $continuation.Z$0;
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl22:
                // 2 sources

                if ((document = (Document)v0) == null) {
                    return Response.Companion.error("Could not get document", ToolExecutionStatus.ERR_FILE_NOT_FOUND);
                }
                if (!FileDocumentManager.getInstance().isDocumentUnsaved(document)) {
                    ActionsKt.invokeAndWaitIfNeeded$default(null, (Function0)(Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, readTextFile$lambda$1(com.intellij.openapi.editor.Document ), ()Lkotlin/Unit;)((Document)document), (int)1, null);
                }
                $continuation.L$0 = document;
                $continuation.Z$0 = forceFullRead;
                $continuation.label = 2;
                v1 = CoroutinesKt.readAction((Function0)(Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, readTextFile$lambda$2(com.intellij.openapi.editor.Document ), ()Ljava/lang/String;)((Document)document), (Continuation)$continuation);
                if (v1 == var13_6) {
                    return var13_6;
                }
                ** GOTO lbl39
            }
            case 2: {
                forceFullRead = $continuation.Z$0;
                document = (Document)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v1 = $result;
lbl39:
                // 2 sources

                Intrinsics.checkNotNullExpressionValue((Object)v1, (String)"readAction(...)");
                fullText = (String)v1;
                this.context.getDocumentTracker().setChecksum(this.args.getAbsolutePath(), AgentDocumentTracker.Companion.calculateChecksum(fullText));
                if (!forceFullRead && (this.args.getStartLine() != -1 || this.args.getEndLine() != -1)) ** GOTO lbl45
                v2 = fullText;
                ** GOTO lbl62
lbl45:
                // 1 sources

                totalLines = document.getLineCount();
                startLine = RangesKt.coerceAtLeast((int)this.args.getStartLine(), (int)1);
                v3 = endLine = this.args.getEndLine() == -1 || this.args.getEndLine() > totalLines ? totalLines : this.args.getEndLine();
                if (startLine > endLine) {
                    return Response.Companion.error("Line range specified is invalid", ToolExecutionStatus.ERR_INVALID_LINE_RANGE);
                }
                $continuation.L$0 = null;
                $continuation.label = 3;
                v4 = CoroutinesKt.readAction((Function0)(Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, readTextFile$lambda$3(com.intellij.openapi.editor.Document int int ), ()Ljava/lang/String;)((Document)document, (int)startLine, (int)endLine), (Continuation)$continuation);
                if (v4 == var13_6) {
                    return var13_6;
                }
                ** GOTO lbl59
            }
            case 3: {
                ResultKt.throwOnFailure((Object)$result);
                v4 = $result;
lbl59:
                // 2 sources

                var7_12 = v4;
                Intrinsics.checkNotNull((Object)var7_12);
                v2 = (String)var7_12;
lbl62:
                // 2 sources

                text = v2;
                return Response.Companion.success$default(Response.Companion, text, null, 2, null);
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    static /* synthetic */ Object readTextFile$default(ReadFileToolHandler readFileToolHandler, VirtualFile virtualFile2, boolean bl, Continuation continuation, int n, Object object) {
        if ((n & 2) != 0) {
            bl = false;
        }
        return readFileToolHandler.readTextFile(virtualFile2, bl, (Continuation<? super Response>)continuation);
    }

    private static final Document readTextFile$lambda$0(VirtualFile $virtualFile) {
        return FileDocumentManager.getInstance().getDocument($virtualFile);
    }

    private static final Unit readTextFile$lambda$1(Document $document) {
        FileDocumentManager.getInstance().reloadFromDisk($document);
        return Unit.INSTANCE;
    }

    private static final String readTextFile$lambda$2(Document $document) {
        return $document.getText();
    }

    private static final String readTextFile$lambda$3(Document $document, int $startLine, int $endLine) {
        int startOffset = $document.getLineStartOffset($startLine - 1);
        int endOffset = $document.getLineEndOffset($endLine - 1);
        return $document.getText(new TextRange(startOffset, endOffset));
    }

    public static final /* synthetic */ Object access$readTextFile(ReadFileToolHandler $this, VirtualFile virtualFile2, boolean forceFullRead, Continuation $completion) {
        return $this.readTextFile(virtualFile2, forceFullRead, (Continuation<? super Response>)$completion);
    }
}

