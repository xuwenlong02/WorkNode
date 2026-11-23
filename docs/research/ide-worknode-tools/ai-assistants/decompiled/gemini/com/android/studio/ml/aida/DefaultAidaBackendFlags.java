/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  kotlin.Metadata
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.aida;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.aida.AidaBackendFlags;
import kotlin.Metadata;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001c\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\b\n\u0002\b\u0004\n\u0002\u0010\u000b\n\u0002\b\u0005\b\u00c7\u0002\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\b\u0010\u0004\u001a\u00020\u0005H\u0016J\b\u0010\u0006\u001a\u00020\u0005H\u0016J\b\u0010\u0007\u001a\u00020\u0005H\u0016J\b\u0010\b\u001a\u00020\u0005H\u0016J\b\u0010\t\u001a\u00020\nH\u0016J\b\u0010\u000b\u001a\u00020\nH\u0016J\b\u0010\f\u001a\u00020\nH\u0016J\b\u0010\r\u001a\u00020\u0005H\u0016J\b\u0010\u000e\u001a\u00020\u0005H\u0016\u00a8\u0006\u000f"}, d2={"Lcom/android/studio/ml/aida/DefaultAidaBackendFlags;", "Lcom/android/studio/ml/aida/AidaBackendFlags;", "<init>", "()V", "completionsPerHour", "", "conversationsPerHour", "generationsPerHour", "generationCandidateCount", "isCesTelemetryEnabled", "", "isFileContextForCompletionEnabled", "isLastActionHistoryEnabled", "chatModelInputTokenLimit", "chatModelOutputTokenLimit", "aiplugin.core.aicore"})
@StabilityInferred(parameters=1)
public final class DefaultAidaBackendFlags
implements AidaBackendFlags {
    @NotNull
    public static final DefaultAidaBackendFlags INSTANCE = new DefaultAidaBackendFlags();
    public static final int $stable;

    private DefaultAidaBackendFlags() {
    }

    @Override
    public int completionsPerHour() {
        return 36000;
    }

    @Override
    public int conversationsPerHour() {
        return 60;
    }

    @Override
    public int generationsPerHour() {
        return 3600;
    }

    @Override
    public int generationCandidateCount() {
        return 1;
    }

    @Override
    public boolean isCesTelemetryEnabled() {
        return false;
    }

    @Override
    public boolean isFileContextForCompletionEnabled() {
        return false;
    }

    @Override
    public boolean isLastActionHistoryEnabled() {
        return false;
    }

    @Override
    public int chatModelInputTokenLimit() {
        return 16384;
    }

    @Override
    public int chatModelOutputTokenLimit() {
        return 8192;
    }
}

