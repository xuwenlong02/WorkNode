/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.openapi.application.CoroutinesKt
 *  com.intellij.openapi.components.ComponentManager
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.components.ServicesKt
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.diff.impl.patch.BinaryFilePatch
 *  com.intellij.openapi.diff.impl.patch.FilePatch
 *  com.intellij.openapi.diff.impl.patch.IdeaTextPatchBuilder
 *  com.intellij.openapi.diff.impl.patch.UnifiedDiffWriter
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vcs.FilePath
 *  com.intellij.openapi.vcs.changes.ByteBackedContentRevision
 *  com.intellij.openapi.vcs.changes.Change
 *  com.intellij.openapi.vcs.changes.CommitContext
 *  com.intellij.openapi.vcs.changes.ContentRevision
 *  com.intellij.openapi.vcs.changes.CurrentContentRevision
 *  com.intellij.openapi.vcs.changes.SimpleContentRevision
 *  com.intellij.openapi.vcs.changes.patch.BlobIndexUtil
 *  com.intellij.openapi.vcs.changes.patch.CreatePatchCommitExecutor$DefaultPatchBuilder
 *  com.intellij.openapi.vcs.changes.patch.GitPatchWriter
 *  com.intellij.openapi.vcs.changes.patch.PatchWriter
 *  com.intellij.openapi.vcs.history.VcsRevisionNumber
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.openapi.vfs.VirtualFileUtil
 *  com.intellij.openapi.vfs.limits.FileSizeLimit
 *  com.intellij.vcs.commit.CommitWorkflowUi
 *  com.intellij.vcsUtil.VcsUtil
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.io.CloseableKt
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.Dispatchers
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.vcs;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.vcs.CodeChangeService;
import com.android.tools.idea.studiobot.DiffInfo;
import com.android.tools.idea.studiobot.FileChange;
import com.android.tools.idea.studiobot.LegacyDiffInfoKt;
import com.google.studiobot.agentsdk.permissions.AiExcludeService;
import com.intellij.openapi.application.CoroutinesKt;
import com.intellij.openapi.components.ComponentManager;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.components.ServicesKt;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.diff.impl.patch.BinaryFilePatch;
import com.intellij.openapi.diff.impl.patch.FilePatch;
import com.intellij.openapi.diff.impl.patch.IdeaTextPatchBuilder;
import com.intellij.openapi.diff.impl.patch.UnifiedDiffWriter;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vcs.FilePath;
import com.intellij.openapi.vcs.changes.ByteBackedContentRevision;
import com.intellij.openapi.vcs.changes.Change;
import com.intellij.openapi.vcs.changes.CommitContext;
import com.intellij.openapi.vcs.changes.ContentRevision;
import com.intellij.openapi.vcs.changes.CurrentContentRevision;
import com.intellij.openapi.vcs.changes.SimpleContentRevision;
import com.intellij.openapi.vcs.changes.patch.BlobIndexUtil;
import com.intellij.openapi.vcs.changes.patch.CreatePatchCommitExecutor;
import com.intellij.openapi.vcs.changes.patch.GitPatchWriter;
import com.intellij.openapi.vcs.changes.patch.PatchWriter;
import com.intellij.openapi.vcs.history.VcsRevisionNumber;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.openapi.vfs.VirtualFileUtil;
import com.intellij.openapi.vfs.limits.FileSizeLimit;
import com.intellij.vcs.commit.CommitWorkflowUi;
import com.intellij.vcsUtil.VcsUtil;
import java.io.Closeable;
import java.io.File;
import java.io.InputStream;
import java.io.StringWriter;
import java.io.Writer;
import java.lang.invoke.LambdaMetafactory;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Iterator;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CancellationException;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.io.CloseableKt;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.Dispatchers;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Service(value={Service.Level.PROJECT})
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000L\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u001e\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\r\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0010\u0012\n\u0002\b\u0004\b\u0007\u0018\u0000 )2\u00020\u0001:\u0003'()B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\"\u0010\b\u001a\b\u0012\u0004\u0012\u00020\n0\t2\f\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\r0\fH\u0086@\u00a2\u0006\u0002\u0010\u000eJ\u0014\u0010\u000f\u001a\b\u0012\u0004\u0012\u00020\r0\t2\u0006\u0010\u0010\u001a\u00020\u0011J\u0014\u0010\u0012\u001a\b\u0012\u0004\u0012\u00020\r0\t2\u0006\u0010\u0010\u001a\u00020\u0011J\u001c\u0010\u0013\u001a\b\u0012\u0004\u0012\u00020\n0\t2\u0006\u0010\u0010\u001a\u00020\u0011H\u0086@\u00a2\u0006\u0002\u0010\u0014J\u001c\u0010\u0015\u001a\u00020\u00072\f\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\r0\tH\u0086@\u00a2\u0006\u0002\u0010\u0016J0\u0010\u0017\u001a\u00020\u00072\f\u0010\u0018\u001a\b\u0012\u0004\u0012\u00020\n0\t2\b\b\u0002\u0010\u0019\u001a\u00020\u00072\b\b\u0002\u0010\u001a\u001a\u00020\u0007H\u0086@\u00a2\u0006\u0002\u0010\u001bJ0\u0010\u001c\u001a\b\u0012\u0004\u0012\u00020\r0\t2\f\u0010\u0018\u001a\b\u0012\u0004\u0012\u00020\n0\t2\b\b\u0002\u0010\u0019\u001a\u00020\u00072\b\b\u0002\u0010\u001a\u001a\u00020\u0007H\u0002J\u001c\u0010\u001d\u001a\b\u0012\u0004\u0012\u00020\r0\t2\f\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\r0\tH\u0002J\u0016\u0010\u001e\u001a\u00020\u001f2\f\u0010 \u001a\b\u0012\u0004\u0012\u00020!0\tH\u0002J\u0018\u0010\"\u001a\u00020\u00072\u0006\u0010#\u001a\u00020\u00072\u0006\u0010$\u001a\u00020\u0007H\u0002J\u000e\u0010%\u001a\u00020\u0007*\u0004\u0018\u00010&H\u0002R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006*"}, d2={"Lcom/android/studio/ml/vcs/CodeChangeService;", "", "project", "Lcom/intellij/openapi/project/Project;", "<init>", "(Lcom/intellij/openapi/project/Project;)V", "sessionId", "", "fromChanges", "", "Lcom/android/tools/idea/studiobot/FileChange;", "changes", "", "Lcom/intellij/openapi/vcs/changes/Change;", "(Ljava/util/Collection;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "getChanges", "commitWorkflowUi", "Lcom/intellij/vcs/commit/CommitWorkflowUi;", "getAllowedChanges", "getIncludedFileChanges", "(Lcom/intellij/vcs/commit/CommitWorkflowUi;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "buildDiff", "(Ljava/util/List;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "buildDiffFromFileChanges", "fileChanges", "beforeRevisionName", "afterRevisionName", "(Ljava/util/List;Ljava/lang/String;Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "toVcsChanges", "constrainBinaryChanges", "sanitizePatches", "", "patches", "Lcom/intellij/openapi/diff/impl/patch/FilePatch;", "getIndexHeader", "beforeHash", "afterHash", "getSha1", "", "FilteringPatchWriter", "ConstrainedBinaryRevision", "Companion", "aiplugin.core.aicore"})
@StabilityInferred(parameters=0)
@SourceDebugExtension(value={"SMAP\nCodeChangeService.kt\nKotlin\n*S Kotlin\n*F\n+ 1 CodeChangeService.kt\ncom/android/studio/ml/vcs/CodeChangeService\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,269:1\n1586#2:270\n1661#2,3:271\n777#2:274\n873#2:275\n874#2:277\n1586#2:278\n1661#2,3:279\n1#3:276\n*S KotlinDebug\n*F\n+ 1 CodeChangeService.kt\ncom/android/studio/ml/vcs/CodeChangeService\n*L\n97#1:270\n97#1:271,3\n105#1:274\n105#1:275\n105#1:277\n191#1:278\n191#1:279,3\n*E\n"})
public final class CodeChangeService {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Project project;
    @NotNull
    private final String sessionId;
    public static final int $stable = 8;

    public CodeChangeService(@NotNull Project project2) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        this.project = project2;
        String string = UUID.randomUUID().toString();
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toString(...)");
        this.sessionId = string;
    }

    @Nullable
    public final Object fromChanges(@NotNull Collection<? extends Change> changes, @NotNull Continuation<? super List<FileChange>> $completion) {
        return BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super List<? extends FileChange>>, Object>(changes, this, null){
            int label;
            private /* synthetic */ Object L$0;
            final /* synthetic */ Collection<Change> $changes;
            final /* synthetic */ CodeChangeService this$0;
            {
                this.$changes = $changes;
                this.this$0 = $receiver;
                super(2, $completion);
            }

            /*
             * WARNING - void declaration
             */
            public final Object invokeSuspend(Object object) {
                IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        void $this$mapNotNullTo$iv$iv;
                        void $this$mapNotNull$iv;
                        ResultKt.throwOnFailure((Object)object);
                        CoroutineScope $this$withContext = (CoroutineScope)this.L$0;
                        Iterable iterable = this.$changes;
                        CodeChangeService codeChangeService = this.this$0;
                        boolean $i$f$mapNotNull = false;
                        void var6_6 = $this$mapNotNull$iv;
                        Collection destination$iv$iv = new ArrayList<E>();
                        boolean $i$f$mapNotNullTo = false;
                        void $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
                        boolean $i$f$forEach = false;
                        Iterator<T> iterator = $this$forEach$iv$iv$iv.iterator();
                        while (iterator.hasNext()) {
                            FileChange fileChange;
                            FilePath file2;
                            T element$iv$iv$iv;
                            T element$iv$iv = element$iv$iv$iv = iterator.next();
                            boolean bl = false;
                            Change change = (Change)element$iv$iv;
                            boolean bl2 = false;
                            ContentRevision contentRevision = change.getAfterRevision();
                            if (contentRevision == null) {
                                contentRevision = change.getBeforeRevision();
                            }
                            Object object2 = file2 = contentRevision != null ? contentRevision.getFile() : null;
                            if (file2 == null) {
                                boolean $i$f$thisLogger = false;
                                Logger logger = Logger.getInstance(CoroutineScope.class);
                                Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                                logger.error("Change has no revision file: " + change);
                                fileChange = null;
                            } else {
                                VirtualFile virtualFile2 = change.getVirtualFile();
                                if (virtualFile2 == null) {
                                    virtualFile2 = LocalFileSystem.getInstance().findFileByPath(file2.getPath());
                                }
                                VirtualFile vf = virtualFile2;
                                Path path2 = Paths.get(file2.getPath(), new String[0]);
                                ContentRevision contentRevision2 = change.getBeforeRevision();
                                String originalContent = contentRevision2 != null ? contentRevision2.getContent() : null;
                                ContentRevision contentRevision3 = change.getAfterRevision();
                                String newContent = contentRevision3 != null ? contentRevision3.getContent() : null;
                                DiffInfo diffInfo = LegacyDiffInfoKt.getDiffInfo$default(originalContent, newContent, 0, 4, null);
                                String string = CodeChangeService.access$getSessionId$p(codeChangeService);
                                Intrinsics.checkNotNull((Object)path2);
                                fileChange = new FileChange(string, path2, vf, diffInfo, change.getBeforeRevision() == null, change.getAfterRevision() == null);
                            }
                            if (fileChange == null) continue;
                            FileChange it$iv$iv = fileChange;
                            boolean bl3 = false;
                            destination$iv$iv.add(it$iv$iv);
                        }
                        return (List)destination$iv$iv;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                var var3_3 = new /* invalid duplicate definition of identical inner class */;
                var3_3.L$0 = value;
                return (Continuation)var3_3;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super List<FileChange>> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), $completion);
    }

    /*
     * WARNING - void declaration
     */
    @NotNull
    public final List<Change> getChanges(@NotNull CommitWorkflowUi commitWorkflowUi) {
        void $this$mapTo$iv$iv;
        void $this$map$iv;
        Intrinsics.checkNotNullParameter((Object)commitWorkflowUi, (String)"commitWorkflowUi");
        Iterable iterable = commitWorkflowUi.getIncludedUnversionedFiles();
        Collection collection = commitWorkflowUi.getIncludedChanges();
        boolean $i$f$map = false;
        void var4_5 = $this$map$iv;
        Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        boolean $i$f$mapTo = false;
        for (Object item$iv$iv : $this$mapTo$iv$iv) {
            void it;
            FilePath filePath = (FilePath)item$iv$iv;
            Collection collection2 = destination$iv$iv;
            boolean bl = false;
            collection2.add(new Change(null, (ContentRevision)new CurrentContentRevision((FilePath)it)));
        }
        return CollectionsKt.plus((Collection)collection, (Iterable)((List)destination$iv$iv));
    }

    /*
     * WARNING - void declaration
     */
    @NotNull
    public final List<Change> getAllowedChanges(@NotNull CommitWorkflowUi commitWorkflowUi) {
        void $this$filterTo$iv$iv;
        Intrinsics.checkNotNullParameter((Object)commitWorkflowUi, (String)"commitWorkflowUi");
        Iterable $this$filter$iv = this.getChanges(commitWorkflowUi);
        boolean $i$f$filter = false;
        Iterable iterable = $this$filter$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterTo = false;
        for (Object element$iv$iv : $this$filterTo$iv$iv) {
            Change it = (Change)element$iv$iv;
            boolean bl = false;
            AiExcludeService $this$getAllowedChanges_u24lambda_u241_u240 = AiExcludeService.Companion.getInstance(this.project);
            boolean bl2 = false;
            boolean bl3 = !CodeChangeService.getAllowedChanges$isRevisionExcluded($this$getAllowedChanges_u24lambda_u241_u240, it.getBeforeRevision()) && !CodeChangeService.getAllowedChanges$isRevisionExcluded($this$getAllowedChanges_u24lambda_u241_u240, it.getAfterRevision());
            if (!bl3) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        return (List)destination$iv$iv;
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object getIncludedFileChanges(@NotNull CommitWorkflowUi var1_1, @NotNull Continuation<? super List<FileChange>> $completion) {
        if (!($completion instanceof getIncludedFileChanges.1)) ** GOTO lbl-1000
        var8_3 = $completion;
        if ((var8_3.label & -2147483648) != 0) {
            var8_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ CodeChangeService this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.getIncludedFileChanges(null, (Continuation<? super List<FileChange>>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var9_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                includedChanges = commitWorkflowUi.getIncludedChanges();
                unversionedFiles = commitWorkflowUi.getIncludedUnversionedFiles();
                $continuation.L$0 = unversionedFiles;
                $continuation.label = 1;
                v0 = this.fromChanges(includedChanges, (Continuation<? super List<FileChange>>)$continuation);
                if (v0 == var9_5) {
                    return var9_5;
                }
                ** GOTO lbl24
            }
            case 1: {
                unversionedFiles = (List)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl24:
                // 2 sources

                fileChanges = (List)v0;
                $continuation.L$0 = fileChanges;
                $continuation.label = 2;
                v1 = BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super List<? extends FileChange>>, Object>((List<? extends FilePath>)unversionedFiles, this, null){
                    Object L$1;
                    Object L$2;
                    Object L$3;
                    Object L$4;
                    Object L$5;
                    int label;
                    private /* synthetic */ Object L$0;
                    final /* synthetic */ List<FilePath> $unversionedFiles;
                    final /* synthetic */ CodeChangeService this$0;
                    {
                        this.$unversionedFiles = $unversionedFiles;
                        this.this$0 = $receiver;
                        super(2, $completion);
                    }

                    /*
                     * Unable to fully structure code
                     */
                    public final Object invokeSuspend(Object var1_1) {
                        var24_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                        switch (this.label) {
                            case 0: {
                                ResultKt.throwOnFailure((Object)var1_1);
                                $this$withContext = (CoroutineScope)this.L$0;
                                var3_4 = this.$unversionedFiles;
                                var4_5 = this.this$0;
                                $i$f$mapNotNull = false;
                                var6_7 = $this$mapNotNull$iv;
                                destination$iv$iv = new ArrayList<E>();
                                $i$f$mapNotNullTo = false;
                                $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
                                $i$f$forEach = false;
                                var11_12 = $this$forEach$iv$iv$iv.iterator();
lbl15:
                                // 3 sources

                                while (var11_12.hasNext()) {
                                    element$iv$iv = element$iv$iv$iv = var11_12.next();
                                    $i$a$-forEach-CollectionsKt___CollectionsKt$mapNotNullTo$1$iv$iv = false;
                                    filePath = (FilePath)element$iv$iv;
                                    $i$a$-mapNotNull-CodeChangeService$getIncludedFileChanges$unversionedFileChanges$1$1 = false;
                                    vf = filePath.getVirtualFile();
                                    if (vf != null) ** GOTO lbl28
                                    $i$f$thisLogger = false;
                                    v0 = Logger.getInstance(CoroutineScope.class);
                                    Intrinsics.checkNotNullExpressionValue((Object)v0, (String)"getInstance(...)");
                                    v0.error("Unversioned file has no virtual file: " + filePath);
                                    v1 = null;
                                    ** GOTO lbl71
lbl28:
                                    // 1 sources

                                    path = VirtualFileUtil.toNioPathOrNull((VirtualFile)vf);
                                    if (path != null) ** GOTO lbl36
                                    $i$f$thisLogger = false;
                                    v2 = Logger.getInstance(CoroutineScope.class);
                                    Intrinsics.checkNotNullExpressionValue((Object)v2, (String)"getInstance(...)");
                                    v2.error("Unversioned file has no NIO path: " + vf);
                                    v1 = null;
                                    ** GOTO lbl71
lbl36:
                                    // 1 sources

                                    this.L$0 = $this$withContext;
                                    this.L$1 = var4_5;
                                    this.L$2 = destination$iv$iv;
                                    this.L$3 = var11_12;
                                    this.L$4 = vf;
                                    this.L$5 = path;
                                    this.label = 1;
                                    v3 = CoroutinesKt.readAction((Function0)(Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, invokeSuspend$lambda$0$0(com.intellij.openapi.vfs.VirtualFile ), ()Lcom/intellij/openapi/editor/Document;)((VirtualFile)vf), (Continuation)this);
                                    if (v3 == var24_2) {
                                        return var24_2;
                                    }
                                    ** GOTO lbl62
                                }
                                break;
                            }
                            case 1: {
                                $i$f$mapNotNull = false;
                                $i$f$mapNotNullTo = false;
                                $i$f$forEach = false;
                                $i$a$-forEach-CollectionsKt___CollectionsKt$mapNotNullTo$1$iv$iv = false;
                                $i$a$-mapNotNull-CodeChangeService$getIncludedFileChanges$unversionedFileChanges$1$1 = false;
                                path = (Path)this.L$5;
                                vf = (VirtualFile)this.L$4;
                                var11_12 = (Iterator<T>)this.L$3;
                                destination$iv$iv = (Collection)this.L$2;
                                var4_5 = (CodeChangeService)this.L$1;
                                $this$withContext = (CoroutineScope)this.L$0;
                                ResultKt.throwOnFailure((Object)$result);
                                v3 = $result;
lbl62:
                                // 2 sources

                                if ((document = (Document)v3) == null) {
                                    $i$f$thisLogger = false;
                                    v4 = Logger.getInstance(CoroutineScope.class);
                                    Intrinsics.checkNotNullExpressionValue((Object)v4, (String)"getInstance(...)");
                                    v4.error("Unversioned file has no document: " + vf);
                                    v1 = null;
                                } else {
                                    diffInfo = LegacyDiffInfoKt.getDiffInfo$default(null, document.getText(), 0, 4, null);
                                    v1 = new FileChange(CodeChangeService.access$getSessionId$p(var4_5), path, vf, diffInfo, true, false, 32, null);
                                }
lbl71:
                                // 4 sources

                                if (v1 == null) ** GOTO lbl15
                                it$iv$iv = v1;
                                $i$a$-let-CollectionsKt___CollectionsKt$mapNotNullTo$1$1$iv$iv = false;
                                destination$iv$iv.add(it$iv$iv);
                                ** GOTO lbl15
                            }
                        }
                        return (List)destination$iv$iv;
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                        var var3_3 = new /* invalid duplicate definition of identical inner class */;
                        var3_3.L$0 = value;
                        return (Continuation)var3_3;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super List<FileChange>> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }

                    private static final Document invokeSuspend$lambda$0$0(VirtualFile $vf) {
                        return VirtualFileUtil.findDocument((VirtualFile)$vf);
                    }
                }), (Continuation)$continuation);
                if (v1 == var9_5) {
                    return var9_5;
                }
                ** GOTO lbl35
            }
            case 2: {
                fileChanges = (List)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v1 = $result;
lbl35:
                // 2 sources

                unversionedFileChanges = (List)v1;
                return CollectionsKt.plus((Collection)fileChanges, (Iterable)unversionedFileChanges);
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object buildDiff(@NotNull List<? extends Change> var1_1, @NotNull Continuation<? super String> $completion) {
        if (!($completion instanceof buildDiff.1)) ** GOTO lbl-1000
        var4_3 = $completion;
        if ((var4_3.label & -2147483648) != 0) {
            var4_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ CodeChangeService this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.buildDiff(null, (Continuation<? super String>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var5_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.label = 1;
                v0 = BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super String>, Object>(this, (List<? extends Change>)changes, null){
                    int label;
                    final /* synthetic */ CodeChangeService this$0;
                    final /* synthetic */ List<Change> $changes;
                    {
                        this.this$0 = $receiver;
                        this.$changes = $changes;
                        super(2, $completion);
                    }

                    /*
                     * WARNING - void declaration
                     */
                    public final Object invokeSuspend(Object object) {
                        IntrinsicsKt.getCOROUTINE_SUSPENDED();
                        switch (this.label) {
                            case 0: {
                                void $this$filterIsInstanceTo$iv$iv;
                                List list;
                                ResultKt.throwOnFailure((Object)object);
                                CommitContext commitContext = new CommitContext();
                                Path path2 = PatchWriter.calculateBaseDirForWritingPatch((Project)CodeChangeService.access$getProject$p(this.this$0), (Collection)this.$changes);
                                Intrinsics.checkNotNullExpressionValue((Object)path2, (String)"calculateBaseDirForWritingPatch(...)");
                                Path baseDir = path2;
                                CreatePatchCommitExecutor.DefaultPatchBuilder builder = new CreatePatchCommitExecutor.DefaultPatchBuilder(CodeChangeService.access$getProject$p(this.this$0));
                                CodeChangeService codeChangeService = this.this$0;
                                List<Change> list2 = this.$changes;
                                List $this$invokeSuspend_u24lambda_u240 = list = CollectionsKt.createListBuilder();
                                boolean $i$a$-buildList-CodeChangeService$buildDiff$2$patches$22 = false;
                                for (Change change : CodeChangeService.access$constrainBinaryChanges(codeChangeService, list2)) {
                                    try {
                                        List list3 = builder.buildPatches(baseDir, (Collection)CollectionsKt.listOf((Object)change), false, true);
                                        Intrinsics.checkNotNullExpressionValue((Object)list3, (String)"buildPatches(...)");
                                        $this$invokeSuspend_u24lambda_u240.addAll(list3);
                                    }
                                    catch (CancellationException e) {
                                        throw e;
                                    }
                                    catch (Throwable e) {
                                        boolean $i$f$thisLogger = false;
                                        Logger logger = Logger.getInstance(List.class);
                                        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                                        Object object2 = change.getVirtualFile();
                                        if (object2 == null || (object2 = object2.getPath()) == null) {
                                            object2 = change;
                                        }
                                        logger.warn("Failed to build patch for " + object2, e);
                                    }
                                }
                                List patches = CollectionsKt.build((List)list);
                                CodeChangeService.access$sanitizePatches(this.this$0, patches);
                                FilteringPatchWriter writer = new FilteringPatchWriter();
                                UnifiedDiffWriter.write((Project)CodeChangeService.access$getProject$p(this.this$0), (Path)baseDir, (Collection)patches, (Writer)writer, (String)"\n", (CommitContext)commitContext, null);
                                Iterable $this$filterIsInstance$iv = patches;
                                boolean $i$f$filterIsInstance = false;
                                Iterable $i$a$-buildList-CodeChangeService$buildDiff$2$patches$22 = $this$filterIsInstance$iv;
                                Collection destination$iv$iv = new ArrayList<E>();
                                boolean $i$f$filterIsInstanceTo = false;
                                for (T element$iv$iv : $this$filterIsInstanceTo$iv$iv) {
                                    if (!(element$iv$iv instanceof BinaryFilePatch)) continue;
                                    destination$iv$iv.add(element$iv$iv);
                                }
                                for (BinaryFilePatch patch : (List)destination$iv$iv) {
                                    GitPatchWriter.writeGitHeader((Writer)writer, (Path)baseDir, (FilePatch)((FilePatch)patch), (String)"\n");
                                    writer.write(CodeChangeService.access$getIndexHeader(this.this$0, CodeChangeService.access$getSha1(this.this$0, patch.getBeforeContent()), CodeChangeService.access$getSha1(this.this$0, patch.getAfterContent())));
                                    writer.write("\n");
                                }
                                return writer.toString();
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super String> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (Continuation)$continuation);
                if (v0 == var5_5) {
                    return var5_5;
                }
                ** GOTO lbl20
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl20:
                // 2 sources

                Intrinsics.checkNotNullExpressionValue((Object)v0, (String)"withContext(...)");
                return v0;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    @Nullable
    public final Object buildDiffFromFileChanges(@NotNull List<FileChange> fileChanges, @NotNull String beforeRevisionName, @NotNull String afterRevisionName, @NotNull Continuation<? super String> $completion) {
        return this.buildDiff(this.toVcsChanges(fileChanges, beforeRevisionName, afterRevisionName), $completion);
    }

    public static /* synthetic */ Object buildDiffFromFileChanges$default(CodeChangeService codeChangeService, List list, String string, String string2, Continuation continuation, int n, Object object) {
        if ((n & 2) != 0) {
            string = "original";
        }
        if ((n & 4) != 0) {
            string2 = "new";
        }
        return codeChangeService.buildDiffFromFileChanges(list, string, string2, (Continuation<? super String>)continuation);
    }

    /*
     * WARNING - void declaration
     */
    private final List<Change> toVcsChanges(List<FileChange> fileChanges, String beforeRevisionName, String afterRevisionName) {
        void $this$mapTo$iv$iv;
        Iterable $this$map$iv = fileChanges;
        boolean $i$f$map = false;
        Iterable iterable = $this$map$iv;
        Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        boolean $i$f$mapTo = false;
        for (Object item$iv$iv : $this$mapTo$iv$iv) {
            SimpleContentRevision simpleContentRevision;
            SimpleContentRevision before;
            void fc;
            FileChange fileChange = (FileChange)item$iv$iv;
            Collection collection = destination$iv$iv;
            boolean bl = false;
            if (fc.getOriginalContent() == null && fc.getNewContent() == null) {
                throw new IllegalArgumentException("Both original and new content are null for " + fc.getPath());
            }
            if (fc.getOriginalContent() != null) {
                String it;
                boolean bl2 = false;
                v0 = new SimpleContentRevision(it, VcsUtil.getFilePath((File)fc.getPath().toFile()), beforeRevisionName);
            } else {
                v0 = before = null;
            }
            if (fc.getNewContent() != null) {
                String it;
                boolean bl3 = false;
                simpleContentRevision = new SimpleContentRevision(it, VcsUtil.getFilePath((File)fc.getPath().toFile()), afterRevisionName);
            } else {
                simpleContentRevision = null;
            }
            SimpleContentRevision after2 = simpleContentRevision;
            collection.add(new Change((ContentRevision)before, (ContentRevision)after2));
        }
        return (List)destination$iv$iv;
    }

    static /* synthetic */ List toVcsChanges$default(CodeChangeService codeChangeService, List list, String string, String string2, int n, Object object) {
        if ((n & 2) != 0) {
            string = "original";
        }
        if ((n & 4) != 0) {
            string2 = "new";
        }
        return codeChangeService.toVcsChanges(list, string, string2);
    }

    private final List<Change> constrainBinaryChanges(List<? extends Change> changes) {
        List result2 = null;
        Iterator iterator = ((Iterable)changes).iterator();
        int n = 0;
        while (iterator.hasNext()) {
            int index = n++;
            Change change = (Change)iterator.next();
            ContentRevision afterRevision = change.getAfterRevision();
            if (!(afterRevision instanceof ByteBackedContentRevision) || !IdeaTextPatchBuilder.isBinaryRevision((ContentRevision)afterRevision)) continue;
            if (result2 == null) {
                result2 = new ArrayList(changes);
            }
            result2.set(index, new Change(change.getBeforeRevision(), (ContentRevision)new ConstrainedBinaryRevision((ByteBackedContentRevision)afterRevision), change.getFileStatus()));
        }
        List list = result2;
        if (list == null) {
            list = changes;
        }
        return list;
    }

    private final void sanitizePatches(List<? extends FilePatch> patches) {
        for (FilePatch filePatch : patches) {
            filePatch.setBeforeVersionId(null);
            filePatch.setAfterVersionId(null);
        }
    }

    private final String getIndexHeader(String beforeHash, String afterHash) {
        return "index " + beforeHash + ".." + afterHash;
    }

    private final String getSha1(byte[] $this$getSha1) {
        String string;
        if ($this$getSha1 == null) {
            String string2 = BlobIndexUtil.NOT_COMMITTED_HASH;
            string = string2;
            Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"NOT_COMMITTED_HASH");
        } else {
            String string3 = BlobIndexUtil.getSha1((byte[])$this$getSha1);
            string = string3;
            Intrinsics.checkNotNullExpressionValue((Object)string3, (String)"getSha1(...)");
        }
        return string;
    }

    private static final boolean getAllowedChanges$isRevisionExcluded(AiExcludeService $this$getAllowedChanges_u24isRevisionExcluded, ContentRevision revision) {
        boolean bl;
        ContentRevision contentRevision = revision;
        if (contentRevision != null && (contentRevision = contentRevision.getFile()) != null) {
            ContentRevision it = contentRevision;
            boolean bl2 = false;
            Path path2 = Paths.get(it.getPath(), new String[0]);
            Intrinsics.checkNotNullExpressionValue((Object)path2, (String)"get(...)");
            bl = $this$getAllowedChanges_u24isRevisionExcluded.isFileExcluded(path2);
        } else {
            bl = false;
        }
        return bl;
    }

    public static final /* synthetic */ String access$getSessionId$p(CodeChangeService $this) {
        return $this.sessionId;
    }

    public static final /* synthetic */ Project access$getProject$p(CodeChangeService $this) {
        return $this.project;
    }

    public static final /* synthetic */ List access$constrainBinaryChanges(CodeChangeService $this, List changes) {
        return $this.constrainBinaryChanges(changes);
    }

    public static final /* synthetic */ void access$sanitizePatches(CodeChangeService $this, List patches) {
        $this.sanitizePatches(patches);
    }

    public static final /* synthetic */ String access$getIndexHeader(CodeChangeService $this, String beforeHash, String afterHash) {
        return $this.getIndexHeader(beforeHash, afterHash);
    }

    public static final /* synthetic */ String access$getSha1(CodeChangeService $this, byte[] $receiver) {
        return $this.getSha1($receiver);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u000e\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u0007\u00a8\u0006\b"}, d2={"Lcom/android/studio/ml/vcs/CodeChangeService$Companion;", "", "<init>", "()V", "getInstance", "Lcom/android/studio/ml/vcs/CodeChangeService;", "project", "Lcom/intellij/openapi/project/Project;", "aiplugin.core.aicore"})
    @SourceDebugExtension(value={"SMAP\nCodeChangeService.kt\nKotlin\n*S Kotlin\n*F\n+ 1 CodeChangeService.kt\ncom/android/studio/ml/vcs/CodeChangeService$Companion\n+ 2 services.kt\ncom/intellij/openapi/components/ServicesKt\n*L\n1#1,269:1\n30#2,2:270\n*S KotlinDebug\n*F\n+ 1 CodeChangeService.kt\ncom/android/studio/ml/vcs/CodeChangeService$Companion\n*L\n266#1:270,2\n*E\n"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final CodeChangeService getInstance(@NotNull Project project2) {
            Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
            ComponentManager $this$service$iv = (ComponentManager)project2;
            boolean $i$f$service = false;
            Class<CodeChangeService> serviceClass$iv = CodeChangeService.class;
            Object object = $this$service$iv.getService(serviceClass$iv);
            if (object == null) {
                throw ServicesKt.serviceNotFoundError((ComponentManager)$this$service$iv, serviceClass$iv);
            }
            return (CodeChangeService)object;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0012\n\u0000\b\u0002\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0001\u00a2\u0006\u0004\b\u0003\u0010\u0004J\n\u0010\u0005\u001a\u0004\u0018\u00010\u0006H\u0016J\b\u0010\u0007\u001a\u00020\bH\u0016J\b\u0010\t\u001a\u00020\nH\u0016J\n\u0010\u000b\u001a\u0004\u0018\u00010\fH\u0016R\u000e\u0010\u0002\u001a\u00020\u0001X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\r"}, d2={"Lcom/android/studio/ml/vcs/CodeChangeService$ConstrainedBinaryRevision;", "Lcom/intellij/openapi/vcs/changes/ByteBackedContentRevision;", "delegate", "<init>", "(Lcom/intellij/openapi/vcs/changes/ByteBackedContentRevision;)V", "getContent", "", "getFile", "Lcom/intellij/openapi/vcs/FilePath;", "getRevisionNumber", "Lcom/intellij/openapi/vcs/history/VcsRevisionNumber;", "getContentAsBytes", "", "aiplugin.core.aicore"})
    @SourceDebugExtension(value={"SMAP\nCodeChangeService.kt\nKotlin\n*S Kotlin\n*F\n+ 1 CodeChangeService.kt\ncom/android/studio/ml/vcs/CodeChangeService$ConstrainedBinaryRevision\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,269:1\n1#2:270\n*E\n"})
    private static final class ConstrainedBinaryRevision
    implements ByteBackedContentRevision {
        @NotNull
        private final ByteBackedContentRevision delegate;

        public ConstrainedBinaryRevision(@NotNull ByteBackedContentRevision delegate) {
            Intrinsics.checkNotNullParameter((Object)delegate, (String)"delegate");
            this.delegate = delegate;
        }

        @Nullable
        public String getContent() {
            return this.delegate.getContent();
        }

        @NotNull
        public FilePath getFile() {
            FilePath filePath = this.delegate.getFile();
            Intrinsics.checkNotNullExpressionValue((Object)filePath, (String)"getFile(...)");
            return filePath;
        }

        @NotNull
        public VcsRevisionNumber getRevisionNumber() {
            VcsRevisionNumber vcsRevisionNumber = this.delegate.getRevisionNumber();
            Intrinsics.checkNotNullExpressionValue((Object)vcsRevisionNumber, (String)"getRevisionNumber(...)");
            return vcsRevisionNumber;
        }

        /*
         * WARNING - Removed try catching itself - possible behaviour change.
         */
        @Nullable
        public byte[] getContentAsBytes() {
            byte[] byArray;
            VirtualFile virtualFile2 = this.delegate.getFile().getVirtualFile();
            if (virtualFile2 == null) {
                return null;
            }
            VirtualFile file2 = virtualFile2;
            int contentLoadLimit = FileSizeLimit.Companion.getContentLoadLimit(file2.getExtension());
            if (file2.getLength() <= (long)contentLoadLimit) {
                byArray = this.delegate.getContentAsBytes();
            } else {
                Closeable closeable = file2.getInputStream();
                Throwable throwable = null;
                try {
                    InputStream it = (InputStream)closeable;
                    boolean bl = false;
                    byte[] byArray2 = it.readNBytes(contentLoadLimit);
                    byArray = byArray2;
                }
                catch (Throwable throwable2) {
                    throwable = throwable2;
                    throw throwable2;
                }
                finally {
                    CloseableKt.closeFinally((Closeable)closeable, (Throwable)throwable);
                }
            }
            return byArray;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u0002\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0010\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u000e\u00a2\u0006\u0002\n\u0000\u00a8\u0006\n"}, d2={"Lcom/android/studio/ml/vcs/CodeChangeService$FilteringPatchWriter;", "Ljava/io/StringWriter;", "<init>", "()V", "skippingToEndOfLine", "", "write", "", "str", "", "aiplugin.core.aicore"})
    private static final class FilteringPatchWriter
    extends StringWriter {
        private boolean skippingToEndOfLine;

        @Override
        public void write(@NotNull String str) {
            Intrinsics.checkNotNullParameter((Object)str, (String)"str");
            if (StringsKt.startsWith$default((String)str, (String)"IDEA additional info:", (boolean)false, (int)2, null) || StringsKt.startsWith$default((String)str, (String)"Subsystem: ", (boolean)false, (int)2, null) || StringsKt.startsWith$default((String)str, (String)"<+>", (boolean)false, (int)2, null)) {
                this.skippingToEndOfLine = true;
            } else {
                char c = '\n';
                String string = "\\ No newline at end of file";
                if (Intrinsics.areEqual((Object)str, (Object)(c + string + "\n"))) {
                    super.write("\n");
                } else if (this.skippingToEndOfLine) {
                    Character c2 = StringsKt.lastOrNull((CharSequence)str);
                    c = '\n';
                    if (c2 != null && c2.charValue() == c) {
                        this.skippingToEndOfLine = false;
                    }
                } else {
                    super.write(str);
                }
            }
        }
    }
}

