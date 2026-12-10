/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.openapi.project.Project
 *  com.intellij.util.io.CoroutinesKt
 *  kotlin.Metadata
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.coroutines.flow.StateFlow
 *  kotlinx.coroutines.flow.StateFlowKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.CompletionFlags;
import com.android.studio.ml.SmlCodeCompletionRequest;
import com.android.studio.ml.SmlCodeCompletionResponse;
import com.google.studiobot.agentsdk.models.ModelId;
import com.intellij.openapi.project.Project;
import com.intellij.util.io.CoroutinesKt;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.Future;
import kotlin.Metadata;
import kotlin.coroutines.Continuation;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

/*
 * Illegal identifiers - consider using --renameillegalidents true
 */
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000V\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0005\bf\u0018\u00002\u00020\u0001:\u0003!\"#J\u001e\u0010\n\u001a\u00020\u000b2\u0006\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u000fH\u00a6@\u00a2\u0006\u0002\u0010\u0010J\u0017\u0010\u0011\u001a\u00020\u00122\u0006\u0010\u0013\u001a\u00020\u0014H&\u00a2\u0006\u0004\b\u0015\u0010\u0016J\b\u0010\u0017\u001a\u00020\u0018H\u0016R\u0012\u0010\u0002\u001a\u00020\u0003X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0004\u0010\u0005R\u0012\u0010\u0006\u001a\u00020\u0007X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\b\u0010\tR\u001a\u0010\u0019\u001a\b\u0012\u0004\u0012\u00020\u001b0\u001a8VX\u0096\u0004\u00a2\u0006\u0006\u001a\u0004\b\u001c\u0010\u001dR\u001a\u0010\u001e\u001a\b\u0012\u0004\u0012\u00020\u001f0\u001a8VX\u0096\u0004\u00a2\u0006\u0006\u001a\u0004\b \u0010\u001d\u00a8\u0006$\u00c0\u0006\u0003"}, d2={"Lcom/android/studio/ml/CompletionModel;", "", "id", "Lcom/google/studiobot/agentsdk/models/ModelId;", "getId", "()Lcom/google/studiobot/agentsdk/models/ModelId;", "displayName", "", "getDisplayName", "()Ljava/lang/String;", "complete", "Lcom/android/studio/ml/SmlCodeCompletionResponse;", "project", "Lcom/intellij/openapi/project/Project;", "req", "Lcom/android/studio/ml/SmlCodeCompletionRequest;", "(Lcom/intellij/openapi/project/Project;Lcom/android/studio/ml/SmlCodeCompletionRequest;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "isSupportedLanguage", "", "mimeType", "Lcom/android/tools/idea/studiobot/MimeType;", "isSupportedLanguage-qru2Y28", "(Ljava/lang/String;)Z", "flags", "Lcom/android/studio/ml/CompletionFlags;", "quotaStatus", "Lkotlinx/coroutines/flow/StateFlow;", "Lcom/android/studio/ml/CompletionModel$QuotaStatus;", "getQuotaStatus", "()Lkotlinx/coroutines/flow/StateFlow;", "networkStatus", "Lcom/android/studio/ml/CompletionModel$NetworkStatus;", "getNetworkStatus", "JavaAdapter", "QuotaStatus", "NetworkStatus", "aiplugin.core.aicore"})
public interface CompletionModel {
    @NotNull
    public ModelId getId();

    @NotNull
    public String getDisplayName();

    @Nullable
    public Object complete(@NotNull Project var1, @NotNull SmlCodeCompletionRequest var2, @NotNull Continuation<? super SmlCodeCompletionResponse> var3);

    public boolean isSupportedLanguage-qru2Y28(@NotNull String var1);

    @NotNull
    default public CompletionFlags flags() {
        return new CompletionFlags(){};
    }

    @NotNull
    default public StateFlow<QuotaStatus> getQuotaStatus() {
        return (StateFlow)StateFlowKt.MutableStateFlow((Object)QuotaStatus.OK.INSTANCE);
    }

    @NotNull
    default public StateFlow<NetworkStatus> getNetworkStatus() {
        return (StateFlow)StateFlowKt.MutableStateFlow((Object)NetworkStatus.OK.INSTANCE);
    }

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class DefaultImpls {
        @Deprecated
        @NotNull
        public static CompletionFlags flags(@NotNull CompletionModel $this) {
            return $this.flags();
        }

        @Deprecated
        @NotNull
        public static StateFlow<QuotaStatus> getQuotaStatus(@NotNull CompletionModel $this) {
            return $this.getQuotaStatus();
        }

        @Deprecated
        @NotNull
        public static StateFlow<NetworkStatus> getNetworkStatus(@NotNull CompletionModel $this) {
            return $this.getNetworkStatus();
        }
    }

    /*
     * Illegal identifiers - consider using --renameillegalidents true
     */
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000:\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0010\u000e\n\u0000\b'\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u001e\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0086@\u00a2\u0006\u0002\u0010\nJ\u0016\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\u00050\f2\u0006\u0010\b\u001a\u00020\tH\u0016J\u0015\u0010\r\u001a\u00020\u000e2\u0006\u0010\u000f\u001a\u00020\u0010\u00a2\u0006\u0004\b\u0011\u0010\u0012J\u0010\u0010\u0013\u001a\u00020\u000e2\u0006\u0010\u0014\u001a\u00020\u0015H&\u00a8\u0006\u0016"}, d2={"Lcom/android/studio/ml/CompletionModel$JavaAdapter;", "Lcom/android/studio/ml/CompletionModel;", "<init>", "()V", "complete", "Lcom/android/studio/ml/SmlCodeCompletionResponse;", "project", "Lcom/intellij/openapi/project/Project;", "req", "Lcom/android/studio/ml/SmlCodeCompletionRequest;", "(Lcom/intellij/openapi/project/Project;Lcom/android/studio/ml/SmlCodeCompletionRequest;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "completeWithFuture", "Ljava/util/concurrent/Future;", "isSupportedLanguage", "", "mimeType", "Lcom/android/tools/idea/studiobot/MimeType;", "isSupportedLanguage-qru2Y28", "(Ljava/lang/String;)Z", "isSupportedLanguageString", "mimeTypeString", "", "aiplugin.core.aicore"})
    @StabilityInferred(parameters=1)
    public static abstract class JavaAdapter
    implements CompletionModel {
        public static final int $stable;

        @Override
        @Nullable
        public final Object complete(@NotNull Project project2, @NotNull SmlCodeCompletionRequest req, @NotNull Continuation<? super SmlCodeCompletionResponse> $completion) {
            return CoroutinesKt.await(this.completeWithFuture(req), $completion);
        }

        @NotNull
        public Future<SmlCodeCompletionResponse> completeWithFuture(@NotNull SmlCodeCompletionRequest req) {
            Intrinsics.checkNotNullParameter((Object)req, (String)"req");
            CompletableFuture<SmlCodeCompletionResponse> completableFuture = CompletableFuture.completedFuture(SmlCodeCompletionResponse.Companion.getEMPTY());
            Intrinsics.checkNotNullExpressionValue(completableFuture, (String)"completedFuture(...)");
            return completableFuture;
        }

        @Override
        public final boolean isSupportedLanguage-qru2Y28(@NotNull String mimeType2) {
            Intrinsics.checkNotNullParameter((Object)mimeType2, (String)"mimeType");
            return this.isSupportedLanguageString(mimeType2);
        }

        public abstract boolean isSupportedLanguageString(@NotNull String var1);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\bv\u0018\u00002\u00020\u0001:\u0002\u0002\u0003\u0082\u0001\u0002\u0004\u0005\u00a8\u0006\u0006\u00c0\u0006\u0003"}, d2={"Lcom/android/studio/ml/CompletionModel$NetworkStatus;", "", "OK", "NetworkError", "Lcom/android/studio/ml/CompletionModel$NetworkStatus$NetworkError;", "Lcom/android/studio/ml/CompletionModel$NetworkStatus$OK;", "aiplugin.core.aicore"})
    public static sealed interface NetworkStatus {

        @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\n\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\b\u0087\b\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0005\u0010\u0006J\t\u0010\n\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u000b\u001a\u00020\u0003H\u00c6\u0003J\u001d\u0010\f\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\r\u001a\u00020\u000e2\b\u0010\u000f\u001a\u0004\u0018\u00010\u0010H\u00d6\u0083\u0004J\n\u0010\u0011\u001a\u00020\u0012H\u00d6\u0081\u0004J\n\u0010\u0013\u001a\u00020\u0003H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\bR\u0011\u0010\u0004\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\b\u00a8\u0006\u0014"}, d2={"Lcom/android/studio/ml/CompletionModel$NetworkStatus$NetworkError;", "Lcom/android/studio/ml/CompletionModel$NetworkStatus;", "message", "", "detailedMessage", "<init>", "(Ljava/lang/String;Ljava/lang/String;)V", "getMessage", "()Ljava/lang/String;", "getDetailedMessage", "component1", "component2", "copy", "equals", "", "other", "", "hashCode", "", "toString", "aiplugin.core.aicore"})
        @StabilityInferred(parameters=1)
        public static final class NetworkError
        implements NetworkStatus {
            @NotNull
            private final String message;
            @NotNull
            private final String detailedMessage;
            public static final int $stable;

            public NetworkError(@NotNull String message, @NotNull String detailedMessage) {
                Intrinsics.checkNotNullParameter((Object)message, (String)"message");
                Intrinsics.checkNotNullParameter((Object)detailedMessage, (String)"detailedMessage");
                this.message = message;
                this.detailedMessage = detailedMessage;
            }

            @NotNull
            public final String getMessage() {
                return this.message;
            }

            @NotNull
            public final String getDetailedMessage() {
                return this.detailedMessage;
            }

            @NotNull
            public final String component1() {
                return this.message;
            }

            @NotNull
            public final String component2() {
                return this.detailedMessage;
            }

            @NotNull
            public final NetworkError copy(@NotNull String message, @NotNull String detailedMessage) {
                Intrinsics.checkNotNullParameter((Object)message, (String)"message");
                Intrinsics.checkNotNullParameter((Object)detailedMessage, (String)"detailedMessage");
                return new NetworkError(message, detailedMessage);
            }

            public static /* synthetic */ NetworkError copy$default(NetworkError networkError, String string, String string2, int n, Object object) {
                if ((n & 1) != 0) {
                    string = networkError.message;
                }
                if ((n & 2) != 0) {
                    string2 = networkError.detailedMessage;
                }
                return networkError.copy(string, string2);
            }

            @NotNull
            public String toString() {
                return "NetworkError(message=" + this.message + ", detailedMessage=" + this.detailedMessage + ")";
            }

            public int hashCode() {
                int result2 = this.message.hashCode();
                result2 = result2 * 31 + this.detailedMessage.hashCode();
                return result2;
            }

            public boolean equals(@Nullable Object other) {
                if (this == other) {
                    return true;
                }
                if (!(other instanceof NetworkError)) {
                    return false;
                }
                NetworkError networkError = (NetworkError)other;
                if (!Intrinsics.areEqual((Object)this.message, (Object)networkError.message)) {
                    return false;
                }
                return Intrinsics.areEqual((Object)this.detailedMessage, (Object)networkError.detailedMessage);
            }
        }

        @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u00c7\n\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0014\u0010\u0004\u001a\u00020\u00052\b\u0010\u0006\u001a\u0004\u0018\u00010\u0007H\u00d6\u0083\u0004J\n\u0010\b\u001a\u00020\tH\u00d6\u0081\u0004J\n\u0010\n\u001a\u00020\u000bH\u00d6\u0081\u0004\u00a8\u0006\f"}, d2={"Lcom/android/studio/ml/CompletionModel$NetworkStatus$OK;", "Lcom/android/studio/ml/CompletionModel$NetworkStatus;", "<init>", "()V", "equals", "", "other", "", "hashCode", "", "toString", "", "aiplugin.core.aicore"})
        @StabilityInferred(parameters=1)
        public static final class OK
        implements NetworkStatus {
            @NotNull
            public static final OK INSTANCE = new OK();
            public static final int $stable;

            private OK() {
            }

            @NotNull
            public String toString() {
                return "OK";
            }

            public int hashCode() {
                return -465399058;
            }

            public boolean equals(@Nullable Object other) {
                if (this == other) {
                    return true;
                }
                if (!(other instanceof OK)) {
                    return false;
                }
                OK cfr_ignored_0 = (OK)other;
                return true;
            }
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\bv\u0018\u00002\u00020\u0001:\u0002\u0002\u0003\u0082\u0001\u0002\u0004\u0005\u00a8\u0006\u0006\u00c0\u0006\u0003"}, d2={"Lcom/android/studio/ml/CompletionModel$QuotaStatus;", "", "OK", "QuotaLimitReached", "Lcom/android/studio/ml/CompletionModel$QuotaStatus$OK;", "Lcom/android/studio/ml/CompletionModel$QuotaStatus$QuotaLimitReached;", "aiplugin.core.aicore"})
    public static sealed interface QuotaStatus {

        @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u00c7\n\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0014\u0010\u0004\u001a\u00020\u00052\b\u0010\u0006\u001a\u0004\u0018\u00010\u0007H\u00d6\u0083\u0004J\n\u0010\b\u001a\u00020\tH\u00d6\u0081\u0004J\n\u0010\n\u001a\u00020\u000bH\u00d6\u0081\u0004\u00a8\u0006\f"}, d2={"Lcom/android/studio/ml/CompletionModel$QuotaStatus$OK;", "Lcom/android/studio/ml/CompletionModel$QuotaStatus;", "<init>", "()V", "equals", "", "other", "", "hashCode", "", "toString", "", "aiplugin.core.aicore"})
        @StabilityInferred(parameters=1)
        public static final class OK
        implements QuotaStatus {
            @NotNull
            public static final OK INSTANCE = new OK();
            public static final int $stable;

            private OK() {
            }

            @NotNull
            public String toString() {
                return "OK";
            }

            public int hashCode() {
                return 939891428;
            }

            public boolean equals(@Nullable Object other) {
                if (this == other) {
                    return true;
                }
                if (!(other instanceof OK)) {
                    return false;
                }
                OK cfr_ignored_0 = (OK)other;
                return true;
            }
        }

        @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\n\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\b\u0087\b\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0005\u0010\u0006J\t\u0010\n\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u000b\u001a\u00020\u0003H\u00c6\u0003J\u001d\u0010\f\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\r\u001a\u00020\u000e2\b\u0010\u000f\u001a\u0004\u0018\u00010\u0010H\u00d6\u0083\u0004J\n\u0010\u0011\u001a\u00020\u0012H\u00d6\u0081\u0004J\n\u0010\u0013\u001a\u00020\u0003H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\bR\u0011\u0010\u0004\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\b\u00a8\u0006\u0014"}, d2={"Lcom/android/studio/ml/CompletionModel$QuotaStatus$QuotaLimitReached;", "Lcom/android/studio/ml/CompletionModel$QuotaStatus;", "message", "", "detailedMessage", "<init>", "(Ljava/lang/String;Ljava/lang/String;)V", "getMessage", "()Ljava/lang/String;", "getDetailedMessage", "component1", "component2", "copy", "equals", "", "other", "", "hashCode", "", "toString", "aiplugin.core.aicore"})
        @StabilityInferred(parameters=1)
        public static final class QuotaLimitReached
        implements QuotaStatus {
            @NotNull
            private final String message;
            @NotNull
            private final String detailedMessage;
            public static final int $stable;

            public QuotaLimitReached(@NotNull String message, @NotNull String detailedMessage) {
                Intrinsics.checkNotNullParameter((Object)message, (String)"message");
                Intrinsics.checkNotNullParameter((Object)detailedMessage, (String)"detailedMessage");
                this.message = message;
                this.detailedMessage = detailedMessage;
            }

            @NotNull
            public final String getMessage() {
                return this.message;
            }

            @NotNull
            public final String getDetailedMessage() {
                return this.detailedMessage;
            }

            @NotNull
            public final String component1() {
                return this.message;
            }

            @NotNull
            public final String component2() {
                return this.detailedMessage;
            }

            @NotNull
            public final QuotaLimitReached copy(@NotNull String message, @NotNull String detailedMessage) {
                Intrinsics.checkNotNullParameter((Object)message, (String)"message");
                Intrinsics.checkNotNullParameter((Object)detailedMessage, (String)"detailedMessage");
                return new QuotaLimitReached(message, detailedMessage);
            }

            public static /* synthetic */ QuotaLimitReached copy$default(QuotaLimitReached quotaLimitReached, String string, String string2, int n, Object object) {
                if ((n & 1) != 0) {
                    string = quotaLimitReached.message;
                }
                if ((n & 2) != 0) {
                    string2 = quotaLimitReached.detailedMessage;
                }
                return quotaLimitReached.copy(string, string2);
            }

            @NotNull
            public String toString() {
                return "QuotaLimitReached(message=" + this.message + ", detailedMessage=" + this.detailedMessage + ")";
            }

            public int hashCode() {
                int result2 = this.message.hashCode();
                result2 = result2 * 31 + this.detailedMessage.hashCode();
                return result2;
            }

            public boolean equals(@Nullable Object other) {
                if (this == other) {
                    return true;
                }
                if (!(other instanceof QuotaLimitReached)) {
                    return false;
                }
                QuotaLimitReached quotaLimitReached = (QuotaLimitReached)other;
                if (!Intrinsics.areEqual((Object)this.message, (Object)quotaLimitReached.message)) {
                    return false;
                }
                return Intrinsics.areEqual((Object)this.detailedMessage, (Object)quotaLimitReached.detailedMessage);
            }
        }
    }
}

