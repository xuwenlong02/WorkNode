/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.fileEditor.FileEditor
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.fileEditor.impl.EditorHistoryManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.prompts;

import com.android.studio.ml.bot.StudioBotFlags;
import com.google.aiplugin.agents.AgentContextProvider;
import com.intellij.openapi.fileEditor.FileEditor;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.fileEditor.impl.EditorHistoryManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0012\u0010\u0004\u001a\u0004\u0018\u00010\u00052\u0006\u0010\u0006\u001a\u00020\u0007H\u0016\u00a8\u0006\b"}, d2={"Lcom/google/aiplugin/agents/prompts/IdeStateContextProvider;", "Lcom/google/aiplugin/agents/AgentContextProvider;", "<init>", "()V", "getContext", "", "project", "Lcom/intellij/openapi/project/Project;", "aiplugin.agents.agents-core"})
@SourceDebugExtension(value={"SMAP\nIdeStateContextProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 IdeStateContextProvider.kt\ncom/google/aiplugin/agents/prompts/IdeStateContextProvider\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,49:1\n832#2:50\n862#2,2:51\n1#3:53\n*S KotlinDebug\n*F\n+ 1 IdeStateContextProvider.kt\ncom/google/aiplugin/agents/prompts/IdeStateContextProvider\n*L\n30#1:50\n30#1:51,2\n*E\n"})
public final class IdeStateContextProvider
implements AgentContextProvider {
    /*
     * WARNING - void declaration
     */
    @Override
    @Nullable
    public String getContext(@NotNull Project project2) {
        StringBuilder stringBuilder;
        void $this$filterNotTo$iv$iv;
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        if (StudioBotFlags.Companion.getInstance().isIdeHistoryEventsInContext()) {
            return null;
        }
        FileEditor fileEditor = FileEditorManager.getInstance((Project)project2).getSelectedEditor();
        VirtualFile currentFile = fileEditor != null ? fileEditor.getFile() : null;
        Iterable $this$filterNot$iv = EditorHistoryManager.Companion.getInstance(project2).getFileList();
        boolean $i$f$filterNot = false;
        Iterable iterable = $this$filterNot$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterNotTo = false;
        for (Object element$iv$iv : $this$filterNotTo$iv$iv) {
            VirtualFile it = (VirtualFile)element$iv$iv;
            boolean bl = false;
            if (Intrinsics.areEqual((Object)it, (Object)currentFile)) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        List recentFiles = CollectionsKt.take((Iterable)((List)destination$iv$iv), (int)10);
        List usedFiles = new ArrayList();
        usedFiles.addAll(recentFiles);
        VirtualFile virtualFile2 = currentFile;
        if (virtualFile2 != null) {
            VirtualFile it = virtualFile2;
            boolean bl = false;
            usedFiles.add(it);
        }
        StringBuilder $this$getContext_u24lambda_u242 = stringBuilder = new StringBuilder();
        boolean bl = false;
        VirtualFile virtualFile3 = currentFile;
        if (virtualFile3 != null) {
            VirtualFile it = virtualFile3;
            boolean bl2 = false;
            $this$getContext_u24lambda_u242.append("The user is currently editing the file at " + currentFile.getPath() + "\n");
        }
        if (!((Collection)recentFiles).isEmpty()) {
            $this$getContext_u24lambda_u242.append("The user has recently edited the following files:\n");
            for (VirtualFile file2 : recentFiles) {
                $this$getContext_u24lambda_u242.append(file2.getPath());
                $this$getContext_u24lambda_u242.append("\n");
            }
        }
        return stringBuilder.toString();
    }
}

