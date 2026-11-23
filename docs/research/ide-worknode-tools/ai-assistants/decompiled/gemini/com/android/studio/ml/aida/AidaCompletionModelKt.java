/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.collections.SetsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.CharDirectionality
 *  kotlin.text.CharsKt
 *  kotlin.text.StringsKt
 *  kotlin.time.DurationKt
 *  kotlin.time.DurationUnit
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.aida;

import java.util.Set;
import kotlin.Metadata;
import kotlin.collections.SetsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.CharDirectionality;
import kotlin.text.CharsKt;
import kotlin.text.StringsKt;
import kotlin.time.DurationKt;
import kotlin.time.DurationUnit;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000&\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\"\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0010\b\n\u0000\u001a\f\u0010\u0006\u001a\u00020\u0007*\u00020\bH\u0002\u001a\u0016\u0010\t\u001a\u00020\b*\u00020\b2\b\b\u0002\u0010\n\u001a\u00020\u000bH\u0000\"\u0010\u0010\u0000\u001a\u00020\u0001X\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010\u0002\"\u0014\u0010\u0003\u001a\b\u0012\u0004\u0012\u00020\u00050\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\f"}, d2={"COMPLETION_DEADLINE", "Lkotlin/time/Duration;", "J", "RTL_DIRECTIONALITY", "", "Lkotlin/text/CharDirectionality;", "hasRtlCharacters", "", "", "ellipsize", "maxSize", "", "aiplugin.core.aicore"})
@SourceDebugExtension(value={"SMAP\nAidaCompletionModel.kt\nKotlin\n*S Kotlin\n*F\n+ 1 AidaCompletionModel.kt\ncom/android/studio/ml/aida/AidaCompletionModelKt\n+ 2 _Strings.kt\nkotlin/text/StringsKt___StringsKt\n*L\n1#1,200:1\n1107#2,2:201\n*S KotlinDebug\n*F\n+ 1 AidaCompletionModel.kt\ncom/android/studio/ml/aida/AidaCompletionModelKt\n*L\n56#1:201,2\n*E\n"})
public final class AidaCompletionModelKt {
    private static final long COMPLETION_DEADLINE = DurationKt.toDuration((int)5, (DurationUnit)DurationUnit.SECONDS);
    @NotNull
    private static final Set<CharDirectionality> RTL_DIRECTIONALITY;

    private static final boolean hasRtlCharacters(String $this$hasRtlCharacters) {
        boolean bl;
        block1: {
            CharSequence $this$any$iv = $this$hasRtlCharacters;
            boolean $i$f$any = false;
            for (int j = 0; j < $this$any$iv.length(); ++j) {
                char element$iv;
                char it = element$iv = $this$any$iv.charAt(j);
                boolean bl2 = false;
                if (!RTL_DIRECTIONALITY.contains(CharsKt.getDirectionality((char)it))) continue;
                bl = true;
                break block1;
            }
            bl = false;
        }
        return bl;
    }

    @NotNull
    public static final String ellipsize(@NotNull String $this$ellipsize, int maxSize) {
        Intrinsics.checkNotNullParameter((Object)$this$ellipsize, (String)"<this>");
        return maxSize < 1 ? "" : ($this$ellipsize.length() <= maxSize ? $this$ellipsize : StringsKt.take((String)$this$ellipsize, (int)(maxSize / 2)) + " \u2026 " + StringsKt.takeLast((String)$this$ellipsize, (int)((maxSize - 1) / 2)));
    }

    public static /* synthetic */ String ellipsize$default(String string, int n, int n2, Object object) {
        if ((n2 & 1) != 0) {
            n = 20;
        }
        return AidaCompletionModelKt.ellipsize(string, n);
    }

    public static final /* synthetic */ long access$getCOMPLETION_DEADLINE$p() {
        return COMPLETION_DEADLINE;
    }

    public static final /* synthetic */ boolean access$hasRtlCharacters(String $receiver) {
        return AidaCompletionModelKt.hasRtlCharacters($receiver);
    }

    static {
        Object[] objectArray = new CharDirectionality[]{CharDirectionality.RIGHT_TO_LEFT, CharDirectionality.RIGHT_TO_LEFT_ARABIC};
        RTL_DIRECTIONALITY = SetsKt.setOf((Object[])objectArray);
    }
}

