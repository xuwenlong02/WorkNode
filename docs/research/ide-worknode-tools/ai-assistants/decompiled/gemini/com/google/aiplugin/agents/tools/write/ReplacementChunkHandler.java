/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.history.LocalHistory
 *  com.intellij.openapi.application.ActionsKt
 *  com.intellij.openapi.command.WriteCommandAction
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.roots.ProjectFileIndex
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
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.write;

import com.android.studio.ml.bot.StudioBotFlags;
import com.android.studio.ml.metrics.AiCodeEditingActionListener;
import com.android.tools.idea.studiobot.LegacyDiffInfoKt;
import com.android.tools.idea.studiobot.ToolFileInfo;
import com.google.aiplugin.agents.AgentsCoreBundle;
import com.google.aiplugin.agents.PathUtilsKt;
import com.google.aiplugin.agents.localhistory.GeminiActivityPresentationProviderKt;
import com.google.aiplugin.agents.tools.ToolFileInfoFactory;
import com.google.aiplugin.agents.tools.UserApprovalProvider;
import com.google.aiplugin.agents.tools.analyze.CriticIssueSummaryUtils;
import com.google.aiplugin.agents.tools.analyze.FileAnalysisResult;
import com.google.aiplugin.agents.tools.analyze.FileCritic;
import com.google.aiplugin.agents.tools.analyze.FileModificationAnalysisResult;
import com.google.aiplugin.agents.tools.analyze.Warning;
import com.google.aiplugin.agents.tools.write.ApplyReplacementsConfig;
import com.google.aiplugin.agents.tools.write.ReplacementChunk;
import com.google.aiplugin.agents.tools.write.ReplacementChunkArgs;
import com.google.aiplugin.agents.tools.write.ReplacementChunkHandler;
import com.google.aiplugin.agents.tools.write.ReplacementChunkPayload;
import com.google.aiplugin.agents.tools.write.ReplacementChunkProcessor;
import com.google.aiplugin.agents.tools.write.ReplacementChunkSpec;
import com.google.aiplugin.agents.tools.write.ReplacementResult;
import com.google.studiobot.agentsdk.io.AgentDocumentTracker;
import com.google.studiobot.agentsdk.io.AgentDocumentTrackerImplKt;
import com.google.studiobot.agentsdk.permissions.FilePermission;
import com.google.studiobot.agentsdk.permissions.FilePermissionRequest;
import com.google.studiobot.agentsdk.permissions.PermissionChecker;
import com.google.studiobot.agentsdk.tools.CriticResult;
import com.google.studiobot.agentsdk.tools.ToolContext;
import com.google.studiobot.agentsdk.tools.ToolHandler;
import com.google.studiobot.agentsdk.trajectory.MutableToolCallStep;
import com.google.studiobot.agentsdk.trajectory.Trajectory;
import com.google.studiobot.datamodel.tools.Response;
import com.google.studiobot.datamodel.tools.ToolExecutionStatus;
import com.intellij.history.LocalHistory;
import com.intellij.openapi.application.ActionsKt;
import com.intellij.openapi.command.WriteCommandAction;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.roots.ProjectFileIndex;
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
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\u0018\u00002\u00020\u0001B\u001f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\u0004\b\b\u0010\tJ\u001e\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u000f2\u0006\u0010\u0010\u001a\u00020\u0011H\u0096@\u00a2\u0006\u0002\u0010\u0012R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0004\u001a\u00020\u0005X\u0080\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000bR\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0013"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplacementChunkHandler;", "Lcom/google/studiobot/agentsdk/tools/ToolHandler;", "context", "Lcom/google/studiobot/agentsdk/tools/ToolContext;", "args", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkArgs;", "localFileSystem", "Lcom/intellij/openapi/vfs/VirtualFileSystem;", "<init>", "(Lcom/google/studiobot/agentsdk/tools/ToolContext;Lcom/google/aiplugin/agents/tools/write/ReplacementChunkArgs;Lcom/intellij/openapi/vfs/VirtualFileSystem;)V", "getArgs$aiplugin_agents_agents_core", "()Lcom/google/aiplugin/agents/tools/write/ReplacementChunkArgs;", "run", "", "step", "Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;", "trajectory", "Lcom/google/studiobot/agentsdk/trajectory/Trajectory;", "(Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;Lcom/google/studiobot/agentsdk/trajectory/Trajectory;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.agents.agents-core"})
@SourceDebugExtension(value={"SMAP\nReplacementChunkHandler.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ReplacementChunkHandler.kt\ncom/google/aiplugin/agents/tools/write/ReplacementChunkHandler\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 GeminiActivityPresentationProvider.kt\ncom/google/aiplugin/agents/localhistory/GeminiActivityPresentationProviderKt\n*L\n1#1,310:1\n1586#2:311\n1661#2,3:312\n1586#2:328\n1661#2,3:329\n1586#2:332\n1661#2,3:333\n1586#2:336\n1661#2,3:337\n74#3,13:315\n*S KotlinDebug\n*F\n+ 1 ReplacementChunkHandler.kt\ncom/google/aiplugin/agents/tools/write/ReplacementChunkHandler\n*L\n214#1:311\n214#1:312,3\n289#1:328\n289#1:329,3\n290#1:332\n290#1:333,3\n291#1:336\n291#1:337,3\n248#1:315,13\n*E\n"})
public final class ReplacementChunkHandler
implements ToolHandler {
    @NotNull
    private final ToolContext context;
    @NotNull
    private final ReplacementChunkArgs args;
    @NotNull
    private final VirtualFileSystem localFileSystem;

    public ReplacementChunkHandler(@NotNull ToolContext context2, @NotNull ReplacementChunkArgs args, @NotNull VirtualFileSystem localFileSystem) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Intrinsics.checkNotNullParameter((Object)localFileSystem, (String)"localFileSystem");
        this.context = context2;
        this.args = args;
        this.localFileSystem = localFileSystem;
    }

    @NotNull
    public final ReplacementChunkArgs getArgs$aiplugin_agents_agents_core() {
        return this.args;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Unable to fully structure code
     * Could not resolve type clashes
     */
    @Override
    @Nullable
    public Object run(@NotNull MutableToolCallStep var1_1, @NotNull Trajectory var2_2, @NotNull Continuation<? super Unit> $completion) {
        block37: {
            block36: {
                block35: {
                    if (!($completion instanceof run.1)) ** GOTO lbl-1000
                    var34_4 = $completion;
                    if ((var34_4.label & -2147483648) != 0) {
                        var34_4.label -= -2147483648;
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
                            int I$0;
                            /* synthetic */ Object result;
                            final /* synthetic */ ReplacementChunkHandler this$0;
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
                    var35_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                    switch ($continuation.label) {
                        case 0: {
                            ResultKt.throwOnFailure((Object)$result);
                            payload = new ReplacementChunkPayload(this.args, null, null, null, null, 30, null);
                            step.updatePayload(payload);
                            try {
                                var6_8 = PathUtilsKt.findVirtualFile(this.args.getAbsolutePath(), this.localFileSystem, true);
                            }
                            catch (IOException e) {
                                message = "error accessing file: " + e.getMessage();
                                step.setResponse(Response.Companion.error(message, ToolExecutionStatus.ERR_IO_EXCEPTION));
                                return Unit.INSTANCE;
                            }
                            virtualFile = var6_8;
                            if (virtualFile == null) {
                                step.setResponse(Response.Companion.error("file not found", ToolExecutionStatus.ERR_FILE_NOT_FOUND));
                                return Unit.INSTANCE;
                            }
                            project = this.context.getProject();
                            $continuation.L$0 = step;
                            $continuation.L$1 = trajectory;
                            $continuation.L$2 = payload;
                            $continuation.L$3 = virtualFile;
                            $continuation.L$4 = project;
                            $continuation.label = 1;
                            v0 = ToolFileInfoFactory.INSTANCE.fromVirtualFile(virtualFile, project, (Continuation<? super ToolFileInfo>)$continuation);
                            if (v0 == var35_6) {
                                return var35_6;
                            }
                            ** GOTO lbl45
                        }
                        case 1: {
                            project = (Project)$continuation.L$4;
                            virtualFile = (VirtualFile)$continuation.L$3;
                            payload = (ReplacementChunkPayload)$continuation.L$2;
                            trajectory = (Trajectory)$continuation.L$1;
                            step = (MutableToolCallStep)$continuation.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            v0 = $result;
lbl45:
                            // 2 sources

                            fileInfo = (ToolFileInfo)v0;
                            payload = ReplacementChunkPayload.copy$default(payload, null, null, fileInfo.getDisplayName(), null, null, 27, null);
                            step.updatePayload(payload);
                            document = (Document)ActionsKt.runReadAction((Function0)(Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, run$lambda$0(com.intellij.openapi.vfs.VirtualFile ), ()Lcom/intellij/openapi/editor/Document;)((VirtualFile)virtualFile));
                            if (document == null) {
                                step.setResponse(Response.Companion.error("could not get document", ToolExecutionStatus.ERR_FILE_NOT_FOUND));
                                return Unit.INSTANCE;
                            }
                            tracker = this.context.getDocumentTracker();
                            expectedChecksum = tracker.getChecksum(this.args.getAbsolutePath());
                            if (expectedChecksum != null) {
                                v1 = document.getText();
                                Intrinsics.checkNotNullExpressionValue((Object)v1, (String)"getText(...)");
                                currentChecksum = AgentDocumentTracker.Companion.calculateChecksum(v1);
                                if (currentChecksum != expectedChecksum) {
                                    step.setResponse(AgentDocumentTrackerImplKt.fileModifiedBySomeoneElse(Response.Companion, this.args.getAbsolutePath()));
                                    return Unit.INSTANCE;
                                }
                            }
                            $this$map$iv = this.args.getReplacementChunks();
                            $i$f$map = false;
                            var14_20 = $this$map$iv;
                            destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                            $i$f$mapTo = false;
                            for (E item$iv$iv : $this$mapTo$iv$iv) {
                                var19_27 = (ReplacementChunkSpec)item$iv$iv;
                                var32_30 = destination$iv$iv;
                                $i$a$-map-ReplacementChunkHandler$run$replacementChunks$1 = false;
                                var32_30.add(new ReplacementChunk(it.getTargetContent(), it.getReplacementContent(), it.getStartLine(), it.getEndLine(), it.getAllowMultiple()));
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
                                step.setResponse(Response.Companion.error(errorMessage, ToolExecutionStatus.ERR_REPLACE_TEXT_NO_OCCURRENCES_FOUND_TO_REPLACE));
                                return Unit.INSTANCE;
                            }
                            payload = ReplacementChunkPayload.copy$default(payload, null, replacementResult.getDiffInfo(), null, null, null, 29, null);
                            step.updatePayload(payload);
                            writeRequest = new FilePermissionRequest(new PermissionChecker.Context(this.context.getProject(), this.context.getPermissionChecker(), null, 4, null), this.args.getAbsolutePath(), null, FilePermission.FileOperation.WRITE, null, virtualFile, 20, null);
                            $continuation.L$0 = step;
                            $continuation.L$1 = trajectory;
                            $continuation.L$2 = payload;
                            $continuation.L$3 = virtualFile;
                            $continuation.L$4 = project;
                            $continuation.L$5 = document;
                            $continuation.L$6 = replacementResult;
                            $continuation.I$0 = hasPartialReplacementErrors;
                            $continuation.label = 2;
                            v4 = this.context.isPermissionApproved(step, writeRequest, (Continuation<? super Boolean>)$continuation);
                            if (v4 == var35_6) {
                                return var35_6;
                            }
                            ** GOTO lbl111
                        }
                        case 2: {
                            hasPartialReplacementErrors = $continuation.I$0;
                            replacementResult = (ReplacementResult)$continuation.L$6;
                            document = (Document)$continuation.L$5;
                            project = (Project)$continuation.L$4;
                            virtualFile = (VirtualFile)$continuation.L$3;
                            payload = (ReplacementChunkPayload)$continuation.L$2;
                            trajectory = (Trajectory)$continuation.L$1;
                            step = (MutableToolCallStep)$continuation.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            v4 = $result;
lbl111:
                            // 2 sources

                            if (!((Boolean)v4).booleanValue()) {
                                return Unit.INSTANCE;
                            }
                            if (!StudioBotFlags.Companion.getInstance().isAgentCriticEnabled()) break;
                            $continuation.L$0 = step;
                            $continuation.L$1 = trajectory;
                            $continuation.L$2 = payload;
                            $continuation.L$3 = virtualFile;
                            $continuation.L$4 = project;
                            $continuation.L$5 = document;
                            $continuation.L$6 = replacementResult;
                            $continuation.I$0 = hasPartialReplacementErrors;
                            $continuation.label = 3;
                            v5 = FileCritic.analyzeFile$default(project, virtualFile, null, (Continuation)$continuation, 4, null);
                            if (v5 == var35_6) {
                                return var35_6;
                            }
                            ** GOTO lbl138
                        }
                        case 3: {
                            hasPartialReplacementErrors = $continuation.I$0;
                            replacementResult = (ReplacementResult)$continuation.L$6;
                            document = (Document)$continuation.L$5;
                            project = (Project)$continuation.L$4;
                            virtualFile = (VirtualFile)$continuation.L$3;
                            payload = (ReplacementChunkPayload)$continuation.L$2;
                            trajectory = (Trajectory)$continuation.L$1;
                            step = (MutableToolCallStep)$continuation.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            v5 = $result;
lbl138:
                            // 2 sources

                            v6 = (FileAnalysisResult)v5;
                            break block35;
                        }
                    }
                    v6 = null;
                }
                errorsBeforeWrite = v6;
                var17_25 = LocalHistory.Companion.getInstance();
                label$iv = "Agent Mode - replace text";
                codeEditingAction$iv = AiCodeEditingActionListener.CodeEditingAction.AI_CODE_GENERATION;
                $i$f$runAndFinishGeminiHistoryAction = false;
                AiCodeEditingActionListener.Companion.setCodeEditingAction(codeEditingAction$iv);
                historyAction$iv = $this$runAndFinishGeminiHistoryAction_u24default$iv.startAction(label$iv, GeminiActivityPresentationProviderKt.getDEFAULT_GEMINI_ACTIVITY_ID());
                try {
                    $i$a$-runAndFinishGeminiHistoryAction$default-ReplacementChunkHandler$run$2 = false;
                    var23_34 = new Object[1];
                    Intrinsics.checkNotNullExpressionValue((Object)new File(this.args.getAbsolutePath()).getName(), (String)"getName(...)");
                    WriteCommandAction.runWriteCommandAction((Project)project, (String)AgentsCoreBundle.message("sml.studiobot.tools.file.edit.command.name", var23_34), null, (Runnable)(Runnable)LambdaMetafactory.metafactory(null, null, null, ()V, run$lambda$2$0(com.intellij.openapi.project.Project com.intellij.openapi.vfs.VirtualFile com.intellij.openapi.editor.Document com.google.aiplugin.agents.tools.write.ReplacementResult com.google.aiplugin.agents.tools.analyze.FileAnalysisResult ), ()V)((Project)project, (VirtualFile)virtualFile, (Document)document, (ReplacementResult)replacementResult, (FileAnalysisResult)errorsBeforeWrite), (PsiFile[])new PsiFile[0]);
                }
                finally {
                    historyAction$iv.finish();
                }
                v7 = this.context.getDocumentTracker();
                v8 = this.args.getAbsolutePath();
                $this$runAndFinishGeminiHistoryAction_u24default$iv = document.getText();
                Intrinsics.checkNotNullExpressionValue((Object)$this$runAndFinishGeminiHistoryAction_u24default$iv, (String)"getText(...)");
                v7.setChecksum(v8, AgentDocumentTracker.Companion.calculateChecksum($this$runAndFinishGeminiHistoryAction_u24default$iv));
                previouslyIntroduced = FileCritic.getPreviouslyIntroducedWarnings(trajectory, this.args.getAbsolutePath());
                if (errorsBeforeWrite == null) break block36;
                $continuation.L$0 = step;
                $continuation.L$1 = payload;
                $continuation.L$2 = virtualFile;
                $continuation.L$3 = project;
                $continuation.L$4 = replacementResult;
                $continuation.L$5 = null;
                $continuation.L$6 = null;
                $continuation.I$0 = hasPartialReplacementErrors;
                $continuation.label = 4;
                v9 = FileCritic.analyzeChanges$default(project, virtualFile, errorsBeforeWrite, previouslyIntroduced, null, (Continuation)$continuation, 16, null);
                if (v9 == var35_6) {
                    return var35_6;
                }
                ** GOTO lbl190
                {
                    case 4: {
                        hasPartialReplacementErrors = $continuation.I$0;
                        replacementResult = (ReplacementResult)$continuation.L$4;
                        project = (Project)$continuation.L$3;
                        virtualFile = (VirtualFile)$continuation.L$2;
                        payload = (ReplacementChunkPayload)$continuation.L$1;
                        step = (MutableToolCallStep)$continuation.L$0;
                        ResultKt.throwOnFailure((Object)$result);
                        v9 = $result;
lbl190:
                        // 2 sources

                        v10 = (FileModificationAnalysisResult)v9;
                        break block37;
                    }
                }
            }
            v10 = null;
        }
        errorChanges = v10;
        $this$run_u24lambda_u243 = $i$f$runAndFinishGeminiHistoryAction = new StringBuilder();
        $i$a$-buildString-ReplacementChunkHandler$run$message$1 = false;
        if (hasPartialReplacementErrors != 0) {
            $this$run_u24lambda_u243.append("Partial edit applied, some replacement blocks could not be applied:\n");
            $this$run_u24lambda_u243.append(replacementResult.getErrorMessage());
            $this$run_u24lambda_u243.append("\n");
        }
        v11 = $this$run_u24lambda_u243;
        if (errorChanges == null) ** GOTO lbl-1000
        var23_34 = v11;
        $continuation.L$0 = step;
        $continuation.L$1 = payload;
        $continuation.L$2 = errorChanges;
        $continuation.L$3 = $i$f$runAndFinishGeminiHistoryAction;
        $continuation.L$4 = var23_34;
        $continuation.L$5 = null;
        $continuation.L$6 = null;
        $continuation.label = 5;
        v12 = errorChanges.describe("file was written", project, virtualFile, (Continuation<? super String>)$continuation);
        if (v12 == var35_6) {
            return var35_6;
        }
        ** GOTO lbl229
        {
            case 5: {
                $i$a$-buildString-ReplacementChunkHandler$run$message$1 = false;
                var23_34 = (StringBuilder)$continuation.L$4;
                $i$f$runAndFinishGeminiHistoryAction = (StringBuilder)$continuation.L$3;
                errorChanges = (FileModificationAnalysisResult)$continuation.L$2;
                payload = (ReplacementChunkPayload)$continuation.L$1;
                step = (MutableToolCallStep)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v12 = $result;
lbl229:
                // 2 sources

                v11 = var23_34;
                var25_40 = (String)v12;
                if (var25_40 != null) {
                    v13 = var25_40;
                } else lbl-1000:
                // 2 sources

                {
                    v13 = "file was written";
                }
                v11.append(v13);
                message = $i$f$runAndFinishGeminiHistoryAction.toString();
                if (errorChanges != null) {
                    $this$map$iv = errorChanges.getIntroduced();
                    $i$f$map = false;
                    var23_34 = $this$map$iv;
                    destination$iv$iv /* !! */  = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                    $i$f$mapTo = false;
                    for (Object item$iv$iv : $this$mapTo$iv$iv) {
                        var28_48 = (Warning)item$iv$iv;
                        var32_30 = destination$iv$iv /* !! */ ;
                        $i$a$-map-ReplacementChunkHandler$run$introduced$1 = false;
                        var32_30.add(FileCritic.toCriticIssue((Warning)it));
                    }
                    introduced = (List)destination$iv$iv /* !! */ ;
                    $this$map$iv = errorChanges.getFixed();
                    $i$f$map = false;
                    destination$iv$iv /* !! */  = $this$map$iv;
                    destination$iv$iv /* !! */  = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                    $i$f$mapTo = false;
                    for (E item$iv$iv : $this$mapTo$iv$iv) {
                        $i$a$-map-ReplacementChunkHandler$run$introduced$1 = (Warning)item$iv$iv;
                        var32_30 = destination$iv$iv /* !! */ ;
                        $i$a$-map-ReplacementChunkHandler$run$fixed$1 = false;
                        var32_30.add(FileCritic.toCriticIssue((Warning)it));
                    }
                    fixed = (List)destination$iv$iv /* !! */ ;
                    $this$map$iv = errorChanges.getStillPresent();
                    $i$f$map = false;
                    destination$iv$iv /* !! */  = $this$map$iv;
                    destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                    $i$f$mapTo = false;
                    for (E item$iv$iv : $this$mapTo$iv$iv) {
                        $i$a$-map-ReplacementChunkHandler$run$fixed$1 = (Warning)item$iv$iv;
                        var32_30 = destination$iv$iv;
                        $i$a$-map-ReplacementChunkHandler$run$stillPresent$1 = false;
                        var32_30.add(FileCritic.toCriticIssue((Warning)it));
                    }
                    stillPresent = (List)destination$iv$iv;
                    payload = ReplacementChunkPayload.copy$default(payload, null, null, null, new CriticResult(introduced, fixed, stillPresent, CriticIssueSummaryUtils.INSTANCE.getHeaderText(introduced, fixed, stillPresent, UserApprovalProvider.ApprovalStatus.AutoApproved.INSTANCE)), null, 23, null);
                }
                step.updatePayload(payload);
                step.setResponse(Response.Companion.success$default(Response.Companion, message, null, 2, null));
                return Unit.INSTANCE;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private static final void run$lambda$2$0(Project $project, VirtualFile $virtualFile, Document $document, ReplacementResult $replacementResult, FileAnalysisResult $errorsBeforeWrite) {
        if (ProjectFileIndex.getInstance((Project)$project).isInContent($virtualFile)) {
            ReadonlyStatusHandler.getInstance((Project)$project).ensureFilesWritable((Collection)CollectionsKt.listOf((Object)$virtualFile));
        }
        String string = $replacementResult.getDiffInfo().getAfter();
        Intrinsics.checkNotNull((Object)string);
        LegacyDiffInfoKt.applyDiffToDocument($document, string);
        FileDocumentManager.getInstance().saveDocument($document);
        if ($errorsBeforeWrite != null) {
            FileCritic.flushDocumentEdits($project, $document);
        }
    }

    private static final Document run$lambda$0(VirtualFile $virtualFile) {
        return FileDocumentManager.getInstance().getDocument($virtualFile);
    }
}

