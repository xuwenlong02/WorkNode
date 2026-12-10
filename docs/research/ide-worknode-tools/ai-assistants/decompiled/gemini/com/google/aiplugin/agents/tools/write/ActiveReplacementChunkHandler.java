/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.history.LocalHistory
 *  com.intellij.openapi.application.ActionsKt
 *  com.intellij.openapi.command.WriteCommandAction
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.roots.ProjectFileIndex
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.vfs.ReadonlyStatusHandler
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.openapi.vfs.VirtualFileSystem
 *  com.intellij.psi.PsiFile
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlinx.coroutines.flow.FlowKt
 *  kotlinx.coroutines.flow.MutableStateFlow
 *  kotlinx.coroutines.flow.StateFlow
 *  kotlinx.coroutines.flow.StateFlowKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.write;

import com.android.studio.ml.bot.StudioBotFlags;
import com.android.studio.ml.metrics.AiCodeEditingActionListener;
import com.android.tools.idea.studiobot.DiffInfo;
import com.android.tools.idea.studiobot.FileChange;
import com.android.tools.idea.studiobot.LegacyDiffInfoKt;
import com.android.tools.idea.studiobot.ToolFileInfo;
import com.google.aiplugin.agents.AgentsCoreBundle;
import com.google.aiplugin.agents.PathUtilsKt;
import com.google.aiplugin.agents.Response;
import com.google.aiplugin.agents.ResponseUtilsKt;
import com.google.aiplugin.agents.ToolKt;
import com.google.aiplugin.agents.localhistory.GeminiActivityPresentationProviderKt;
import com.google.aiplugin.agents.planning.PlanningModeManager;
import com.google.aiplugin.agents.tools.SettableApprovalProvider;
import com.google.aiplugin.agents.tools.ToolContext;
import com.google.aiplugin.agents.tools.ToolFileInfoFactory;
import com.google.aiplugin.agents.tools.UserApprovalProvider;
import com.google.aiplugin.agents.tools.analyze.FileAnalysisResult;
import com.google.aiplugin.agents.tools.analyze.FileCritic;
import com.google.aiplugin.agents.tools.analyze.FileModificationAnalysisResult;
import com.google.aiplugin.agents.tools.analyze.Warning;
import com.google.aiplugin.agents.tools.write.ActiveReplacementChunkHandler;
import com.google.aiplugin.agents.tools.write.ApplyReplacementsConfig;
import com.google.aiplugin.agents.tools.write.ReplacementChunk;
import com.google.aiplugin.agents.tools.write.ReplacementChunkHandlerV1;
import com.google.aiplugin.agents.tools.write.ReplacementChunkProcessor;
import com.google.aiplugin.agents.tools.write.ReplacementChunkV1Args;
import com.google.aiplugin.agents.tools.write.ReplacementChunkV1Spec;
import com.google.aiplugin.agents.tools.write.ReplacementResult;
import com.google.aiplugin.agents.tools.write.SingleFileEditHandlerState;
import com.google.studiobot.agentsdk.conversations.planning.Artifact;
import com.google.studiobot.agentsdk.conversations.planning.ArtifactDirectory;
import com.google.studiobot.agentsdk.io.AgentDocumentTracker;
import com.google.studiobot.agentsdk.permissions.AiExcludeService;
import com.google.studiobot.agentsdk.permissions.FilePermission;
import com.google.studiobot.agentsdk.permissions.FilePermissionRequest;
import com.google.studiobot.agentsdk.permissions.PermissionChecker;
import com.intellij.history.LocalHistory;
import com.intellij.openapi.application.ActionsKt;
import com.intellij.openapi.command.WriteCommandAction;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.roots.ProjectFileIndex;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.vfs.ReadonlyStatusHandler;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.openapi.vfs.VirtualFileSystem;
import com.intellij.psi.PsiFile;
import java.io.File;
import java.io.IOException;
import java.lang.invoke.LambdaMetafactory;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.concurrent.CancellationException;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.MutableStateFlow;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000F\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\u0018\u00002\u00020\u0001B'\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u0012\u0006\u0010\b\u001a\u00020\t\u00a2\u0006\u0004\b\n\u0010\u000bJ\u000e\u0010\u001b\u001a\u00020\u001cH\u0096@\u00a2\u0006\u0002\u0010\u001dJ\u000e\u0010\u001e\u001a\u00020\u001cH\u0082@\u00a2\u0006\u0002\u0010\u001dR\u0014\u0010\u0002\u001a\u00020\u0003X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\rR\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\b\u001a\u00020\tX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000fR\u0014\u0010\u0010\u001a\b\u0012\u0004\u0012\u00020\u00120\u0011X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0016\u0010\u0013\u001a\u0004\u0018\u00010\u00148VX\u0096\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0015\u0010\u0016R\u001a\u0010\u0017\u001a\b\u0012\u0004\u0012\u00020\u00120\u0018X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0019\u0010\u001a\u00a8\u0006\u001f"}, d2={"Lcom/google/aiplugin/agents/tools/write/ActiveReplacementChunkHandler;", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkHandlerV1;", "toolName", "", "context", "Lcom/google/aiplugin/agents/tools/ToolContext;", "fileSystem", "Lcom/intellij/openapi/vfs/VirtualFileSystem;", "args", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkV1Args;", "<init>", "(Ljava/lang/String;Lcom/google/aiplugin/agents/tools/ToolContext;Lcom/intellij/openapi/vfs/VirtualFileSystem;Lcom/google/aiplugin/agents/tools/write/ReplacementChunkV1Args;)V", "getToolName", "()Ljava/lang/String;", "getArgs", "()Lcom/google/aiplugin/agents/tools/write/ReplacementChunkV1Args;", "_state", "Lkotlinx/coroutines/flow/MutableStateFlow;", "Lcom/google/aiplugin/agents/tools/write/SingleFileEditHandlerState;", "approvalProvider", "Lcom/google/aiplugin/agents/tools/SettableApprovalProvider;", "getApprovalProvider", "()Lcom/google/aiplugin/agents/tools/SettableApprovalProvider;", "state", "Lkotlinx/coroutines/flow/StateFlow;", "getState", "()Lkotlinx/coroutines/flow/StateFlow;", "handle", "Lcom/google/aiplugin/agents/Response;", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "doHandle", "aiplugin.agents.agents-core"})
@SourceDebugExtension(value={"SMAP\nReplacementChunkHandlerV1.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ReplacementChunkHandlerV1.kt\ncom/google/aiplugin/agents/tools/write/ActiveReplacementChunkHandler\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n+ 4 GeminiActivityPresentationProvider.kt\ncom/google/aiplugin/agents/localhistory/GeminiActivityPresentationProviderKt\n*L\n1#1,444:1\n1586#2:445\n1661#2,3:446\n777#2:463\n873#2,2:464\n1586#2:466\n1661#2,3:467\n23#3:449\n74#4,13:450\n*S KotlinDebug\n*F\n+ 1 ReplacementChunkHandlerV1.kt\ncom/google/aiplugin/agents/tools/write/ActiveReplacementChunkHandler\n*L\n241#1:445\n241#1:446,3\n363#1:463\n363#1:464,2\n363#1:466\n363#1:467,3\n257#1:449\n333#1:450,13\n*E\n"})
public final class ActiveReplacementChunkHandler
implements ReplacementChunkHandlerV1 {
    @NotNull
    private final String toolName;
    @NotNull
    private final ToolContext context;
    @NotNull
    private final VirtualFileSystem fileSystem;
    @NotNull
    private final ReplacementChunkV1Args args;
    @NotNull
    private final MutableStateFlow<SingleFileEditHandlerState> _state;
    @NotNull
    private final StateFlow<SingleFileEditHandlerState> state;

    public ActiveReplacementChunkHandler(@NotNull String toolName, @NotNull ToolContext context2, @NotNull VirtualFileSystem fileSystem, @NotNull ReplacementChunkV1Args args) {
        Intrinsics.checkNotNullParameter((Object)toolName, (String)"toolName");
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)fileSystem, (String)"fileSystem");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        this.toolName = toolName;
        this.context = context2;
        this.fileSystem = fileSystem;
        this.args = args;
        this._state = StateFlowKt.MutableStateFlow((Object)SingleFileEditHandlerState.Initializing.INSTANCE);
        this.state = FlowKt.asStateFlow(this._state);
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

    @Override
    @Nullable
    public SettableApprovalProvider getApprovalProvider() {
        UserApprovalProvider userApprovalProvider = this.context.getUserApprovalProvider();
        return userApprovalProvider instanceof SettableApprovalProvider ? (SettableApprovalProvider)userApprovalProvider : null;
    }

    @Override
    @NotNull
    public StateFlow<SingleFileEditHandlerState> getState() {
        return this.state;
    }

    /*
     * Unable to fully structure code
     */
    @Override
    @Nullable
    public Object handle(@NotNull Continuation<? super Response> $completion) {
        if (!($completion instanceof handle.1)) ** GOTO lbl-1000
        var6_2 = $completion;
        if ((var6_2.label & -2147483648) != 0) {
            var6_2.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ ActiveReplacementChunkHandler this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.handle((Continuation<? super Response>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var7_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.label = 1;
                v0 = this.doHandle((Continuation<? super Response>)$continuation);
                ** if (v0 != var7_4) goto lbl18
lbl17:
                // 1 sources

                return var7_4;
lbl18:
                // 1 sources

                ** GOTO lbl24
            }
            case 1: {
                try {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl24:
                    // 2 sources

                    var2_5 = (Response)v0;
                }
                catch (CancellationException e) {
                    lastState = (SingleFileEditHandlerState)this._state.getValue();
                    if (lastState instanceof SingleFileEditHandlerState.DiffComputed && ((SingleFileEditHandlerState.DiffComputed)lastState).getApprovalStatus() instanceof UserApprovalProvider.ApprovalStatus.AskForPermission) {
                        this._state.setValue((Object)SingleFileEditHandlerState.DiffComputed.copy$default((SingleFileEditHandlerState.DiffComputed)lastState, null, null, null, null, null, false, UserApprovalProvider.ApprovalStatus.Rejected.INSTANCE, null, null, null, null, null, 4031, null));
                    }
                    throw e;
                }
                return var2_5;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Unable to fully structure code
     */
    private final Object doHandle(Continuation<? super Response> $completion) {
        block57: {
            block50: {
                block56: {
                    block55: {
                        block54: {
                            block53: {
                                block52: {
                                    block51: {
                                        block49: {
                                            if (!($completion instanceof doHandle.1)) ** GOTO lbl-1000
                                            var36_2 = $completion;
                                            if ((var36_2.label & -2147483648) != 0) {
                                                var36_2.label -= -2147483648;
                                            } else lbl-1000:
                                            // 2 sources

                                            {
                                                $continuation = new ContinuationImpl(this, $completion){
                                                    Object L$0;
                                                    Object L$1;
                                                    Object L$2;
                                                    Object L$3;
                                                    Object L$4;
                                                    Object L$5;
                                                    Object L$6;
                                                    Object L$7;
                                                    Object L$8;
                                                    Object L$9;
                                                    int I$0;
                                                    /* synthetic */ Object result;
                                                    final /* synthetic */ ActiveReplacementChunkHandler this$0;
                                                    int label;
                                                    {
                                                        this.this$0 = this$0;
                                                        super($completion);
                                                    }

                                                    @Nullable
                                                    public final Object invokeSuspend(@NotNull Object $result) {
                                                        this.result = $result;
                                                        this.label |= Integer.MIN_VALUE;
                                                        return ActiveReplacementChunkHandler.access$doHandle(this.this$0, (Continuation)this);
                                                    }
                                                };
                                            }
                                            $result = $continuation.result;
                                            var37_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                            switch ($continuation.label) {
                                                case 0: {
                                                    ResultKt.throwOnFailure((Object)$result);
                                                    project = this.context.getProject();
                                                    file = new File(this.getArgs().getAbsolutePath());
                                                    displayName = com.google.studiobot.agentsdk.utils.PathUtilsKt.getDisplayFileName(this.getArgs().getAbsolutePath(), project);
                                                    this._state.setValue((Object)new SingleFileEditHandlerState.Invoked(file, project, displayName));
                                                    try {
                                                        var6_8 = PathUtilsKt.findVirtualFile(this.getArgs().getAbsolutePath(), this.fileSystem, true);
                                                    }
                                                    catch (IOException e) {
                                                        message = "error accessing file: " + e.getMessage();
                                                        this._state.setValue((Object)new SingleFileEditHandlerState.Error(file, message, project, displayName));
                                                        return Response.Companion.error(message, Response.ToolExecutionStatus.ERR_IO_EXCEPTION);
                                                    }
                                                    virtualFile = var6_8;
                                                    if (virtualFile == null) {
                                                        this._state.setValue((Object)new SingleFileEditHandlerState.Error(file, "file not found", project, displayName));
                                                        return Response.Companion.error("file not found", Response.ToolExecutionStatus.ERR_FILE_NOT_FOUND);
                                                    }
                                                    exclusionStatus = AiExcludeService.Companion.getInstance(this.context.getProject()).getExclusionStatus(virtualFile);
                                                    if (exclusionStatus == AiExcludeService.ExclusionStatus.EXCLUDED_BY_AIEXCLUDE) {
                                                        cause = "file blocked by aiexclude";
                                                        this._state.setValue((Object)new SingleFileEditHandlerState.Error(file, cause, project, displayName));
                                                        return Response.Companion.error(cause, Response.ToolExecutionStatus.ERR_FILE_BLOCKED_BY_AI_EXCLUDE);
                                                    }
                                                    if (!StudioBotFlags.Companion.getInstance().isPermissionModelEnabled()) {
                                                        if (exclusionStatus == AiExcludeService.ExclusionStatus.EXCLUDED_BY_GITIGNORE) {
                                                            cause = "file blocked by gitignore";
                                                            this._state.setValue((Object)new SingleFileEditHandlerState.Error(file, cause, project, displayName));
                                                            return Response.Companion.error(cause, Response.ToolExecutionStatus.ERR_FILE_BLOCKED_BY_GIT_IGNORE);
                                                        }
                                                        if (exclusionStatus == AiExcludeService.ExclusionStatus.NOT_IN_PROJECT_OR_VCS) {
                                                            cause = "file not in project";
                                                            this._state.setValue((Object)new SingleFileEditHandlerState.Error(file, cause, project, displayName));
                                                            return Response.Companion.error(cause, Response.ToolExecutionStatus.ERR_FILE_NOT_IN_PROJECT);
                                                        }
                                                    }
                                                    if ((document = (Document)ActionsKt.runReadAction((Function0)(Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, doHandle$lambda$0(com.intellij.openapi.vfs.VirtualFile ), ()Lcom/intellij/openapi/editor/Document;)((VirtualFile)virtualFile))) == null) {
                                                        cause = "could not get document";
                                                        this._state.setValue((Object)new SingleFileEditHandlerState.Error(file, cause, project, displayName));
                                                        return Response.Companion.error(cause, Response.ToolExecutionStatus.ERR_FILE_NOT_FOUND);
                                                    }
                                                    tracker = this.context.getInvocationContext().getDocumentTracker();
                                                    expectedChecksum = tracker.getChecksum(this.getArgs().getAbsolutePath());
                                                    if (expectedChecksum != null) {
                                                        v0 = document.getText();
                                                        Intrinsics.checkNotNullExpressionValue((Object)v0, (String)"getText(...)");
                                                        currentChecksum = AgentDocumentTracker.Companion.calculateChecksum(v0);
                                                        if (currentChecksum != expectedChecksum) {
                                                            response = ResponseUtilsKt.fileModifiedBySomeoneElse(Response.Companion, this.getArgs().getAbsolutePath());
                                                            v1 = response.getError();
                                                            Intrinsics.checkNotNull((Object)v1);
                                                            this._state.setValue((Object)new SingleFileEditHandlerState.Error(file, v1, project, displayName));
                                                            return response;
                                                        }
                                                    }
                                                    $this$map$iv = this.getArgs().getReplacementChunks();
                                                    $i$f$map = false;
                                                    var13_24 = $this$map$iv;
                                                    destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                                                    $i$f$mapTo = false;
                                                    for (T item$iv$iv : $this$mapTo$iv$iv) {
                                                        var18_33 = (ReplacementChunkV1Spec)item$iv$iv;
                                                        var34_31 = destination$iv$iv;
                                                        $i$a$-map-ActiveReplacementChunkHandler$doHandle$replacementChunks$1 = false;
                                                        var34_31.add(new ReplacementChunk(it.getTargetContent(), it.getReplacementContent(), it.getStartLine(), it.getEndLine(), it.getAllowMultiple()));
                                                    }
                                                    replacementChunks = (List)destination$iv$iv;
                                                    v2 = document.getText();
                                                    Intrinsics.checkNotNullExpressionValue((Object)v2, (String)"getText(...)");
                                                    replacementResult = ReplacementChunkProcessor.Companion.handleReplaceFileContent(v2, replacementChunks, new ApplyReplacementsConfig(0.0f, 1, null));
                                                    hasPartialReplacementErrors = StringsKt.isBlank((CharSequence)replacementResult.getErrorMessage()) == false ? 1 : 0;
                                                    destination$iv$iv = replacementResult.getDiffInfo().getDiffString();
                                                    v3 = hasChanges = (destination$iv$iv == null || StringsKt.isBlank((CharSequence)destination$iv$iv) != false) == false;
                                                    if (hasPartialReplacementErrors != 0 && !hasChanges) {
                                                        errorMessage = "All replacements failed:\n" + replacementResult.getErrorMessage();
                                                        $i$f$thisLogger = false;
                                                        v4 = Logger.getInstance(ActiveReplacementChunkHandler.class);
                                                        Intrinsics.checkNotNullExpressionValue((Object)v4, (String)"getInstance(...)");
                                                        v4.warn(errorMessage);
                                                        this._state.setValue((Object)new SingleFileEditHandlerState.Error(file, "no occurrences found", project, displayName));
                                                        return Response.Companion.error(errorMessage, Response.ToolExecutionStatus.ERR_REPLACE_TEXT_NO_OCCURRENCES_FOUND_TO_REPLACE);
                                                    }
                                                    diff = replacementResult.getDiffInfo();
                                                    newDocumentText = replacementResult.getFinalContent();
                                                    $continuation.L$0 = project;
                                                    $continuation.L$1 = file;
                                                    $continuation.L$2 = displayName;
                                                    $continuation.L$3 = virtualFile;
                                                    $continuation.L$4 = document;
                                                    $continuation.L$5 = replacementResult;
                                                    $continuation.L$6 = diff;
                                                    $continuation.L$7 = newDocumentText;
                                                    $continuation.I$0 = hasPartialReplacementErrors;
                                                    $continuation.label = 1;
                                                    v5 = ToolFileInfoFactory.INSTANCE.fromVirtualFile(virtualFile, project, (Continuation<? super ToolFileInfo>)$continuation);
                                                    if (v5 == var37_4) {
                                                        return var37_4;
                                                    }
                                                    ** GOTO lbl114
                                                }
                                                case 1: {
                                                    hasPartialReplacementErrors = $continuation.I$0;
                                                    newDocumentText = (String)$continuation.L$7;
                                                    diff = (DiffInfo)$continuation.L$6;
                                                    replacementResult = (ReplacementResult)$continuation.L$5;
                                                    document = (Document)$continuation.L$4;
                                                    virtualFile = (VirtualFile)$continuation.L$3;
                                                    displayName = (String)$continuation.L$2;
                                                    file = (File)$continuation.L$1;
                                                    project = (Project)$continuation.L$0;
                                                    ResultKt.throwOnFailure((Object)$result);
                                                    v5 = $result;
lbl114:
                                                    // 2 sources

                                                    fileInfo = (ToolFileInfo)v5;
                                                    sessionId = this.context.getInvocationContext().getSessionId();
                                                    if (!StudioBotFlags.Companion.getInstance().isPlanningModeEnabled()) break;
                                                    $continuation.L$0 = project;
                                                    $continuation.L$1 = file;
                                                    $continuation.L$2 = displayName;
                                                    $continuation.L$3 = virtualFile;
                                                    $continuation.L$4 = document;
                                                    $continuation.L$5 = replacementResult;
                                                    $continuation.L$6 = diff;
                                                    $continuation.L$7 = newDocumentText;
                                                    $continuation.L$8 = fileInfo;
                                                    $continuation.I$0 = hasPartialReplacementErrors;
                                                    $continuation.label = 2;
                                                    v6 = ArtifactDirectory.INSTANCE.getOrCreateArtifactDirectory(project, sessionId, (Continuation<? super VirtualFile>)$continuation);
                                                    if (v6 == var37_4) {
                                                        return var37_4;
                                                    }
                                                    ** GOTO lbl145
                                                }
                                                case 2: {
                                                    hasPartialReplacementErrors = $continuation.I$0;
                                                    fileInfo = (ToolFileInfo)$continuation.L$8;
                                                    newDocumentText = (String)$continuation.L$7;
                                                    diff = (DiffInfo)$continuation.L$6;
                                                    replacementResult = (ReplacementResult)$continuation.L$5;
                                                    document = (Document)$continuation.L$4;
                                                    virtualFile = (VirtualFile)$continuation.L$3;
                                                    displayName = (String)$continuation.L$2;
                                                    file = (File)$continuation.L$1;
                                                    project = (Project)$continuation.L$0;
                                                    ResultKt.throwOnFailure((Object)$result);
                                                    v6 = $result;
lbl145:
                                                    // 2 sources

                                                    v7 = (VirtualFile)v6;
                                                    break block49;
                                                }
                                            }
                                            v7 = artifactDirectory = null;
                                        }
                                        if (artifactDirectory != null && FileUtil.isAncestor((File)artifactDirectory.toNioPath().toFile(), (File)file, (boolean)true)) {
                                            v8 = UserApprovalProvider.ApprovalStatus.AutoApproved.INSTANCE;
                                        } else if (StudioBotFlags.Companion.getInstance().isPermissionModelEnabled()) {
                                            request = new FilePermissionRequest(new PermissionChecker.Context(this.context.getProject(), this.context.getPermissions(), null, 4, null), this.getArgs().getAbsolutePath(), file, FilePermission.FileOperation.WRITE, null, virtualFile, 16, null);
                                            v8 = ToolKt.getPermissionApproval(this.context, request);
                                        } else {
                                            v8 = this.context.getUserApprovalProvider();
                                            if (v8 == null || (v8 = v8.getApprovalStatus()) == null) {
                                                v8 = UserApprovalProvider.ApprovalStatus.AutoApproved.INSTANCE;
                                            }
                                        }
                                        initialApprovalStatus = v8;
                                        this._state.setValue((Object)new SingleFileEditHandlerState.DiffComputed(file, fileInfo, newDocumentText, diff, project, false, (UserApprovalProvider.ApprovalStatus)initialApprovalStatus, null, null, null, null, displayName, 1920, null));
                                        v9 = initialApprovalStatus instanceof UserApprovalProvider.ApprovalStatus.Decision != false ? (UserApprovalProvider.ApprovalStatus.Decision)initialApprovalStatus : null;
                                        if (v9 != null) ** GOTO lbl197
                                        v9 = this.context.getUserApprovalProvider();
                                        if (v9 == null) ** GOTO lbl196
                                        $continuation.L$0 = project;
                                        $continuation.L$1 = file;
                                        $continuation.L$2 = displayName;
                                        $continuation.L$3 = virtualFile;
                                        $continuation.L$4 = document;
                                        $continuation.L$5 = replacementResult;
                                        $continuation.L$6 = diff;
                                        $continuation.L$7 = newDocumentText;
                                        $continuation.L$8 = fileInfo;
                                        $continuation.L$9 = artifactDirectory;
                                        $continuation.I$0 = hasPartialReplacementErrors;
                                        $continuation.label = 3;
                                        v10 = v9.waitForApprovalDecision((Continuation<? super UserApprovalProvider.ApprovalStatus.Decision>)$continuation);
                                        if (v10 == var37_4) {
                                            return var37_4;
                                        }
                                        ** GOTO lbl195
                                        {
                                            case 3: {
                                                hasPartialReplacementErrors = $continuation.I$0;
                                                artifactDirectory = (VirtualFile)$continuation.L$9;
                                                fileInfo = (ToolFileInfo)$continuation.L$8;
                                                newDocumentText = (String)$continuation.L$7;
                                                diff = (DiffInfo)$continuation.L$6;
                                                replacementResult = (ReplacementResult)$continuation.L$5;
                                                document = (Document)$continuation.L$4;
                                                virtualFile = (VirtualFile)$continuation.L$3;
                                                displayName = (String)$continuation.L$2;
                                                file = (File)$continuation.L$1;
                                                project = (Project)$continuation.L$0;
                                                ResultKt.throwOnFailure((Object)$result);
                                                v10 = $result;
lbl195:
                                                // 2 sources

                                                if ((v9 = (UserApprovalProvider.ApprovalStatus.Decision)v10) != null) ** GOTO lbl197
lbl196:
                                                // 2 sources

                                                v9 = UserApprovalProvider.ApprovalStatus.AutoApproved.INSTANCE;
lbl197:
                                                // 3 sources

                                                approvalDecision = v9;
                                                approvedState = new SingleFileEditHandlerState.DiffComputed(file, fileInfo, newDocumentText, diff, project, false, approvalDecision, null, null, null, null, displayName, 1920, null);
                                                this._state.setValue((Object)approvedState);
                                                if (Intrinsics.areEqual((Object)approvalDecision, (Object)UserApprovalProvider.ApprovalStatus.Rejected.INSTANCE)) break block50;
                                                if (!StudioBotFlags.Companion.getInstance().isAgentCriticEnabled()) break;
                                                $continuation.L$0 = project;
                                                $continuation.L$1 = file;
                                                $continuation.L$2 = virtualFile;
                                                $continuation.L$3 = document;
                                                $continuation.L$4 = replacementResult;
                                                $continuation.L$5 = diff;
                                                $continuation.L$6 = artifactDirectory;
                                                $continuation.L$7 = null;
                                                $continuation.L$8 = null;
                                                $continuation.L$9 = null;
                                                $continuation.I$0 = hasPartialReplacementErrors;
                                                $continuation.label = 4;
                                                v11 = FileCritic.analyzeFile$default(project, virtualFile, null, (Continuation)$continuation, 4, null);
                                                if (v11 == var37_4) {
                                                    return var37_4;
                                                }
                                                ** GOTO lbl229
                                            }
                                            case 4: {
                                                hasPartialReplacementErrors = $continuation.I$0;
                                                artifactDirectory = (VirtualFile)$continuation.L$6;
                                                diff = (DiffInfo)$continuation.L$5;
                                                replacementResult = (ReplacementResult)$continuation.L$4;
                                                document = (Document)$continuation.L$3;
                                                virtualFile = (VirtualFile)$continuation.L$2;
                                                file = (File)$continuation.L$1;
                                                project = (Project)$continuation.L$0;
                                                ResultKt.throwOnFailure((Object)$result);
                                                v11 = $result;
lbl229:
                                                // 2 sources

                                                v12 = (FileAnalysisResult)v11;
                                                break block51;
                                            }
                                        }
                                        v12 = null;
                                    }
                                    errorsBeforeWrite = v12;
                                    var23_39 = LocalHistory.Companion.getInstance();
                                    label$iv = "Agent Mode - replace text";
                                    codeEditingAction$iv = AiCodeEditingActionListener.CodeEditingAction.AI_CODE_GENERATION;
                                    $i$f$runAndFinishGeminiHistoryAction = false;
                                    AiCodeEditingActionListener.Companion.setCodeEditingAction(codeEditingAction$iv);
                                    historyAction$iv = $this$runAndFinishGeminiHistoryAction_u24default$iv.startAction(label$iv, GeminiActivityPresentationProviderKt.getDEFAULT_GEMINI_ACTIVITY_ID());
                                    try {
                                        $i$a$-runAndFinishGeminiHistoryAction$default-ActiveReplacementChunkHandler$doHandle$2 = false;
                                        var29_47 = new Object[1];
                                        Intrinsics.checkNotNullExpressionValue((Object)file.getName(), (String)"getName(...)");
                                        WriteCommandAction.runWriteCommandAction((Project)project, (String)AgentsCoreBundle.message("sml.studiobot.tools.file.edit.command.name", var29_47), null, (Runnable)(Runnable)LambdaMetafactory.metafactory(null, null, null, ()V, doHandle$lambda$2$0(com.intellij.openapi.project.Project com.intellij.openapi.vfs.VirtualFile com.intellij.openapi.editor.Document com.android.tools.idea.studiobot.DiffInfo com.google.aiplugin.agents.tools.analyze.FileAnalysisResult ), ()V)((Project)project, (VirtualFile)virtualFile, (Document)document, (DiffInfo)diff, (FileAnalysisResult)errorsBeforeWrite), (PsiFile[])new PsiFile[0]);
                                    }
                                    finally {
                                        historyAction$iv.finish();
                                    }
                                    v13 = this.context.getInvocationContext().getDocumentTracker();
                                    v14 = this.getArgs().getAbsolutePath();
                                    $this$runAndFinishGeminiHistoryAction_u24default$iv = document.getText();
                                    Intrinsics.checkNotNullExpressionValue((Object)$this$runAndFinishGeminiHistoryAction_u24default$iv, (String)"getText(...)");
                                    v13.setChecksum(v14, AgentDocumentTracker.Companion.calculateChecksum($this$runAndFinishGeminiHistoryAction_u24default$iv));
                                    if (errorsBeforeWrite == null) break block52;
                                    $continuation.L$0 = project;
                                    $continuation.L$1 = file;
                                    $continuation.L$2 = virtualFile;
                                    $continuation.L$3 = replacementResult;
                                    $continuation.L$4 = diff;
                                    $continuation.L$5 = artifactDirectory;
                                    $continuation.L$6 = null;
                                    $continuation.L$7 = null;
                                    $continuation.L$8 = null;
                                    $continuation.L$9 = null;
                                    $continuation.I$0 = hasPartialReplacementErrors;
                                    $continuation.label = 5;
                                    v15 = FileCritic.analyzeChanges$default(project, virtualFile, errorsBeforeWrite, null, null, (Continuation)$continuation, 24, null);
                                    if (v15 == var37_4) {
                                        return var37_4;
                                    }
                                    ** GOTO lbl284
                                    {
                                        case 5: {
                                            hasPartialReplacementErrors = $continuation.I$0;
                                            artifactDirectory = (VirtualFile)$continuation.L$5;
                                            diff = (DiffInfo)$continuation.L$4;
                                            replacementResult = (ReplacementResult)$continuation.L$3;
                                            virtualFile = (VirtualFile)$continuation.L$2;
                                            file = (File)$continuation.L$1;
                                            project = (Project)$continuation.L$0;
                                            ResultKt.throwOnFailure((Object)$result);
                                            v15 = $result;
lbl284:
                                            // 2 sources

                                            v16 = (FileModificationAnalysisResult)v15;
                                            break block53;
                                        }
                                    }
                                }
                                v16 = null;
                            }
                            v17 = errorChanges = v16;
                            v18 = v17 != null ? v17.getIntroduced() : null;
                            if (v18 == null) {
                                v18 = CollectionsKt.emptyList();
                            }
                            $this$filter$iv = v18;
                            $i$f$filter = false;
                            historyAction$iv = $this$filter$iv;
                            destination$iv$iv = new ArrayList<E>();
                            $i$f$filterTo = false;
                            for (T element$iv$iv : $this$filterTo$iv$iv) {
                                it = (Warning)element$iv$iv;
                                $i$a$-filter-ActiveReplacementChunkHandler$doHandle$errorItems$1 = false;
                                if (!(it.getSeverity() == Warning.Severity.ERROR)) continue;
                                destination$iv$iv.add(element$iv$iv);
                            }
                            $this$map$iv = (List)destination$iv$iv;
                            $i$f$map = false;
                            $this$filterTo$iv$iv = $this$map$iv;
                            destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                            $i$f$mapTo = false;
                            for (T item$iv$iv : $this$mapTo$iv$iv) {
                                it = (Warning)item$iv$iv;
                                var34_31 = destination$iv$iv;
                                $i$a$-map-ActiveReplacementChunkHandler$doHandle$errorItems$2 = false;
                                var34_31.add(FileCritic.toCriticIssue(it));
                            }
                            errorItems = (List)destination$iv$iv;
                            currentState = (SingleFileEditHandlerState)this._state.getValue();
                            if (((Collection)errorItems).isEmpty() == false && currentState instanceof SingleFileEditHandlerState.DiffComputed) {
                                this._state.setValue((Object)SingleFileEditHandlerState.DiffComputed.copy$default((SingleFileEditHandlerState.DiffComputed)currentState, null, null, null, null, null, false, null, errorItems, null, null, null, null, 3967, null));
                            }
                            v19 = virtualFile.toNioPath();
                            Intrinsics.checkNotNullExpressionValue((Object)v19, (String)"toNioPath(...)");
                            path = v19;
                            fileChange = new FileChange(this.context.getInvocationContext().getSessionId(), path, virtualFile, diff, false, false, 32, null);
                            $this$doHandle_u24lambda_u245 = $i$f$mapTo = new StringBuilder();
                            $i$a$-buildString-ActiveReplacementChunkHandler$doHandle$message$1 = false;
                            if (hasPartialReplacementErrors != 0) {
                                $this$doHandle_u24lambda_u245.append("Partial edit applied, some replacement blocks could not be applied:\n");
                                $this$doHandle_u24lambda_u245.append(replacementResult.getErrorMessage());
                                $this$doHandle_u24lambda_u245.append("\n");
                            }
                            v20 = $this$doHandle_u24lambda_u245;
                            if (errorChanges == null || !(((Collection)errorChanges.getIntroduced()).isEmpty() == false)) break block54;
                            var32_56 = v20;
                            $continuation.L$0 = project;
                            $continuation.L$1 = file;
                            $continuation.L$2 = virtualFile;
                            $continuation.L$3 = artifactDirectory;
                            $continuation.L$4 = fileChange;
                            $continuation.L$5 = $i$f$mapTo;
                            $continuation.L$6 = var32_56;
                            $continuation.L$7 = null;
                            $continuation.L$8 = null;
                            $continuation.L$9 = null;
                            $continuation.label = 6;
                            v21 = errorChanges.describe("file was written", project, virtualFile, (Continuation<? super String>)$continuation);
                            if (v21 == var37_4) {
                                return var37_4;
                            }
                            ** GOTO lbl363
                            {
                                case 6: {
                                    $i$a$-buildString-ActiveReplacementChunkHandler$doHandle$message$1 = false;
                                    var32_56 = (StringBuilder)$continuation.L$6;
                                    $i$f$mapTo = (StringBuilder)$continuation.L$5;
                                    fileChange = (FileChange)$continuation.L$4;
                                    artifactDirectory = (VirtualFile)$continuation.L$3;
                                    virtualFile = (VirtualFile)$continuation.L$2;
                                    file = (File)$continuation.L$1;
                                    project = (Project)$continuation.L$0;
                                    ResultKt.throwOnFailure((Object)$result);
                                    v21 = $result;
lbl363:
                                    // 2 sources

                                    v20 = var32_56;
                                    v22 = (String)v21;
                                    break block55;
                                }
                            }
                        }
                        v22 = "file was written";
                    }
                    v20.append(v22);
                    message = $i$f$mapTo.toString();
                    if (!Intrinsics.areEqual((Object)virtualFile.getParent(), (Object)artifactDirectory) || !Intrinsics.areEqual((Object)file.getName(), (Object)Artifact.IMPLEMENTATION_PLAN.getFileName())) break block56;
                    planningModeManager = PlanningModeManager.Companion.getInstance(project);
                    $continuation.L$0 = fileChange;
                    $continuation.L$1 = planningModeManager;
                    $continuation.L$2 = null;
                    $continuation.L$3 = null;
                    $continuation.L$4 = null;
                    $continuation.L$5 = null;
                    $continuation.L$6 = null;
                    $continuation.L$7 = null;
                    $continuation.L$8 = null;
                    $continuation.L$9 = null;
                    $continuation.label = 7;
                    v23 = planningModeManager.updatePlanFileAndCommentingSession(this.context.getInvocationContext().getSessionId(), (Continuation<? super Unit>)$continuation);
                    if (v23 == var37_4) {
                        return var37_4;
                    }
                    ** GOTO lbl395
                    {
                        case 7: {
                            planningModeManager = (PlanningModeManager)$continuation.L$1;
                            fileChange = (FileChange)$continuation.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            v23 = $result;
lbl395:
                            // 2 sources

                            v24 = (approved = ((Boolean)planningModeManager.isPlanApproved(this.context.getInvocationContext().getSessionId()).getValue()).booleanValue()) ? Response.Companion.success$default(Response.Companion, "The implementation plan has been updated.", null, CollectionsKt.listOf((Object)fileChange), null, 10, null) : Response.Companion.success$default(Response.Companion, "The implementation plan has been updated, but it has not been approved yet. You must wait for the user to approve the plan before proceeding.", null, CollectionsKt.listOf((Object)fileChange), null, 10, null);
                            break block57;
                        }
                    }
                }
                v24 = Response.Companion.success$default(Response.Companion, message, null, CollectionsKt.listOf((Object)fileChange), null, 10, null);
                break block57;
            }
            v24 = Response.Companion.error("User rejected the proposed change.", Response.ToolExecutionStatus.ERR_USER_REJECTED_PROPOSAL);
        }
        return v24;
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private static final void doHandle$lambda$2$0(Project $project, VirtualFile $virtualFile, Document $document, DiffInfo $diff, FileAnalysisResult $errorsBeforeWrite) {
        if (ProjectFileIndex.getInstance((Project)$project).isInContent($virtualFile)) {
            ReadonlyStatusHandler.getInstance((Project)$project).ensureFilesWritable((Collection)CollectionsKt.listOf((Object)$virtualFile));
        }
        String string = $diff.getAfter();
        Intrinsics.checkNotNull((Object)string);
        LegacyDiffInfoKt.applyDiffToDocument($document, string);
        FileDocumentManager.getInstance().saveDocument($document);
        if ($errorsBeforeWrite != null) {
            FileCritic.flushDocumentEdits($project, $document);
        }
    }

    private static final Document doHandle$lambda$0(VirtualFile $virtualFile) {
        return FileDocumentManager.getInstance().getDocument($virtualFile);
    }

    public static final /* synthetic */ Object access$doHandle(ActiveReplacementChunkHandler $this, Continuation $completion) {
        return $this.doHandle((Continuation<? super Response>)$completion);
    }
}

