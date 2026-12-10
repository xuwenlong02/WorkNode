/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.UserDataHolder
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.openapi.vfs.VirtualFileUtil
 *  com.intellij.psi.util.CachedValueProvider$Result
 *  com.intellij.psi.util.CachedValuesManager
 *  com.intellij.util.concurrency.annotations.RequiresReadLock
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.aiexclude;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.aiexclude.ExcludePattern;
import com.android.studio.ml.api.AiExcludeServiceImpl;
import com.google.studiobot.agentsdk.permissions.ExcludeFile;
import com.google.studiobot.agentsdk.permissions.ExcludeFileName;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.UserDataHolder;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.openapi.vfs.VirtualFileUtil;
import com.intellij.psi.util.CachedValueProvider;
import com.intellij.psi.util.CachedValuesManager;
import com.intellij.util.concurrency.annotations.RequiresReadLock;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000:\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0004\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0010\r\n\u0000\b\u00c7\u0002\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J*\u0010\t\u001a\b\u0012\u0004\u0012\u00020\u000b0\n2\u0006\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u000f2\n\b\u0002\u0010\u0010\u001a\u0004\u0018\u00010\u0005H\u0007J\u001e\u0010\u0011\u001a\b\u0012\u0004\u0012\u00020\u00120\n2\u0006\u0010\u0013\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u000fH\u0007J\u0014\u0010\u0014\u001a\u00020\u0012*\u00020\u00052\u0006\u0010\u0013\u001a\u00020\rH\u0002J\u0014\u0010\u0015\u001a\b\u0012\u0004\u0012\u00020\u00050\n2\u0006\u0010\u0016\u001a\u00020\u0017R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0005X\u0082T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0007\u001a\u00020\u0005X\u0082T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\b\u001a\u00020\u0005X\u0082T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0018"}, d2={"Lcom/android/studio/ml/aiexclude/ExcludeFileParser;", "", "<init>", "()V", "COMMENT_MARKER", "", "NEGATION_MARKER", "ESCAPE_MARKER", "ESCAPED_NEGATION_MARKER", "getExcludeFilesFor", "", "Lcom/google/studiobot/agentsdk/permissions/ExcludeFile;", "file", "Lcom/intellij/openapi/vfs/VirtualFile;", "project", "Lcom/intellij/openapi/project/Project;", "projectBasePath", "collectPatternsFor", "Lcom/android/studio/ml/aiexclude/ExcludePattern;", "aiExcludeFile", "toExcludePattern", "parseExcludeRules", "fileContents", "", "aiplugin.core.aicore"})
@StabilityInferred(parameters=1)
@SourceDebugExtension(value={"SMAP\nExcludeFileParser.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ExcludeFileParser.kt\ncom/android/studio/ml/aiexclude/ExcludeFileParser\n+ 2 _Arrays.kt\nkotlin/collections/ArraysKt___ArraysKt\n+ 3 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 4 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,105:1\n12021#2,10:106\n14048#2:116\n14049#2:129\n12031#2:130\n672#3,11:117\n1586#3:131\n1661#3,3:132\n777#3:135\n873#3,2:136\n1586#3:138\n1661#3,3:139\n1#4:128\n*S KotlinDebug\n*F\n+ 1 ExcludeFileParser.kt\ncom/android/studio/ml/aiexclude/ExcludeFileParser\n*L\n63#1:106,10\n63#1:116\n63#1:129\n63#1:130\n64#1:117,11\n102#1:131\n102#1:132,3\n102#1:135\n102#1:136,2\n82#1:138\n82#1:139,3\n63#1:128\n*E\n"})
public final class ExcludeFileParser {
    @NotNull
    public static final ExcludeFileParser INSTANCE = new ExcludeFileParser();
    @NotNull
    private static final String COMMENT_MARKER = "#";
    @NotNull
    private static final String NEGATION_MARKER = "!";
    @NotNull
    private static final String ESCAPE_MARKER = "\\";
    @NotNull
    private static final String ESCAPED_NEGATION_MARKER = "\\!";
    public static final int $stable;

    private ExcludeFileParser() {
    }

    /*
     * WARNING - void declaration
     */
    @RequiresReadLock
    @NotNull
    public final List<ExcludeFile> getExcludeFilesFor(@NotNull VirtualFile file2, @NotNull Project project2, @Nullable String projectBasePath) {
        Path path2;
        VirtualFile virtualFile2;
        Intrinsics.checkNotNullParameter((Object)file2, (String)"file");
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        List excludeFiles = new ArrayList();
        if (file2.isDirectory()) {
            virtualFile2 = file2;
        } else {
            virtualFile2 = file2.getParent();
            if (virtualFile2 == null) {
                return CollectionsKt.emptyList();
            }
        }
        VirtualFile dir = virtualFile2;
        while (VirtualFileUtil.toNioPathOrNull((VirtualFile)dir) != null && (AiExcludeServiceImpl.Companion.isFileInProject(dir, project2, projectBasePath) || AiExcludeServiceImpl.Companion.isPathInVcsRoot(((Object)path2).toString(), project2))) {
            List list;
            if (dir.getChildren() != null) {
                void $this$mapNotNullTo$iv$iv;
                VirtualFile[] $this$mapNotNull$iv;
                boolean $i$f$mapNotNull = false;
                VirtualFile[] virtualFileArray = $this$mapNotNull$iv;
                Collection destination$iv$iv = new ArrayList();
                boolean $i$f$mapNotNullTo = false;
                void $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
                boolean $i$f$forEach = false;
                int n = ((void)$this$forEach$iv$iv$iv).length;
                for (int j = 0; j < n; ++j) {
                    ExcludeFile excludeFile;
                    Object v1;
                    void file3;
                    block11: {
                        void element$iv$iv$iv;
                        void element$iv$iv = element$iv$iv$iv = $this$forEach$iv$iv$iv[j];
                        boolean bl = false;
                        file3 = element$iv$iv;
                        boolean bl2 = false;
                        Iterable $this$singleOrNull$iv = (Iterable)ExcludeFileName.getEntries();
                        boolean $i$f$singleOrNull = false;
                        Object single$iv = null;
                        boolean found$iv = false;
                        for (Object element$iv : $this$singleOrNull$iv) {
                            ExcludeFileName it = (ExcludeFileName)((Object)element$iv);
                            boolean bl3 = false;
                            if (!Intrinsics.areEqual((Object)it.getFileName(), (Object)file3.getName())) continue;
                            if (found$iv) {
                                v1 = null;
                                break block11;
                            }
                            single$iv = element$iv;
                            found$iv = true;
                        }
                        v1 = !found$iv ? null : single$iv;
                    }
                    if ((ExcludeFileName)v1 == null) {
                        excludeFile = null;
                    } else {
                        ExcludeFileName matchingExcludeFileName;
                        Intrinsics.checkNotNull((Object)file3);
                        excludeFile = new ExcludeFile((VirtualFile)file3, matchingExcludeFileName);
                    }
                    if (excludeFile == null) continue;
                    ExcludeFile it$iv$iv = excludeFile;
                    boolean bl = false;
                    destination$iv$iv.add(it$iv$iv);
                }
                list = (List)destination$iv$iv;
            } else {
                list = CollectionsKt.emptyList();
            }
            List excludeFilesInThisDir = list;
            excludeFiles.addAll(excludeFilesInThisDir);
            if (dir.getParent() == null) break;
        }
        return excludeFiles;
    }

    public static /* synthetic */ List getExcludeFilesFor$default(ExcludeFileParser excludeFileParser, VirtualFile virtualFile2, Project project2, String string, int n, Object object) {
        if ((n & 4) != 0) {
            string = project2.getBasePath();
        }
        return excludeFileParser.getExcludeFilesFor(virtualFile2, project2, string);
    }

    @RequiresReadLock
    @NotNull
    public final List<ExcludePattern> collectPatternsFor(@NotNull VirtualFile aiExcludeFile, @NotNull Project project2) {
        Intrinsics.checkNotNullParameter((Object)aiExcludeFile, (String)"aiExcludeFile");
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Document document = VirtualFileUtil.findDocument((VirtualFile)aiExcludeFile);
        if (document == null) {
            return CollectionsKt.emptyList();
        }
        Document document2 = document;
        Object object = CachedValuesManager.getManager((Project)project2).getCachedValue((UserDataHolder)document2, () -> ExcludeFileParser.collectPatternsFor$lambda$0(document2, aiExcludeFile));
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"getCachedValue(...)");
        return (List)object;
    }

    private final ExcludePattern toExcludePattern(String $this$toExcludePattern, VirtualFile aiExcludeFile) {
        String string = aiExcludeFile.getParent().getPath();
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getPath(...)");
        String directoryPath = string;
        boolean isNegated = StringsKt.startsWith$default((String)$this$toExcludePattern, (String)NEGATION_MARKER, (boolean)false, (int)2, null);
        boolean startsWithEscapedBang = StringsKt.startsWith$default((String)$this$toExcludePattern, (String)ESCAPED_NEGATION_MARKER, (boolean)false, (int)2, null);
        String cleanedString = isNegated ? StringsKt.removePrefix((String)$this$toExcludePattern, (CharSequence)NEGATION_MARKER) : (startsWithEscapedBang ? StringsKt.removePrefix((String)$this$toExcludePattern, (CharSequence)ESCAPE_MARKER) : $this$toExcludePattern);
        return new ExcludePattern(directoryPath, cleanedString, isNegated);
    }

    /*
     * WARNING - void declaration
     */
    @NotNull
    public final List<String> parseExcludeRules(@NotNull CharSequence fileContents) {
        void $this$filterTo$iv$iv;
        String it;
        Iterable $this$mapTo$iv$iv;
        Intrinsics.checkNotNullParameter((Object)fileContents, (String)"fileContents");
        Iterable $this$map$iv = StringsKt.lines((CharSequence)fileContents);
        boolean $i$f$map = false;
        Iterable iterable = $this$map$iv;
        Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        boolean $i$f$mapTo = false;
        for (Object item$iv$iv : $this$mapTo$iv$iv) {
            String string = (String)item$iv$iv;
            Collection collection = destination$iv$iv;
            boolean bl = false;
            collection.add(((Object)StringsKt.trim((CharSequence)it)).toString());
        }
        Iterable $this$filter$iv = (List)destination$iv$iv;
        boolean $i$f$filter = false;
        $this$mapTo$iv$iv = $this$filter$iv;
        destination$iv$iv = new ArrayList();
        boolean $i$f$filterTo = false;
        for (Object element$iv$iv : $this$filterTo$iv$iv) {
            it = (String)element$iv$iv;
            boolean bl = false;
            if (!(((CharSequence)it).length() > 0 && !StringsKt.startsWith$default((String)it, (String)COMMENT_MARKER, (boolean)false, (int)2, null))) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        return (List)destination$iv$iv;
    }

    /*
     * WARNING - void declaration
     */
    private static final CachedValueProvider.Result collectPatternsFor$lambda$0(Document $document, VirtualFile $aiExcludeFile) {
        void $this$mapTo$iv$iv;
        CharSequence charSequence = $document.getCharsSequence();
        Intrinsics.checkNotNullExpressionValue((Object)charSequence, (String)"getCharsSequence(...)");
        List<String> ruleLines = INSTANCE.parseExcludeRules(charSequence);
        Iterable $this$map$iv = ruleLines;
        boolean $i$f$map = false;
        Iterable iterable = $this$map$iv;
        Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        boolean $i$f$mapTo = false;
        for (Object item$iv$iv : $this$mapTo$iv$iv) {
            void str;
            String string = (String)item$iv$iv;
            Collection collection = destination$iv$iv;
            boolean bl = false;
            collection.add(INSTANCE.toExcludePattern((String)str, $aiExcludeFile));
        }
        List rules = (List)destination$iv$iv;
        Object[] objectArray = new Object[]{$document};
        return new CachedValueProvider.Result((Object)rules, objectArray);
    }
}

