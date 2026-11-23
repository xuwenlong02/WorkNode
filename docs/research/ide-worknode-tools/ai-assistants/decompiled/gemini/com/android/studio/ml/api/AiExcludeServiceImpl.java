/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.github.benmanes.caffeine.cache.Cache
 *  com.github.benmanes.caffeine.cache.Caffeine
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.ActionsKt
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.editor.EditorFactory
 *  com.intellij.openapi.editor.event.DocumentEvent
 *  com.intellij.openapi.editor.event.DocumentListener
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.roots.ProjectFileIndex
 *  com.intellij.openapi.vcs.changes.ChangeListManager
 *  com.intellij.openapi.vfs.JarFileSystem
 *  com.intellij.openapi.vfs.VfsUtil
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.openapi.vfs.VirtualFileManager
 *  com.intellij.openapi.vfs.VirtualFileSystem
 *  com.intellij.openapi.vfs.VirtualFileUtil
 *  com.intellij.openapi.vfs.newvfs.ArchiveFileSystem
 *  com.intellij.openapi.vfs.newvfs.BulkFileListener
 *  com.intellij.openapi.vfs.newvfs.events.VFileEvent
 *  com.intellij.psi.search.GlobalSearchScope
 *  com.intellij.util.concurrency.annotations.RequiresReadLock
 *  com.intellij.util.messages.MessageBusConnection
 *  com.intellij.util.messages.Topic
 *  com.intellij.vcsUtil.VcsUtil
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.collections.CollectionsKt
 *  kotlin.comparisons.ComparisonsKt
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.api;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.AiExcludeEvent;
import com.android.studio.ml.MetricsReporter;
import com.android.studio.ml.aiexclude.ExcludeFileParser;
import com.android.studio.ml.aiexclude.ExcludePattern;
import com.android.studio.ml.aiexclude.PathPatternMatcher;
import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import com.google.studiobot.agentsdk.permissions.AiExcludeService;
import com.google.studiobot.agentsdk.permissions.AiExcludeServiceKt;
import com.google.studiobot.agentsdk.permissions.ExcludeFile;
import com.google.studiobot.agentsdk.permissions.ExcludeFileName;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.ActionsKt;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.editor.EditorFactory;
import com.intellij.openapi.editor.event.DocumentEvent;
import com.intellij.openapi.editor.event.DocumentListener;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.roots.ProjectFileIndex;
import com.intellij.openapi.vcs.changes.ChangeListManager;
import com.intellij.openapi.vfs.JarFileSystem;
import com.intellij.openapi.vfs.VfsUtil;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.openapi.vfs.VirtualFileManager;
import com.intellij.openapi.vfs.VirtualFileSystem;
import com.intellij.openapi.vfs.VirtualFileUtil;
import com.intellij.openapi.vfs.newvfs.ArchiveFileSystem;
import com.intellij.openapi.vfs.newvfs.BulkFileListener;
import com.intellij.openapi.vfs.newvfs.events.VFileEvent;
import com.intellij.psi.search.GlobalSearchScope;
import com.intellij.util.concurrency.annotations.RequiresReadLock;
import com.intellij.util.messages.MessageBusConnection;
import com.intellij.util.messages.Topic;
import com.intellij.vcsUtil.VcsUtil;
import java.nio.file.Path;
import java.util.Collection;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.collections.CollectionsKt;
import kotlin.comparisons.ComparisonsKt;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Service(value={Service.Level.PROJECT})
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000J\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0006\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0006\b\u0007\u0018\u0000 \u001e2\u00020\u00012\u00020\u0002:\u0001\u001eB\u0019\u0012\u0006\u0010\u0003\u001a\u00020\u0004\u0012\b\u0010\u0005\u001a\u0004\u0018\u00010\u0006\u00a2\u0006\u0004\b\u0007\u0010\bB\u0011\b\u0016\u0012\u0006\u0010\u0003\u001a\u00020\u0004\u00a2\u0006\u0004\b\u0007\u0010\tJ\b\u0010\f\u001a\u00020\rH\u0016J\u0010\u0010\u0014\u001a\u00020\u00152\u0006\u0010\u0016\u001a\u00020\u0017H\u0016J\u0010\u0010\u0014\u001a\u00020\u00152\u0006\u0010\u0016\u001a\u00020\u0010H\u0016J\u0010\u0010\u0018\u001a\u00020\u00192\u0006\u0010\u0016\u001a\u00020\u0010H\u0016J\u0010\u0010\u0018\u001a\u00020\u00192\u0006\u0010\u0016\u001a\u00020\u0017H\u0016J\u0016\u0010\u001a\u001a\b\u0012\u0004\u0012\u00020\u00130\u00122\u0006\u0010\u0016\u001a\u00020\u0010H\u0017J\u0016\u0010\u001a\u001a\b\u0012\u0004\u0012\u00020\u00130\u00122\u0006\u0010\u0016\u001a\u00020\u0017H\u0016J\u0012\u0010\u001b\u001a\u0004\u0018\u00010\u00172\u0006\u0010\u001c\u001a\u00020\u0010H\u0002J\u001e\u0010\u001a\u001a\b\u0012\u0004\u0012\u00020\u00130\u00122\u0006\u0010\u001c\u001a\u00020\u00102\u0006\u0010\u001d\u001a\u00020\u0017H\u0003R\u000e\u0010\u0003\u001a\u00020\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0013\u0010\u0005\u001a\u0004\u0018\u00010\u0006\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000bRf\u0010\u000e\u001aZ\u0012\f\u0012\n \u0011*\u0004\u0018\u00010\u00100\u0010\u0012\u0018\u0012\u0016\u0012\u0004\u0012\u00020\u0013 \u0011*\n\u0012\u0004\u0012\u00020\u0013\u0018\u00010\u00120\u0012 \u0011*,\u0012\f\u0012\n \u0011*\u0004\u0018\u00010\u00100\u0010\u0012\u0018\u0012\u0016\u0012\u0004\u0012\u00020\u0013 \u0011*\n\u0012\u0004\u0012\u00020\u0013\u0018\u00010\u00120\u0012\u0018\u00010\u000f0\u000fX\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u001f"}, d2={"Lcom/android/studio/ml/api/AiExcludeServiceImpl;", "Lcom/google/studiobot/agentsdk/permissions/AiExcludeService;", "Lcom/intellij/openapi/Disposable;", "project", "Lcom/intellij/openapi/project/Project;", "projectBasePath", "", "<init>", "(Lcom/intellij/openapi/project/Project;Ljava/lang/String;)V", "(Lcom/intellij/openapi/project/Project;)V", "getProjectBasePath", "()Ljava/lang/String;", "dispose", "", "exclusionStatusCache", "Lcom/github/benmanes/caffeine/cache/Cache;", "Ljava/nio/file/Path;", "kotlin.jvm.PlatformType", "", "Lcom/google/studiobot/agentsdk/permissions/ExcludeFile;", "isFileExcluded", "", "file", "Lcom/intellij/openapi/vfs/VirtualFile;", "getExclusionStatus", "Lcom/google/studiobot/agentsdk/permissions/AiExcludeService$ExclusionStatus;", "getBlockingFiles", "getFirstVirtualFileAncestor", "path", "virtualFileAncestor", "Companion", "aiplugin.core.aicore"})
@StabilityInferred(parameters=0)
@SourceDebugExtension(value={"SMAP\nAiExcludeServiceImpl.kt\nKotlin\n*S Kotlin\n*F\n+ 1 AiExcludeServiceImpl.kt\ncom/android/studio/ml/api/AiExcludeServiceImpl\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 3 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,280:1\n1#2:281\n1068#3:282\n1807#3,3:283\n*S KotlinDebug\n*F\n+ 1 AiExcludeServiceImpl.kt\ncom/android/studio/ml/api/AiExcludeServiceImpl\n*L\n217#1:282\n140#1:283,3\n*E\n"})
public final class AiExcludeServiceImpl
implements AiExcludeService,
Disposable {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Project project;
    @Nullable
    private final String projectBasePath;
    private final Cache<Path, List<ExcludeFile>> exclusionStatusCache;
    public static final int $stable = 8;

    public AiExcludeServiceImpl(@NotNull Project project2, @Nullable String projectBasePath) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        this.project = project2;
        this.projectBasePath = projectBasePath;
        this.exclusionStatusCache = Caffeine.newBuilder().maximumSize(100L).build();
        MessageBusConnection messageBusConnection = ApplicationManager.getApplication().getMessageBus().connect((Disposable)this);
        Topic topic = VirtualFileManager.VFS_CHANGES;
        Intrinsics.checkNotNullExpressionValue((Object)topic, (String)"VFS_CHANGES");
        messageBusConnection.subscribe(topic, (Object)new BulkFileListener(){

            public void after(List<? extends VFileEvent> events) {
                Intrinsics.checkNotNullParameter(events, (String)"events");
                for (VFileEvent vFileEvent : events) {
                    Path path2;
                    VirtualFile virtualFile2;
                    if (vFileEvent.getFile() == null) continue;
                    if (AiExcludeServiceKt.isAiExcludeFile(virtualFile2)) {
                        exclusionStatusCache.invalidateAll();
                        continue;
                    }
                    if (VirtualFileUtil.toNioPathOrNull((VirtualFile)virtualFile2) == null) {
                        return;
                    }
                    exclusionStatusCache.invalidate((Object)path2);
                }
            }
        });
        EditorFactory.getInstance().getEventMulticaster().addDocumentListener(new DocumentListener(){

            public void documentChanged(DocumentEvent event) {
                VirtualFile file2;
                Intrinsics.checkNotNullParameter((Object)event, (String)"event");
                if (project.isDisposed()) {
                    return;
                }
                VirtualFile virtualFile2 = file2 = FileDocumentManager.getInstance().getFile(event.getDocument());
                boolean bl = virtualFile2 != null ? AiExcludeServiceKt.isAiExcludeFile(virtualFile2) : false;
                if (bl) {
                    exclusionStatusCache.invalidateAll();
                }
            }
        }, (Disposable)this);
    }

    @Nullable
    public final String getProjectBasePath() {
        return this.projectBasePath;
    }

    public AiExcludeServiceImpl(@NotNull Project project2) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        this(project2, project2.getBasePath());
    }

    public void dispose() {
        this.exclusionStatusCache.invalidateAll();
    }

    @Override
    public boolean isFileExcluded(@NotNull VirtualFile file2) {
        Intrinsics.checkNotNullParameter((Object)file2, (String)"file");
        return this.getExclusionStatus(file2) != AiExcludeService.ExclusionStatus.ALLOWED;
    }

    @Override
    public boolean isFileExcluded(@NotNull Path file2) {
        Intrinsics.checkNotNullParameter((Object)file2, (String)"file");
        return this.getExclusionStatus(file2) != AiExcludeService.ExclusionStatus.ALLOWED;
    }

    @Override
    @NotNull
    public AiExcludeService.ExclusionStatus getExclusionStatus(@NotNull Path file2) {
        Intrinsics.checkNotNullParameter((Object)file2, (String)"file");
        VirtualFile virtualFile2 = this.getFirstVirtualFileAncestor(file2);
        if (virtualFile2 == null) {
            return AiExcludeService.ExclusionStatus.NOT_IN_PROJECT_OR_VCS;
        }
        VirtualFile virtualFileAncestor = virtualFile2;
        AiExcludeService.ExclusionStatus status2 = (AiExcludeService.ExclusionStatus)((Object)ActionsKt.runReadAction(() -> AiExcludeServiceImpl.getExclusionStatus$lambda$0(virtualFileAncestor, this, file2)));
        if (status2 != AiExcludeService.ExclusionStatus.ALLOWED) {
            MetricsReporter.Companion.getInstance().logAiExcludeEvent(new AiExcludeEvent(null, null, null, null, 15, null));
        }
        return status2;
    }

    @Override
    @NotNull
    public AiExcludeService.ExclusionStatus getExclusionStatus(@NotNull VirtualFile file2) {
        Path path2;
        Intrinsics.checkNotNullParameter((Object)file2, (String)"file");
        VirtualFileSystem virtualFileSystem = file2.getFileSystem();
        Intrinsics.checkNotNullExpressionValue((Object)virtualFileSystem, (String)"getFileSystem(...)");
        VirtualFileSystem fs = virtualFileSystem;
        if (fs instanceof ArchiveFileSystem) {
            VirtualFile virtualFile2 = ((ArchiveFileSystem)fs).getLocalByEntry(file2);
            v2 = virtualFile2 != null ? VirtualFileUtil.toNioPathOrNull((VirtualFile)virtualFile2) : null;
        } else {
            v2 = path2 = VirtualFileUtil.toNioPathOrNull((VirtualFile)file2);
        }
        if (path2 == null) {
            return AiExcludeService.ExclusionStatus.NOT_IN_PROJECT_OR_VCS;
        }
        return this.getExclusionStatus(path2);
    }

    @Override
    @RequiresReadLock
    @NotNull
    public List<ExcludeFile> getBlockingFiles(@NotNull Path file2) {
        Intrinsics.checkNotNullParameter((Object)file2, (String)"file");
        if (!this.isFileExcluded(file2)) {
            return CollectionsKt.emptyList();
        }
        VirtualFile virtualFile2 = this.getFirstVirtualFileAncestor(file2);
        if (virtualFile2 == null) {
            return CollectionsKt.emptyList();
        }
        VirtualFile virtualFileAncestor = virtualFile2;
        return this.getBlockingFiles(file2, virtualFileAncestor);
    }

    @Override
    @NotNull
    public List<ExcludeFile> getBlockingFiles(@NotNull VirtualFile file2) {
        Iterable<Path> iterable;
        block3: {
            block2: {
                Intrinsics.checkNotNullParameter((Object)file2, (String)"file");
                iterable = VirtualFileUtil.toNioPathOrNull((VirtualFile)file2);
                if (iterable == null) break block2;
                Path it = iterable;
                boolean bl = false;
                List<ExcludeFile> list = this.getBlockingFiles(it);
                iterable = list;
                if (list != null) break block3;
            }
            iterable = CollectionsKt.emptyList();
        }
        return iterable;
    }

    private final VirtualFile getFirstVirtualFileAncestor(Path path2) {
        Path ancestorPath = path2;
        VirtualFile vf;
        while ((vf = VfsUtil.findFile((Path)ancestorPath, (boolean)false)) == null) {
            if (ancestorPath.getParent() != null) continue;
            return null;
        }
        return vf;
    }

    @RequiresReadLock
    private final List<ExcludeFile> getBlockingFiles(Path path2, VirtualFile virtualFileAncestor) {
        List cachedValue;
        List list = cachedValue = (List)this.exclusionStatusCache.getIfPresent((Object)path2);
        if (list != null) {
            return list;
        }
        List<ExcludeFile> excludeFiles = ExcludeFileParser.INSTANCE.getExcludeFilesFor(virtualFileAncestor, this.project, this.projectBasePath);
        Iterable $this$sortedBy$iv = excludeFiles;
        boolean $i$f$sortedBy = false;
        List sortedExcludeFiles = CollectionsKt.sortedWith((Iterable)$this$sortedBy$iv, (Comparator)new Comparator(){

            public final int compare(T a, T b) {
                ExcludeFile it = (ExcludeFile)a;
                boolean bl = false;
                Comparable comparable = Integer.valueOf(it.getVirtualFile().getPath().length());
                it = (ExcludeFile)b;
                Comparable comparable2 = comparable;
                bl = false;
                return ComparisonsKt.compareValues((Comparable)comparable2, (Comparable)Integer.valueOf(it.getVirtualFile().getPath().length()));
            }
        });
        Set blockingFiles = new LinkedHashSet();
        for (ExcludeFile excludeFile : sortedExcludeFiles) {
            List<ExcludePattern> patterns = ExcludeFileParser.INSTANCE.collectPatternsFor(excludeFile.getVirtualFile(), this.project);
            for (ExcludePattern pattern : patterns) {
                if (pattern.getNegated() && blockingFiles.isEmpty() || !pattern.getNegated() && blockingFiles.contains(excludeFile)) continue;
                String string = ((Object)path2).toString();
                String string2 = path2.getFileSystem().getSeparator();
                Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"getSeparator(...)");
                if (!PathPatternMatcher.INSTANCE.matches(StringsKt.replace$default((String)string, (String)string2, (String)"/", (boolean)false, (int)4, null), pattern)) continue;
                if (pattern.getNegated()) {
                    blockingFiles.clear();
                    continue;
                }
                blockingFiles.add(excludeFile);
            }
        }
        List list2 = CollectionsKt.toList((Iterable)blockingFiles);
        this.exclusionStatusCache.put((Object)path2, (Object)list2);
        return list2;
    }

    private static final AiExcludeService.ExclusionStatus getExclusionStatus$lambda$0(VirtualFile $virtualFileAncestor, AiExcludeServiceImpl this$0, Path $file) {
        AiExcludeService.ExclusionStatus exclusionStatus;
        boolean inProject = Companion.isFileInProject($virtualFileAncestor, this$0.project, this$0.projectBasePath);
        if (!inProject && !Companion.isPathInVcsRoot(((Object)$file).toString(), this$0.project)) {
            exclusionStatus = AiExcludeService.ExclusionStatus.NOT_IN_PROJECT_OR_VCS;
        } else {
            List<ExcludeFile> blockingFiles = this$0.getBlockingFiles($file, $virtualFileAncestor);
            if (blockingFiles.isEmpty()) {
                exclusionStatus = AiExcludeService.ExclusionStatus.ALLOWED;
            } else {
                boolean blockedByAiExcludeFile;
                block13: {
                    Iterable $this$any$iv = blockingFiles;
                    boolean $i$f$any = false;
                    if ($this$any$iv instanceof Collection && ((Collection)$this$any$iv).isEmpty()) {
                        v1 = false;
                    } else {
                        for (Object element$iv : $this$any$iv) {
                            ExcludeFile it = (ExcludeFile)element$iv;
                            boolean bl = false;
                            if (!(switch (WhenMappings.$EnumSwitchMapping$0[it.getFileName().ordinal()]) {
                                case 1 -> true;
                                case 2 -> false;
                                default -> throw new NoWhenBranchMatchedException();
                            })) continue;
                            v1 = true;
                            break block13;
                        }
                        v1 = blockedByAiExcludeFile = false;
                    }
                }
                if (blockedByAiExcludeFile) {
                    exclusionStatus = AiExcludeService.ExclusionStatus.EXCLUDED_BY_AIEXCLUDE;
                } else {
                    boolean isIgnoredByVcs = ChangeListManager.getInstance((Project)this$0.project).isIgnoredFile($virtualFileAncestor);
                    exclusionStatus = inProject && !isIgnoredByVcs ? AiExcludeService.ExclusionStatus.ALLOWED : AiExcludeService.ExclusionStatus.EXCLUDED_BY_GITIGNORE;
                }
            }
        }
        return exclusionStatus;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0003\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J$\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\t2\n\b\u0002\u0010\n\u001a\u0004\u0018\u00010\u000bH\u0007J\u0018\u0010\f\u001a\u00020\u00052\u0006\u0010\r\u001a\u00020\u000b2\u0006\u0010\b\u001a\u00020\tH\u0007\u00a8\u0006\u000e"}, d2={"Lcom/android/studio/ml/api/AiExcludeServiceImpl$Companion;", "", "<init>", "()V", "isFileInProject", "", "virtualFile", "Lcom/intellij/openapi/vfs/VirtualFile;", "project", "Lcom/intellij/openapi/project/Project;", "projectBasePath", "", "isPathInVcsRoot", "path", "aiplugin.core.aicore"})
    public static final class Companion {
        private Companion() {
        }

        @RequiresReadLock
        public final boolean isFileInProject(@NotNull VirtualFile virtualFile2, @NotNull Project project2, @Nullable String projectBasePath) {
            Intrinsics.checkNotNullParameter((Object)virtualFile2, (String)"virtualFile");
            Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
            if (projectBasePath != null) {
                String string = virtualFile2.getPath();
                Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getPath(...)");
                if (StringsKt.startsWith$default((String)string, (String)projectBasePath, (boolean)false, (int)2, null) && !ApplicationManager.getApplication().isUnitTestMode()) {
                    return true;
                }
            }
            ProjectFileIndex projectFileIndex = ProjectFileIndex.getInstance((Project)project2);
            Intrinsics.checkNotNullExpressionValue((Object)projectFileIndex, (String)"getInstance(...)");
            ProjectFileIndex fileIndex = projectFileIndex;
            if (fileIndex.isInProject(virtualFile2)) {
                return true;
            }
            GlobalSearchScope globalSearchScope = GlobalSearchScope.allScope((Project)project2);
            Intrinsics.checkNotNullExpressionValue((Object)globalSearchScope, (String)"allScope(...)");
            GlobalSearchScope searchScope = globalSearchScope;
            if (searchScope.contains(virtualFile2)) {
                return true;
            }
            VirtualFile jarRoot = JarFileSystem.getInstance().getJarRootForLocalFile(virtualFile2);
            return jarRoot != null && fileIndex.isInProject(jarRoot);
        }

        public static /* synthetic */ boolean isFileInProject$default(Companion companion, VirtualFile virtualFile2, Project project2, String string, int n, Object object) {
            if ((n & 4) != 0) {
                string = project2.getBasePath();
            }
            return companion.isFileInProject(virtualFile2, project2, string);
        }

        @RequiresReadLock
        public final boolean isPathInVcsRoot(@NotNull String path2, @NotNull Project project2) {
            Intrinsics.checkNotNullParameter((Object)path2, (String)"path");
            Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
            return VcsUtil.isFileUnderVcs((Project)project2, (String)path2);
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class WhenMappings {
        public static final /* synthetic */ int[] $EnumSwitchMapping$0;

        static {
            int[] nArray = new int[ExcludeFileName.values().length];
            try {
                nArray[ExcludeFileName.AIEXCLUDE.ordinal()] = 1;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            try {
                nArray[ExcludeFileName.GITIGNORE.ordinal()] = 2;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            $EnumSwitchMapping$0 = nArray;
        }
    }
}

