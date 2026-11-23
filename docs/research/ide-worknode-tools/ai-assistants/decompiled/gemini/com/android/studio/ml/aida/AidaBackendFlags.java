/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.extensions.ExtensionPointName
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.aida;

import com.android.studio.ml.aida.DefaultAidaBackendFlags;
import com.intellij.openapi.extensions.ExtensionPointName;
import java.util.List;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001a\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0002\b\u0004\n\u0002\u0010\u000b\n\u0002\b\u0006\bf\u0018\u0000 \r2\u00020\u0001:\u0001\rJ\b\u0010\u0002\u001a\u00020\u0003H&J\b\u0010\u0004\u001a\u00020\u0003H&J\b\u0010\u0005\u001a\u00020\u0003H&J\b\u0010\u0006\u001a\u00020\u0003H&J\b\u0010\u0007\u001a\u00020\bH&J\b\u0010\t\u001a\u00020\bH&J\b\u0010\n\u001a\u00020\bH&J\b\u0010\u000b\u001a\u00020\u0003H&J\b\u0010\f\u001a\u00020\u0003H&\u00a8\u0006\u000e\u00c0\u0006\u0003"}, d2={"Lcom/android/studio/ml/aida/AidaBackendFlags;", "", "completionsPerHour", "", "conversationsPerHour", "generationsPerHour", "generationCandidateCount", "isCesTelemetryEnabled", "", "isFileContextForCompletionEnabled", "isLastActionHistoryEnabled", "chatModelInputTokenLimit", "chatModelOutputTokenLimit", "Companion", "aiplugin.core.aicore"})
public interface AidaBackendFlags {
    @NotNull
    public static final Companion Companion = com.android.studio.ml.aida.AidaBackendFlags$Companion.$$INSTANCE;

    public int completionsPerHour();

    public int conversationsPerHour();

    public int generationsPerHour();

    public int generationCandidateCount();

    public boolean isCesTelemetryEnabled();

    public boolean isFileContextForCompletionEnabled();

    public boolean isLastActionHistoryEnabled();

    public int chatModelInputTokenLimit();

    public int chatModelOutputTokenLimit();

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0010\b\n\u0002\b\u0004\n\u0002\u0010\u000b\n\u0002\b\u0005\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\b\u0010\b\u001a\u00020\u0001H\u0002J\b\u0010\t\u001a\u00020\nH\u0016J\b\u0010\u000b\u001a\u00020\nH\u0016J\b\u0010\f\u001a\u00020\nH\u0016J\b\u0010\r\u001a\u00020\nH\u0016J\b\u0010\u000e\u001a\u00020\u000fH\u0016J\b\u0010\u0010\u001a\u00020\u000fH\u0016J\b\u0010\u0011\u001a\u00020\u000fH\u0016J\b\u0010\u0012\u001a\u00020\nH\u0016J\b\u0010\u0013\u001a\u00020\nH\u0016R\u0017\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00010\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007\u00a8\u0006\u0014"}, d2={"Lcom/android/studio/ml/aida/AidaBackendFlags$Companion;", "Lcom/android/studio/ml/aida/AidaBackendFlags;", "<init>", "()V", "EP_NAME", "Lcom/intellij/openapi/extensions/ExtensionPointName;", "getEP_NAME", "()Lcom/intellij/openapi/extensions/ExtensionPointName;", "getDelegate", "completionsPerHour", "", "conversationsPerHour", "generationsPerHour", "generationCandidateCount", "isCesTelemetryEnabled", "", "isFileContextForCompletionEnabled", "isLastActionHistoryEnabled", "chatModelInputTokenLimit", "chatModelOutputTokenLimit", "aiplugin.core.aicore"})
    public static final class Companion
    implements AidaBackendFlags {
        static final /* synthetic */ Companion $$INSTANCE;
        @NotNull
        private static final ExtensionPointName<AidaBackendFlags> EP_NAME;

        private Companion() {
        }

        @NotNull
        public final ExtensionPointName<AidaBackendFlags> getEP_NAME() {
            return EP_NAME;
        }

        private final AidaBackendFlags getDelegate() {
            AidaBackendFlags aidaBackendFlags = (AidaBackendFlags)CollectionsKt.firstOrNull((List)EP_NAME.getExtensionList());
            if (aidaBackendFlags == null) {
                aidaBackendFlags = DefaultAidaBackendFlags.INSTANCE;
            }
            return aidaBackendFlags;
        }

        @Override
        public int completionsPerHour() {
            return this.getDelegate().completionsPerHour();
        }

        @Override
        public int conversationsPerHour() {
            return this.getDelegate().conversationsPerHour();
        }

        @Override
        public int generationsPerHour() {
            return this.getDelegate().generationsPerHour();
        }

        @Override
        public int generationCandidateCount() {
            return Math.max(1, this.getDelegate().generationCandidateCount());
        }

        @Override
        public boolean isCesTelemetryEnabled() {
            return this.getDelegate().isCesTelemetryEnabled();
        }

        @Override
        public boolean isFileContextForCompletionEnabled() {
            return this.getDelegate().isFileContextForCompletionEnabled();
        }

        @Override
        public boolean isLastActionHistoryEnabled() {
            return this.getDelegate().isLastActionHistoryEnabled();
        }

        @Override
        public int chatModelInputTokenLimit() {
            return this.getDelegate().chatModelInputTokenLimit();
        }

        @Override
        public int chatModelOutputTokenLimit() {
            return this.getDelegate().chatModelOutputTokenLimit();
        }

        static {
            $$INSTANCE = new Companion();
            EP_NAME = ExtensionPointName.Companion.create("com.android.sml.aida.backend.flags");
        }
    }
}

