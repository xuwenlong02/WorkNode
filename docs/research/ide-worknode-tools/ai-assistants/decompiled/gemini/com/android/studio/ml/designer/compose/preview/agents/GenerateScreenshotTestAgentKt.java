/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.SetsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.designer.compose.preview.agents;

import com.android.studio.ml.designer.compose.preview.agents.GenerateScreenshotTestAgentV1Tool;
import com.google.aiplugin.agents.AgentTool;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Set;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.collections.SetsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\f\n\u0000\n\u0002\u0010\"\n\u0002\u0018\u0002\n\u0000\u001a\u001e\u0010\u0000\u001a\f\u0012\b\u0012\u0006\u0012\u0002\b\u00030\u00020\u0001*\f\u0012\b\u0012\u0006\u0012\u0002\b\u00030\u00020\u0001\u00a8\u0006\u0003"}, d2={"withGenerateScreenshotTestAgentTool", "", "Lcom/google/aiplugin/agents/AgentTool;", "aiplugin.android"})
@SourceDebugExtension(value={"SMAP\nGenerateScreenshotTestAgent.kt\nKotlin\n*S Kotlin\n*F\n+ 1 GenerateScreenshotTestAgent.kt\ncom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgentKt\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,127:1\n777#2:128\n873#2,2:129\n*S KotlinDebug\n*F\n+ 1 GenerateScreenshotTestAgent.kt\ncom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgentKt\n*L\n126#1:128\n126#1:129,2\n*E\n"})
public final class GenerateScreenshotTestAgentKt {
    /*
     * WARNING - void declaration
     */
    @NotNull
    public static final Set<AgentTool<?>> withGenerateScreenshotTestAgentTool(@NotNull Set<? extends AgentTool<?>> $this$withGenerateScreenshotTestAgentTool) {
        void $this$filterTo$iv$iv;
        Intrinsics.checkNotNullParameter($this$withGenerateScreenshotTestAgentTool, (String)"<this>");
        Iterable $this$filter$iv = $this$withGenerateScreenshotTestAgentTool;
        boolean $i$f$filter = false;
        Iterable iterable = $this$filter$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterTo = false;
        for (Object element$iv$iv : $this$filterTo$iv$iv) {
            AgentTool it = (AgentTool)element$iv$iv;
            boolean bl = false;
            if (!(!(it instanceof GenerateScreenshotTestAgentV1Tool))) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        return SetsKt.plus((Set)CollectionsKt.toSet((Iterable)((List)destination$iv$iv)), (Iterable)SetsKt.setOf((Object)new GenerateScreenshotTestAgentV1Tool()));
    }
}

