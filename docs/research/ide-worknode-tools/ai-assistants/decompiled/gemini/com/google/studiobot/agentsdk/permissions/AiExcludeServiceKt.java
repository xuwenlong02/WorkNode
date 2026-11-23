/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 */
package com.google.studiobot.agentsdk.permissions;

import com.google.studiobot.agentsdk.permissions.ExcludeFileName;
import com.intellij.openapi.vfs.VirtualFile;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\f\n\u0000\n\u0002\u0010\u000b\n\u0002\u0018\u0002\n\u0000\u001a\n\u0010\u0000\u001a\u00020\u0001*\u00020\u0002\u00a8\u0006\u0003"}, d2={"isAiExcludeFile", "", "Lcom/intellij/openapi/vfs/VirtualFile;", "aiplugin.v2.agent-runtime"})
@SourceDebugExtension(value={"SMAP\nAiExcludeService.kt\nKotlin\n*S Kotlin\n*F\n+ 1 AiExcludeService.kt\ncom/google/studiobot/agentsdk/permissions/AiExcludeServiceKt\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,106:1\n1586#2:107\n1661#2,3:108\n*S KotlinDebug\n*F\n+ 1 AiExcludeService.kt\ncom/google/studiobot/agentsdk/permissions/AiExcludeServiceKt\n*L\n103#1:107\n103#1:108,3\n*E\n"})
public final class AiExcludeServiceKt {
    /*
     * WARNING - void declaration
     */
    public static final boolean isAiExcludeFile(@NotNull VirtualFile $this$isAiExcludeFile) {
        void $this$mapTo$iv$iv;
        Intrinsics.checkNotNullParameter((Object)$this$isAiExcludeFile, (String)"<this>");
        Iterable $this$map$iv = (Iterable)ExcludeFileName.getEntries();
        boolean $i$f$map = false;
        Iterable iterable = $this$map$iv;
        Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        boolean $i$f$mapTo = false;
        for (Object item$iv$iv : $this$mapTo$iv$iv) {
            void it;
            ExcludeFileName excludeFileName = (ExcludeFileName)((Object)item$iv$iv);
            Collection collection = destination$iv$iv;
            boolean bl = false;
            collection.add(it.getFileName());
        }
        return ((List)destination$iv$iv).contains($this$isAiExcludeFile.getName());
    }
}

