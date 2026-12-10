/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.android.tools.idea.flags.StudioFlags
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 */
package com.android.studio.ml.aida;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.aida.AidaBackendFlags;
import com.android.tools.idea.flags.StudioFlags;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001c\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\b\n\u0002\b\u0004\n\u0002\u0010\u000b\n\u0002\b\u0005\b\u0007\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\b\u0010\u0004\u001a\u00020\u0005H\u0016J\b\u0010\u0006\u001a\u00020\u0005H\u0016J\b\u0010\u0007\u001a\u00020\u0005H\u0016J\b\u0010\b\u001a\u00020\u0005H\u0016J\b\u0010\t\u001a\u00020\nH\u0016J\b\u0010\u000b\u001a\u00020\nH\u0016J\b\u0010\f\u001a\u00020\nH\u0016J\b\u0010\r\u001a\u00020\u0005H\u0016J\b\u0010\u000e\u001a\u00020\u0005H\u0016\u00a8\u0006\u000f"}, d2={"Lcom/android/studio/ml/aida/AidaBackendFlagsImpl;", "Lcom/android/studio/ml/aida/AidaBackendFlags;", "<init>", "()V", "completionsPerHour", "", "conversationsPerHour", "generationsPerHour", "generationCandidateCount", "isCesTelemetryEnabled", "", "isFileContextForCompletionEnabled", "isLastActionHistoryEnabled", "chatModelInputTokenLimit", "chatModelOutputTokenLimit", "aiplugin.android"})
@StabilityInferred(parameters=1)
public final class AidaBackendFlagsImpl
implements AidaBackendFlags {
    public static final int $stable;

    @Override
    public int completionsPerHour() {
        Object object = StudioFlags.STUDIOBOT_COMPLETIONS_PER_HOUR.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return ((Number)object).intValue();
    }

    @Override
    public int conversationsPerHour() {
        Object object = StudioFlags.STUDIOBOT_CONVERSATIONS_PER_HOUR.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return ((Number)object).intValue();
    }

    @Override
    public int generationsPerHour() {
        Object object = StudioFlags.STUDIOBOT_GENERATIONS_PER_HOUR.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return ((Number)object).intValue();
    }

    @Override
    public int generationCandidateCount() {
        Object object = StudioFlags.STUDIOBOT_GENERATION_CANDIDATE_COUNT.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return ((Number)object).intValue();
    }

    @Override
    public boolean isCesTelemetryEnabled() {
        Object object = StudioFlags.STUDIOBOT_INLINE_CODE_COMPLETION_CES_TELEMETRY_ENABLED.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }

    @Override
    public boolean isFileContextForCompletionEnabled() {
        Object object = StudioFlags.STUDIOBOT_INLINE_CODE_COMPLETION_FILE_CONTEXT_ENABLED.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }

    @Override
    public boolean isLastActionHistoryEnabled() {
        Object object = StudioFlags.STUDIOBOT_INLINE_CODE_COMPLETION_INCLUDES_LAST_ACTION.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }

    @Override
    public int chatModelInputTokenLimit() {
        Object object = StudioFlags.STUDIOBOT_CHAT_MODEL_INPUT_TOKEN_LIMIT.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return ((Number)object).intValue();
    }

    @Override
    public int chatModelOutputTokenLimit() {
        Object object = StudioFlags.STUDIOBOT_CHAT_MODEL_OUTPUT_TOKEN_LIMIT.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return ((Number)object).intValue();
    }
}

