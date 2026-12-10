/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlinx.datetime.Clock
 *  kotlinx.datetime.Instant
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.backends.anthropic;

import com.android.studio.ml.backends.anthropic.AnthropicChatModelProvider;
import com.android.studio.ml.modelproviders.data.ModelDetails;
import com.android.tools.idea.studiobot.ModelConfig;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.coroutines.Continuation;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlinx.datetime.Clock;
import kotlinx.datetime.Instant;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00008\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010$\n\u0002\u0010\u000e\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u000b\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0007\u0018\u00002\u00020\u0001:\u0001\u001fB5\u0012\u001a\b\u0002\u0010\u0002\u001a\u0014\u0012\u0004\u0012\u00020\u0004\u0012\n\u0012\b\u0012\u0004\u0012\u00020\u00060\u00050\u0003\u0012\u0010\b\u0002\u0010\u0007\u001a\n\u0018\u00010\bj\u0004\u0018\u0001`\t\u00a2\u0006\u0004\b\n\u0010\u000bJ4\u0010\u0018\u001a\b\u0012\u0004\u0012\u00020\u00190\u00052\u0006\u0010\u001a\u001a\u00020\u00042\u0006\u0010\u001b\u001a\u00020\u00042\u0006\u0010\u001c\u001a\u00020\u00042\u0006\u0010\u001d\u001a\u00020\u0004H\u0096@\u00a2\u0006\u0002\u0010\u001eR,\u0010\u0002\u001a\u0014\u0012\u0004\u0012\u00020\u0004\u0012\n\u0012\b\u0012\u0004\u0012\u00020\u00060\u00050\u0003X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\f\u0010\r\"\u0004\b\u000e\u0010\u000fR\"\u0010\u0007\u001a\n\u0018\u00010\bj\u0004\u0018\u0001`\tX\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0010\u0010\u0011\"\u0004\b\u0012\u0010\u0013R\u0011\u0010\u0014\u001a\u00020\u0015\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0016\u0010\u0017\u00a8\u0006 "}, d2={"Lcom/android/studio/ml/backends/anthropic/FakeAnthropicChatModelProvider;", "Lcom/android/studio/ml/backends/anthropic/AnthropicChatModelProvider;", "availableModelConfigs", "", "", "", "Lcom/android/tools/idea/studiobot/ModelConfig;", "fetchModelException", "Ljava/lang/Exception;", "Lkotlin/Exception;", "<init>", "(Ljava/util/Map;Ljava/lang/Exception;)V", "getAvailableModelConfigs", "()Ljava/util/Map;", "setAvailableModelConfigs", "(Ljava/util/Map;)V", "getFetchModelException", "()Ljava/lang/Exception;", "setFetchModelException", "(Ljava/lang/Exception;)V", "testClock", "Lcom/android/studio/ml/backends/anthropic/FakeAnthropicChatModelProvider$TestClock;", "getTestClock", "()Lcom/android/studio/ml/backends/anthropic/FakeAnthropicChatModelProvider$TestClock;", "fetchModels", "Lcom/android/studio/ml/modelproviders/data/ModelDetails;", "providerUUID", "baseUrl", "apiKey", "apiKeyHeader", "(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "TestClock", "aiplugin.backends.third-party"})
@SourceDebugExtension(value={"SMAP\nFakeAnthropicChatModelProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 FakeAnthropicChatModelProvider.kt\ncom/android/studio/ml/backends/anthropic/FakeAnthropicChatModelProvider\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,59:1\n1586#2:60\n1661#2,3:61\n*S KotlinDebug\n*F\n+ 1 FakeAnthropicChatModelProvider.kt\ncom/android/studio/ml/backends/anthropic/FakeAnthropicChatModelProvider\n*L\n36#1:60\n36#1:61,3\n*E\n"})
public final class FakeAnthropicChatModelProvider
extends AnthropicChatModelProvider {
    @NotNull
    private Map<String, ? extends List<ModelConfig>> availableModelConfigs;
    @Nullable
    private Exception fetchModelException;
    @NotNull
    private final TestClock testClock;

    public FakeAnthropicChatModelProvider(@NotNull Map<String, ? extends List<ModelConfig>> availableModelConfigs, @Nullable Exception fetchModelException) {
        Intrinsics.checkNotNullParameter(availableModelConfigs, (String)"availableModelConfigs");
        super(null, null, null, null, 15, null);
        this.availableModelConfigs = availableModelConfigs;
        this.fetchModelException = fetchModelException;
        this.testClock = new TestClock(0L, 1, null);
    }

    public /* synthetic */ FakeAnthropicChatModelProvider(Map map2, Exception exception, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 1) != 0) {
            map2 = MapsKt.emptyMap();
        }
        if ((n & 2) != 0) {
            exception = null;
        }
        this(map2, exception);
    }

    @NotNull
    public final Map<String, List<ModelConfig>> getAvailableModelConfigs() {
        return this.availableModelConfigs;
    }

    public final void setAvailableModelConfigs(@NotNull Map<String, ? extends List<ModelConfig>> map2) {
        Intrinsics.checkNotNullParameter(map2, (String)"<set-?>");
        this.availableModelConfigs = map2;
    }

    @Nullable
    public final Exception getFetchModelException() {
        return this.fetchModelException;
    }

    public final void setFetchModelException(@Nullable Exception exception) {
        this.fetchModelException = exception;
    }

    @NotNull
    public final TestClock getTestClock() {
        return this.testClock;
    }

    /*
     * WARNING - void declaration
     */
    @Override
    @Nullable
    public Object fetchModels(@NotNull String providerUUID, @NotNull String baseUrl, @NotNull String apiKey2, @NotNull String apiKeyHeader, @NotNull Continuation<? super List<ModelDetails>> $completion) {
        List list;
        if (this.fetchModelException != null) {
            Exception exception = this.fetchModelException;
            Intrinsics.checkNotNull((Object)exception);
            throw exception;
        }
        List<ModelConfig> list2 = this.availableModelConfigs.get(baseUrl);
        if (list2 != null) {
            void $this$mapTo$iv$iv;
            Iterable $this$map$iv = list2;
            boolean $i$f$map = false;
            Iterable iterable = $this$map$iv;
            Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            for (Object item$iv$iv : $this$mapTo$iv$iv) {
                String string;
                String string2;
                void it;
                ModelConfig modelConfig = (ModelConfig)item$iv$iv;
                Collection collection = destination$iv$iv;
                boolean bl = false;
                String string3 = it.getDisplayName();
                if (string3 == null) {
                    string3 = string2 = "";
                }
                if ((string = it.getId()) == null) {
                    string = "";
                }
                String string4 = string;
                int n = it.getInputTokenLimit();
                int n2 = it.getOutputTokenLimit();
                Instant instant = this.testClock.now();
                collection.add(new ModelDetails(string2, string4, false, null, n, n2, instant, null, 136, null));
            }
            list = (List)destination$iv$iv;
        } else {
            list = CollectionsKt.emptyList();
        }
        return list;
    }

    public FakeAnthropicChatModelProvider() {
        this(null, null, 3, null);
    }

    /*
     * Illegal identifiers - consider using --renameillegalidents true
     */
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000(\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\t\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\u0018\u00002\u00020\u0001B\u0011\u0012\b\b\u0002\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\b\u0010\b\u001a\u00020\u0007H\u0016J\u0018\u0010\t\u001a\u00020\n2\u0006\u0010\u000b\u001a\u00020\fH\u0086\u0002\u00a2\u0006\u0004\b\r\u0010\u0005R\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u000e\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u000e"}, d2={"Lcom/android/studio/ml/backends/anthropic/FakeAnthropicChatModelProvider$TestClock;", "Lkotlinx/datetime/Clock;", "epochMillis", "", "<init>", "(J)V", "currentInstant", "Lkotlinx/datetime/Instant;", "now", "plusAssign", "", "duration", "Lkotlin/time/Duration;", "plusAssign-LRDsOJo", "aiplugin.backends.third-party"})
    public static final class TestClock
    implements Clock {
        @NotNull
        private Instant currentInstant;

        public TestClock(long epochMillis) {
            this.currentInstant = Instant.Companion.fromEpochMilliseconds(epochMillis);
        }

        public /* synthetic */ TestClock(long l2, int n, DefaultConstructorMarker defaultConstructorMarker) {
            if ((n & 1) != 0) {
                l2 = 0L;
            }
            this(l2);
        }

        @NotNull
        public Instant now() {
            return this.currentInstant;
        }

        public final void plusAssign-LRDsOJo(long duration) {
            this.currentInstant = this.currentInstant.plus-LRDsOJo(duration);
        }

        public TestClock() {
            this(0L, 1, null);
        }
    }
}

