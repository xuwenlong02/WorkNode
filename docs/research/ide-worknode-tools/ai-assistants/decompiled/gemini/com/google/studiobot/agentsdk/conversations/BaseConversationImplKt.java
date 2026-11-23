/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.annotation.VisibleForTesting
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.studiobot.agentsdk.conversations;

import androidx.annotation.VisibleForTesting;
import com.google.studiobot.datamodel.skills.Skill;
import java.util.List;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\u0010\n\u0000\n\u0002\u0010\u000e\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\u001a\u0014\u0010\u0000\u001a\u0004\u0018\u00010\u0001*\b\u0012\u0004\u0012\u00020\u00030\u0002H\u0001\u00a8\u0006\u0004"}, d2={"toText", "", "", "Lcom/google/studiobot/datamodel/skills/Skill;", "aiplugin.v2.agent-sdk"})
public final class BaseConversationImplKt {
    @VisibleForTesting
    @Nullable
    public static final String toText(@NotNull List<Skill> $this$toText) {
        Intrinsics.checkNotNullParameter($this$toText, (String)"<this>");
        if ($this$toText.isEmpty()) {
            return null;
        }
        return CollectionsKt.joinToString$default((Iterable)$this$toText, (CharSequence)"\n", null, null, (int)0, null, BaseConversationImplKt::toText$lambda$0, (int)30, null);
    }

    private static final CharSequence toText$lambda$0(Skill skill) {
        Intrinsics.checkNotNullParameter((Object)skill, (String)"skill");
        return StringsKt.trimIndent((String)("\n        <skill>\n            <name>" + skill.getFrontmatter().getName() + "</name>\n            <description>" + skill.getFrontmatter().getDescription() + "</description>\n            <path>" + skill.getLocation() + "</path>\n        </skill>\n        "));
    }
}

