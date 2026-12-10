/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.jvm.internal.Boxing
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.backends.local.fakes;

import com.android.studio.ml.backends.local.LocalChatModelProvider;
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
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010$\n\u0002\u0010\b\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u0003\u0018\u00002\u00020\u0001B#\u0012\u001a\b\u0002\u0010\u0002\u001a\u0014\u0012\u0004\u0012\u00020\u0004\u0012\n\u0012\b\u0012\u0004\u0012\u00020\u00060\u00050\u0003\u00a2\u0006\u0004\b\u0007\u0010\bJ\u001c\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\f0\u00052\u0006\u0010\r\u001a\u00020\u0004H\u0096@\u00a2\u0006\u0002\u0010\u000eR#\u0010\u0002\u001a\u0014\u0012\u0004\u0012\u00020\u0004\u0012\n\u0012\b\u0012\u0004\u0012\u00020\u00060\u00050\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\n\u00a8\u0006\u000f"}, d2={"Lcom/android/studio/ml/backends/local/fakes/FakeLocalChatModelProvider;", "Lcom/android/studio/ml/backends/local/LocalChatModelProvider;", "availableModelConfigs", "", "", "", "Lcom/android/tools/idea/studiobot/ModelConfig;", "<init>", "(Ljava/util/Map;)V", "getAvailableModelConfigs", "()Ljava/util/Map;", "fetchModelsFromBackend", "Lcom/android/studio/ml/modelproviders/data/ModelDetails;", "port", "(ILkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.backends.local"})
@SourceDebugExtension(value={"SMAP\nFakeLocalChatModelProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 FakeLocalChatModelProvider.kt\ncom/android/studio/ml/backends/local/fakes/FakeLocalChatModelProvider\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,37:1\n1586#2:38\n1661#2,3:39\n*S KotlinDebug\n*F\n+ 1 FakeLocalChatModelProvider.kt\ncom/android/studio/ml/backends/local/fakes/FakeLocalChatModelProvider\n*L\n26#1:38\n26#1:39,3\n*E\n"})
public final class FakeLocalChatModelProvider
extends LocalChatModelProvider {
    @NotNull
    private final Map<Integer, List<ModelConfig>> availableModelConfigs;

    public FakeLocalChatModelProvider(@NotNull Map<Integer, ? extends List<ModelConfig>> availableModelConfigs) {
        Intrinsics.checkNotNullParameter(availableModelConfigs, (String)"availableModelConfigs");
        super(null, null, null, 7, null);
        this.availableModelConfigs = availableModelConfigs;
    }

    public /* synthetic */ FakeLocalChatModelProvider(Map map2, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 1) != 0) {
            map2 = MapsKt.emptyMap();
        }
        this(map2);
    }

    @NotNull
    public final Map<Integer, List<ModelConfig>> getAvailableModelConfigs() {
        return this.availableModelConfigs;
    }

    /*
     * WARNING - void declaration
     */
    @Override
    @Nullable
    public Object fetchModelsFromBackend(int port, @NotNull Continuation<? super List<ModelDetails>> $completion) {
        List list;
        List<ModelConfig> list2 = this.availableModelConfigs.get(Boxing.boxInt((int)port));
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
                collection.add(new ModelDetails(string2, string4, true, null, n, n2, null, null, 200, null));
            }
            list = (List)destination$iv$iv;
        } else {
            list = CollectionsKt.emptyList();
        }
        return list;
    }

    public FakeLocalChatModelProvider() {
        this(null, 1, null);
    }
}

