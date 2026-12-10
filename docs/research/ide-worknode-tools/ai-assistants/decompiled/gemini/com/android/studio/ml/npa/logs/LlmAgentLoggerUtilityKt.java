/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.npa.logs;

import com.android.studio.ml.npa.logs.PromptUtilsKt;
import com.android.tools.idea.studiobot.prompts.Prompt;
import com.intellij.openapi.project.Project;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000 \n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\u001a\"\u0010\u0000\u001a\u00020\u00012\u0006\u0010\u0002\u001a\u00020\u00032\b\u0010\u0004\u001a\u0004\u0018\u00010\u00052\u0006\u0010\u0006\u001a\u00020\u0005H\u0000\u001a\"\u0010\u0007\u001a\u00020\u00012\u0006\u0010\u0002\u001a\u00020\u00032\b\u0010\u0004\u001a\u0004\u0018\u00010\u00052\u0006\u0010\u0006\u001a\u00020\u0005H\u0000\u001a(\u0010\b\u001a\b\u0012\u0004\u0012\u00020\n0\t2\u0006\u0010\u0002\u001a\u00020\u00032\b\u0010\u0004\u001a\u0004\u0018\u00010\u00052\u0006\u0010\u0006\u001a\u00020\u0005H\u0000\u00a8\u0006\u000b"}, d2={"generateLogMessageForModelCallStart", "", "project", "Lcom/intellij/openapi/project/Project;", "from", "Lcom/android/tools/idea/studiobot/prompts/Prompt;", "to", "generateLogMessageForModelCallEnd", "calculatePromptDelta", "", "Lcom/android/tools/idea/studiobot/prompts/Prompt$Message;", "aiplugin.android"})
@SourceDebugExtension(value={"SMAP\nLlmAgentLoggerUtility.kt\nKotlin\n*S Kotlin\n*F\n+ 1 LlmAgentLoggerUtility.kt\ncom/android/studio/ml/npa/logs/LlmAgentLoggerUtilityKt\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,80:1\n777#2:81\n873#2,2:82\n777#2:84\n873#2,2:85\n*S KotlinDebug\n*F\n+ 1 LlmAgentLoggerUtility.kt\ncom/android/studio/ml/npa/logs/LlmAgentLoggerUtilityKt\n*L\n33#1:81\n33#1:82,2\n49#1:84\n49#1:85,2\n*E\n"})
public final class LlmAgentLoggerUtilityKt {
    /*
     * WARNING - void declaration
     */
    @NotNull
    public static final String generateLogMessageForModelCallStart(@NotNull Project project2, @Nullable Prompt from, @NotNull Prompt to) {
        void $this$filterTo$iv$iv;
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)to, (String)"to");
        Iterable $this$filter$iv = LlmAgentLoggerUtilityKt.calculatePromptDelta(project2, from, to);
        boolean $i$f$filter = false;
        Iterable iterable = $this$filter$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterTo = false;
        for (Object element$iv$iv : $this$filterTo$iv$iv) {
            Prompt.Message it = (Prompt.Message)element$iv$iv;
            boolean bl = false;
            if (!(it instanceof Prompt.UserMessage || it instanceof Prompt.FunctionResponseMessage)) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        List filteredMessages = (List)destination$iv$iv;
        return PromptUtilsKt.formatAsPrettyString(filteredMessages);
    }

    /*
     * WARNING - void declaration
     */
    @NotNull
    public static final String generateLogMessageForModelCallEnd(@NotNull Project project2, @Nullable Prompt from, @NotNull Prompt to) {
        void $this$filterTo$iv$iv;
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)to, (String)"to");
        Iterable $this$filter$iv = LlmAgentLoggerUtilityKt.calculatePromptDelta(project2, from, to);
        boolean $i$f$filter = false;
        Iterable iterable = $this$filter$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterTo = false;
        for (Object element$iv$iv : $this$filterTo$iv$iv) {
            Prompt.Message it = (Prompt.Message)element$iv$iv;
            boolean bl = false;
            if (!(it instanceof Prompt.ModelMessage || it instanceof Prompt.FunctionCallMessage)) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        List filteredMessages = (List)destination$iv$iv;
        return PromptUtilsKt.formatAsPrettyString(filteredMessages);
    }

    @NotNull
    public static final List<Prompt.Message> calculatePromptDelta(@NotNull Project project2, @Nullable Prompt from, @NotNull Prompt to) {
        List<Prompt.Message> list;
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)to, (String)"to");
        if (from == null) {
            list = to.getMessages();
        } else {
            List<Prompt.Message> fromMessages = from.getMessages();
            List<Prompt.Message> toMessages = to.getMessages();
            list = toMessages.size() < fromMessages.size() || !Intrinsics.areEqual(toMessages.subList(0, fromMessages.size()), fromMessages) ? to.getMessages() : toMessages.subList(fromMessages.size(), toMessages.size());
        }
        List<Prompt.Message> delta = list;
        return delta;
    }
}

