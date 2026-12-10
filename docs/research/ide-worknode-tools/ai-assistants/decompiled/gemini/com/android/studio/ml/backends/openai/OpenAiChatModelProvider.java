/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.cache.CacheBuilder
 *  com.google.common.cache.CacheLoader
 *  com.google.common.cache.LoadingCache
 *  com.openai.client.OpenAIClientAsync
 *  com.openai.client.okhttp.OpenAIOkHttpClientAsync
 *  com.openai.core.JsonValue
 *  com.openai.models.models.Model
 *  com.openai.models.models.ModelListPageAsync
 *  kotlin.Metadata
 *  kotlin.Pair
 *  kotlin.Result
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.comparisons.ComparisonsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.Ref$ObjectRef
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.Dispatchers
 *  kotlinx.coroutines.flow.Flow
 *  kotlinx.coroutines.flow.FlowCollector
 *  kotlinx.coroutines.flow.FlowKt
 *  kotlinx.coroutines.flow.SharingStarted
 *  kotlinx.coroutines.flow.StateFlow
 *  kotlinx.coroutines.future.FutureKt
 *  kotlinx.coroutines.time.TimeKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.backends.openai;

import com.android.studio.ml.ChatModelProvider;
import com.android.studio.ml.ChatModelProviderCoroutineScopeService;
import com.android.studio.ml.ChatModelProviderState;
import com.android.studio.ml.backends.ChatApi;
import com.android.studio.ml.backends.RemoteModelProvideType;
import com.android.studio.ml.backends.RemoteModelProviders;
import com.android.studio.ml.backends.openai.OpenAiApiResponseValidator;
import com.android.studio.ml.backends.openai.OpenAiChatImpl;
import com.android.studio.ml.backends.openai.OpenAiChatModelProvider;
import com.android.studio.ml.backends.openai.OpenAiChatModelProvider$special$;
import com.android.studio.ml.backends.openai.OpenAiChatModelProviderKt;
import com.android.studio.ml.backends.openai.OpenAiModel;
import com.android.studio.ml.backends.openai.OpenAiUtilsKt;
import com.android.studio.ml.backends.settings.RemoteModelProvidersApiKeyService;
import com.android.studio.ml.bot.StudioBotFlags;
import com.android.studio.ml.bot.configuration.StudioBotSettingsNotificationService;
import com.android.studio.ml.modelproviders.data.ModelDataStateManager;
import com.android.studio.ml.modelproviders.data.ModelDetails;
import com.android.studio.ml.modelproviders.data.ProviderData;
import com.android.studio.ml.modelproviders.data.ProviderDetails;
import com.android.studio.ml.modelproviders.data.ProviderSettings;
import com.android.tools.idea.studiobot.ModelConfig;
import com.google.common.cache.CacheBuilder;
import com.google.common.cache.CacheLoader;
import com.google.common.cache.LoadingCache;
import com.google.studiobot.agentsdk.models.ModelId;
import com.openai.client.OpenAIClientAsync;
import com.openai.client.okhttp.OpenAIOkHttpClientAsync;
import com.openai.core.JsonValue;
import com.openai.models.models.Model;
import com.openai.models.models.ModelListPageAsync;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.TimeUnit;
import kotlin.Metadata;
import kotlin.Pair;
import kotlin.Result;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.comparisons.ComparisonsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.Ref;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.Dispatchers;
import kotlinx.coroutines.flow.Flow;
import kotlinx.coroutines.flow.FlowCollector;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.SharingStarted;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.future.FutureKt;
import kotlinx.coroutines.time.TimeKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0080\u0001\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0005\u0018\u0000 82\u00020\u0001:\u000278BQ\u0012\u000e\b\u0002\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u0012\u000e\b\u0002\u0010\u0005\u001a\b\u0012\u0004\u0012\u00020\u00060\u0003\u0012\u000e\b\u0002\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\b0\u0003\u0012\u000e\b\u0002\u0010\t\u001a\b\u0012\u0004\u0012\u00020\n0\u0003\u0012\b\b\u0002\u0010\u000b\u001a\u00020\f\u00a2\u0006\u0004\b\r\u0010\u000eJ\u0015\u0010\u001e\u001a\u00020\u00162\u0006\u0010\u001f\u001a\u00020\u0015H\u0000\u00a2\u0006\u0002\b J\u0006\u0010!\u001a\u00020\u001bJ\u0012\u0010\"\u001a\u0004\u0018\u00010#2\u0006\u0010$\u001a\u00020%H\u0016J4\u0010&\u001a\b\u0012\u0004\u0012\u00020(0'2\u0006\u0010)\u001a\u00020\u00102\u0006\u0010*\u001a\u00020\u00102\u0006\u0010+\u001a\u00020\u00102\u0006\u0010,\u001a\u00020\u0010H\u0086@\u00a2\u0006\u0002\u0010-J\u001c\u0010.\u001a\b\u0012\u0004\u0012\u00020/0'2\u0006\u00100\u001a\u000201H\u0082@\u00a2\u0006\u0002\u00102J\u0018\u00103\u001a\u0002042\u0006\u0010)\u001a\u00020\u00102\u0006\u00105\u001a\u00020(H\u0002J\u0010\u00106\u001a\u00020(2\u0006\u00105\u001a\u00020/H\u0002R\u0014\u0010\u0005\u001a\b\u0012\u0004\u0012\u00020\u00060\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\b0\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\t\u001a\b\u0012\u0004\u0012\u00020\n0\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u000f\u001a\u00020\u0010X\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0011\u0010\u0012R \u0010\u0013\u001a\u000e\u0012\u0004\u0012\u00020\u0015\u0012\u0004\u0012\u00020\u00160\u0014X\u0080\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0017\u0010\u0018R\u001a\u0010\u0019\u001a\b\u0012\u0004\u0012\u00020\u001b0\u001aX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001c\u0010\u001d\u00a8\u00069"}, d2={"Lcom/android/studio/ml/backends/openai/OpenAiChatModelProvider;", "Lcom/android/studio/ml/ChatModelProvider;", "notificationService", "Lkotlin/Function0;", "Lcom/android/studio/ml/bot/configuration/StudioBotSettingsNotificationService;", "studioBotFlags", "Lcom/android/studio/ml/bot/StudioBotFlags;", "modelDataStateManager", "Lcom/android/studio/ml/modelproviders/data/ModelDataStateManager;", "apiKeyService", "Lcom/android/studio/ml/backends/settings/RemoteModelProvidersApiKeyService;", "coroutineScope", "Lkotlinx/coroutines/CoroutineScope;", "<init>", "(Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlinx/coroutines/CoroutineScope;)V", "name", "", "getName", "()Ljava/lang/String;", "chatClientCache", "Lcom/google/common/cache/LoadingCache;", "Lcom/android/studio/ml/backends/openai/OpenAiChatModelProvider$ApiClientParameters;", "Lcom/android/studio/ml/backends/ChatApi;", "getChatClientCache$aiplugin_backends_third_party", "()Lcom/google/common/cache/LoadingCache;", "v1State", "Lkotlinx/coroutines/flow/StateFlow;", "Lcom/android/studio/ml/ChatModelProviderState;", "getV1State", "()Lkotlinx/coroutines/flow/StateFlow;", "getChatApi", "param", "getChatApi$aiplugin_backends_third_party", "getChatModelState", "getModel", "Lcom/android/tools/idea/studiobot/Model;", "modelId", "Lcom/google/studiobot/agentsdk/models/ModelId;", "fetchModels", "", "Lcom/android/studio/ml/modelproviders/data/ModelDetails;", "providerUUID", "baseUrl", "apiKey", "apiKeyHeader", "(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "fetchModelData", "Lcom/openai/models/models/Model;", "client", "Lcom/openai/client/OpenAIClientAsync;", "(Lcom/openai/client/OpenAIClientAsync;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "toModelConfig", "Lcom/android/tools/idea/studiobot/ModelConfig;", "model", "toModelDetails", "ApiClientParameters", "Companion", "aiplugin.backends.third-party"})
@SourceDebugExtension(value={"SMAP\nOpenAiChatModelProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 OpenAiChatModelProvider.kt\ncom/android/studio/ml/backends/openai/OpenAiChatModelProvider\n+ 2 Transform.kt\nkotlinx/coroutines/flow/FlowKt__TransformKt\n+ 3 Emitters.kt\nkotlinx/coroutines/flow/FlowKt__EmittersKt\n+ 4 SafeCollector.common.kt\nkotlinx/coroutines/flow/internal/SafeCollector_commonKt\n+ 5 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,206:1\n49#2:207\n51#2:211\n46#3:208\n51#3:210\n105#4:209\n1391#5:212\n1480#5,2:213\n777#5:215\n873#5,2:216\n1586#5:218\n1661#5,3:219\n1482#5,3:222\n1080#5:225\n777#5:226\n873#5,2:227\n1586#5:229\n1661#5,3:230\n*S KotlinDebug\n*F\n+ 1 OpenAiChatModelProvider.kt\ncom/android/studio/ml/backends/openai/OpenAiChatModelProvider\n*L\n73#1:207\n73#1:211\n73#1:208\n73#1:210\n73#1:209\n94#1:212\n94#1:213,2\n94#1:215\n94#1:216,2\n94#1:218\n94#1:219,3\n94#1:222,3\n127#1:225\n127#1:226\n127#1:227,2\n127#1:229\n127#1:230,3\n*E\n"})
public final class OpenAiChatModelProvider
implements ChatModelProvider {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Function0<StudioBotFlags> studioBotFlags;
    @NotNull
    private final Function0<ModelDataStateManager> modelDataStateManager;
    @NotNull
    private final Function0<RemoteModelProvidersApiKeyService> apiKeyService;
    @NotNull
    private final String name;
    @NotNull
    private final LoadingCache<ApiClientParameters, ChatApi> chatClientCache;
    @NotNull
    private final StateFlow<ChatModelProviderState> v1State;
    @NotNull
    public static final String PROVIDER_CLASS = "openai";
    @NotNull
    public static final String MODELS_PATH = "/models";

    /*
     * WARNING - void declaration
     */
    public OpenAiChatModelProvider(@NotNull Function0<? extends StudioBotSettingsNotificationService> notificationService, @NotNull Function0<? extends StudioBotFlags> studioBotFlags, @NotNull Function0<? extends ModelDataStateManager> modelDataStateManager, @NotNull Function0<? extends RemoteModelProvidersApiKeyService> apiKeyService, @NotNull CoroutineScope coroutineScope) {
        void $this$map$iv;
        Intrinsics.checkNotNullParameter(notificationService, (String)"notificationService");
        Intrinsics.checkNotNullParameter(studioBotFlags, (String)"studioBotFlags");
        Intrinsics.checkNotNullParameter(modelDataStateManager, (String)"modelDataStateManager");
        Intrinsics.checkNotNullParameter(apiKeyService, (String)"apiKeyService");
        Intrinsics.checkNotNullParameter((Object)coroutineScope, (String)"coroutineScope");
        this.studioBotFlags = studioBotFlags;
        this.modelDataStateManager = modelDataStateManager;
        this.apiKeyService = apiKeyService;
        this.name = PROVIDER_CLASS;
        LoadingCache loadingCache = CacheBuilder.newBuilder().expireAfterAccess(5L, TimeUnit.MINUTES).maximumSize(10L).softValues().build(CacheLoader.from(this::getChatApi$aiplugin_backends_third_party));
        Intrinsics.checkNotNullExpressionValue((Object)loadingCache, (String)"build(...)");
        this.chatClientCache = loadingCache;
        Flow<Unit> flow = ((StudioBotSettingsNotificationService)notificationService.invoke()).notificationsFlow(null);
        boolean $i$f$map = false;
        void $this$unsafeTransform$iv$iv = $this$map$iv;
        boolean $i$f$unsafeTransform = false;
        boolean $i$f$unsafeFlow = false;
        this.v1State = FlowKt.stateIn((Flow)((Flow)new Flow<ChatModelProviderState>((Flow)$this$unsafeTransform$iv$iv, this){
            final /* synthetic */ Flow $this_unsafeTransform$inlined;
            final /* synthetic */ OpenAiChatModelProvider this$0;
            {
                this.$this_unsafeTransform$inlined = flow;
                this.this$0 = openAiChatModelProvider;
            }

            public Object collect(FlowCollector collector2, Continuation $completion) {
                Continuation continuation = $completion;
                FlowCollector $this$unsafeTransform_u24lambda_u240 = collector2;
                boolean bl = false;
                Object object = this.$this_unsafeTransform$inlined.collect(new FlowCollector($this$unsafeTransform_u24lambda_u240, this.this$0){
                    final /* synthetic */ FlowCollector $this_unsafeFlow;
                    final /* synthetic */ OpenAiChatModelProvider this$0;
                    {
                        this.$this_unsafeFlow = $receiver;
                        this.this$0 = openAiChatModelProvider;
                    }

                    /*
                     * Unable to fully structure code
                     */
                    public final Object emit(Object var1_1, Continuation $completion) {
                        if (!($completion instanceof special$$inlined$map$1$2$1)) ** GOTO lbl-1000
                        var3_3 = $completion;
                        if ((var3_3.label & -2147483648) != 0) {
                            var3_3.label -= -2147483648;
                        } else lbl-1000:
                        // 2 sources

                        {
                            $continuation = new ContinuationImpl(this, $completion){
                                /* synthetic */ Object result;
                                int label;
                                Object L$0;
                                final /* synthetic */ special$$inlined$map$1$2 this$0;
                                {
                                    this.this$0 = this$0;
                                    super($completion);
                                }

                                public final Object invokeSuspend(Object $result) {
                                    this.result = $result;
                                    this.label |= Integer.MIN_VALUE;
                                    return this.this$0.emit(null, (Continuation)this);
                                }
                            };
                        }
                        $result = $continuation.result;
                        var5_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                        switch ($continuation.label) {
                            case 0: {
                                ResultKt.throwOnFailure((Object)$result);
                                var6_6 = value;
                                $this$map_u24lambda_u245 = this.$this_unsafeFlow;
                                $i$a$-unsafeTransform-FlowKt__TransformKt$map$1 = false;
                                var9_10 = $this$map_u24lambda_u245;
                                (Continuation)$continuation;
                                (Unit)value;
                                $i$a$-map-OpenAiChatModelProvider$v1State$1 = false;
                                $continuation.label = 1;
                                v0 = var9_10.emit((Object)this.this$0.getChatModelState(), (Continuation)$continuation);
                                if (v0 == var5_5) {
                                    return var5_5;
                                }
                                ** GOTO lbl30
                            }
                            case 1: {
                                $i$a$-unsafeTransform-FlowKt__TransformKt$map$1 = false;
                                ResultKt.throwOnFailure((Object)$result);
                                v0 = $result;
lbl30:
                                // 2 sources

                                return Unit.INSTANCE;
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }
                }, $completion);
                if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                    return object;
                }
                return Unit.INSTANCE;
            }
        }), (CoroutineScope)coroutineScope, (SharingStarted)SharingStarted.Companion.getEagerly(), (Object)this.getChatModelState());
    }

    public /* synthetic */ OpenAiChatModelProvider(Function0 function0, Function0 function02, Function0 function03, Function0 function04, CoroutineScope coroutineScope, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 1) != 0) {
            function0 = OpenAiChatModelProvider::_init_$lambda$0;
        }
        if ((n & 2) != 0) {
            function02 = OpenAiChatModelProvider::_init_$lambda$1;
        }
        if ((n & 4) != 0) {
            function03 = OpenAiChatModelProvider::_init_$lambda$2;
        }
        if ((n & 8) != 0) {
            function04 = OpenAiChatModelProvider::_init_$lambda$3;
        }
        if ((n & 0x10) != 0) {
            coroutineScope = ChatModelProviderCoroutineScopeService.Companion.getInstance().getCoroutineScope();
        }
        this((Function0<? extends StudioBotSettingsNotificationService>)function0, (Function0<? extends StudioBotFlags>)function02, (Function0<? extends ModelDataStateManager>)function03, (Function0<? extends RemoteModelProvidersApiKeyService>)function04, coroutineScope);
    }

    @Override
    @NotNull
    public String getName() {
        return this.name;
    }

    @NotNull
    public final LoadingCache<ApiClientParameters, ChatApi> getChatClientCache$aiplugin_backends_third_party() {
        return this.chatClientCache;
    }

    @Override
    @NotNull
    public StateFlow<ChatModelProviderState> getV1State() {
        return this.v1State;
    }

    @NotNull
    public final ChatApi getChatApi$aiplugin_backends_third_party(@NotNull ApiClientParameters param) {
        Intrinsics.checkNotNullParameter((Object)param, (String)"param");
        OpenAIClientAsync clientAsync = OpenAIOkHttpClientAsync.Companion.builder().baseUrl(param.getBaseUrl()).apiKey(param.getApiKey()).build();
        return new OpenAiChatImpl(clientAsync, true, true, null, 8, null);
    }

    /*
     * WARNING - void declaration
     */
    @NotNull
    public final ChatModelProviderState getChatModelState() {
        void $this$flatMapTo$iv$iv;
        if (!((StudioBotFlags)this.studioBotFlags.invoke()).isRemoteModelsEnabled()) {
            return ChatModelProviderState.Unavailable.INSTANCE;
        }
        List<ProviderDetails> savedProviders = RemoteModelProviders.INSTANCE.remoteProvidersFromSettings((ModelDataStateManager)this.modelDataStateManager.invoke(), RemoteModelProvideType.OpenAI);
        Iterable $this$flatMap$iv = savedProviders;
        boolean $i$f$flatMap = false;
        Iterable iterable = $this$flatMap$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$flatMapTo = false;
        for (Object element$iv$iv : $this$flatMapTo$iv$iv) {
            void $this$mapTo$iv$iv;
            void $this$map$iv;
            ModelDetails it;
            void $this$filterTo$iv$iv;
            ProviderDetails provider = (ProviderDetails)element$iv$iv;
            boolean bl = false;
            Iterable $this$filter$iv = provider.getModelList();
            boolean $i$f$filter = false;
            Iterable iterable2 = $this$filter$iv;
            Collection destination$iv$iv2 = new ArrayList();
            boolean $i$f$filterTo = false;
            for (Object element$iv$iv2 : $this$filterTo$iv$iv) {
                it = (ModelDetails)element$iv$iv2;
                boolean bl2 = false;
                if (!it.getEnabled()) continue;
                destination$iv$iv2.add(element$iv$iv2);
            }
            $this$filter$iv = (List)destination$iv$iv2;
            boolean $i$f$map = false;
            $this$filterTo$iv$iv = $this$map$iv;
            destination$iv$iv2 = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            for (Object item$iv$iv : $this$mapTo$iv$iv) {
                it = (ModelDetails)item$iv$iv;
                Collection collection = destination$iv$iv2;
                boolean bl3 = false;
                collection.add(this.toModelConfig(provider.getProviderUUID(), it));
            }
            Iterable list$iv$iv = (List)destination$iv$iv2;
            CollectionsKt.addAll((Collection)destination$iv$iv, (Iterable)list$iv$iv);
        }
        List configs = (List)destination$iv$iv;
        return ChatModelProviderState.Companion.invoke(configs);
    }

    @Override
    @Nullable
    public com.android.tools.idea.studiobot.Model getModel(@NotNull ModelId modelId) {
        Intrinsics.checkNotNullParameter((Object)modelId, (String)"modelId");
        if (!((StudioBotFlags)this.studioBotFlags.invoke()).isRemoteModelsEnabled() || ModelId.Companion.isDefault(modelId)) {
            return null;
        }
        if (!Intrinsics.areEqual((Object)((ModelId.Custom)modelId).getProviderClass(), (Object)PROVIDER_CLASS)) {
            return null;
        }
        Pair<ProviderDetails, ModelDetails> pair = RemoteModelProviders.INSTANCE.findModelDetails((ModelDataStateManager)this.modelDataStateManager.invoke(), RemoteModelProvideType.OpenAI, ((ModelId.Custom)modelId).getProviderName(), ((ModelId.Custom)modelId).getId());
        ProviderDetails remoteModelProvider = (ProviderDetails)pair.component1();
        ModelDetails model2 = (ModelDetails)pair.component2();
        if (remoteModelProvider == null || model2 == null || !model2.getEnabled()) {
            return null;
        }
        ModelConfig modelConfig = this.toModelConfig(remoteModelProvider.getProviderUUID(), model2);
        ProviderSettings providerSettings = remoteModelProvider.getProviderData();
        Object object = providerSettings instanceof ProviderData.RemoteProviderData ? (ProviderData.RemoteProviderData)providerSettings : null;
        if (object == null || (object = ((ProviderData.RemoteProviderData)object).getUrl()) == null) {
            return null;
        }
        Object baseUrl = object;
        Function0 chatApiProvider = () -> OpenAiChatModelProvider.getModel$lambda$0(this, remoteModelProvider, (String)baseUrl);
        return new OpenAiModel(modelConfig, model2.getIdentifier(), (Function0<? extends ChatApi>)chatApiProvider);
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public final Object fetchModels(@NotNull String var1_1, @NotNull String var2_2, @NotNull String var3_3, @NotNull String var4_4, @NotNull Continuation<? super List<ModelDetails>> $completion) {
        if (!($completion instanceof fetchModels.1)) ** GOTO lbl-1000
        var19_6 = $completion;
        if ((var19_6.label & -2147483648) != 0) {
            var19_6.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ OpenAiChatModelProvider this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.fetchModels(null, null, null, null, (Continuation<? super List<ModelDetails>>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var20_8 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                client = OpenAIOkHttpClientAsync.Companion.builder().baseUrl((String)baseUrl).apiKey((String)apiKey).build();
                $continuation.label = 1;
                v0 = this.fetchModelData(client, (Continuation<? super List<Model>>)$continuation);
                if (v0 == var20_8) {
                    return var20_8;
                }
                ** GOTO lbl21
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl21:
                // 2 sources

                openAiModels = (List)v0;
                $this$sortedByDescending$iv = openAiModels;
                $i$f$sortedByDescending = false;
                $this$filter$iv = CollectionsKt.sortedWith((Iterable)$this$sortedByDescending$iv, (Comparator)new Comparator(){

                    public final int compare(T a, T b) {
                        Model it = (Model)b;
                        boolean bl = false;
                        Comparable comparable = (Comparable)OpenAiChatModelProviderKt.getModelCreatedOrDefault(it);
                        it = (Model)a;
                        Comparable comparable2 = comparable;
                        bl = false;
                        return ComparisonsKt.compareValues((Comparable)comparable2, (Comparable)((Comparable)OpenAiChatModelProviderKt.getModelCreatedOrDefault(it)));
                    }
                });
                $i$f$filter = false;
                var10_13 = $this$filter$iv;
                destination$iv$iv = new ArrayList<E>();
                $i$f$filterTo = false;
                for (T element$iv$iv : $this$filterTo$iv$iv) {
                    p0 = (Model)element$iv$iv;
                    $i$a$-filter-OpenAiChatModelProvider$fetchModels$3 = false;
                    if (!OpenAiUtilsKt.shouldIncludeModel(p0)) continue;
                    destination$iv$iv.add(element$iv$iv);
                }
                $this$map$iv = (List)destination$iv$iv;
                $i$f$map = false;
                $this$filterTo$iv$iv = $this$map$iv;
                destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                $i$f$mapTo = false;
                for (T item$iv$iv : $this$mapTo$iv$iv) {
                    p0 = (Model)item$iv$iv;
                    var17_20 = destination$iv$iv;
                    $i$a$-map-OpenAiChatModelProvider$fetchModels$4 = false;
                    var17_20.add(this.toModelDetails((Model)it));
                }
                return (List)destination$iv$iv;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    private final Object fetchModelData(OpenAIClientAsync var1_1, Continuation<? super List<Model>> $completion) {
        if (!($completion instanceof fetchModelData.1)) ** GOTO lbl-1000
        var5_3 = $completion;
        if ((var5_3.label & -2147483648) != 0) {
            var5_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ OpenAiChatModelProvider this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return OpenAiChatModelProvider.access$fetchModelData(this.this$0, null, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var6_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                openAiModels = new ArrayList<E>();
                $continuation.L$0 = openAiModels;
                $continuation.label = 1;
                v0 = BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>((List<Model>)openAiModels, (OpenAIClientAsync)client, null){
                    Object L$0;
                    Object L$1;
                    int label;
                    final /* synthetic */ List<Model> $openAiModels;
                    final /* synthetic */ OpenAIClientAsync $client;
                    {
                        this.$openAiModels = $openAiModels;
                        this.$client = $client;
                        super(2, $completion);
                    }

                    /*
                     * Unable to fully structure code
                     */
                    public final Object invokeSuspend(Object var1_1) {
                        var4_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                        switch (this.label) {
                            case 0: {
                                ResultKt.throwOnFailure((Object)var1_1);
                                var3_4 = responsePage = new Ref.ObjectRef();
                                v0 = Duration.ofSeconds(10L);
                                Intrinsics.checkNotNullExpressionValue((Object)v0, (String)"ofSeconds(...)");
                                this.L$0 = responsePage;
                                this.L$1 = var3_4;
                                this.label = 1;
                                v1 = TimeKt.withTimeout((Duration)v0, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super ModelListPageAsync>, Object>(this.$client, null){
                                    int label;
                                    final /* synthetic */ OpenAIClientAsync $client;
                                    {
                                        this.$client = $client;
                                        super(2, $completion);
                                    }

                                    /*
                                     * WARNING - void declaration
                                     * Enabled force condition propagation
                                     * Lifted jumps to return sites
                                     */
                                    public final Object invokeSuspend(Object object) {
                                        Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                        switch (this.label) {
                                            case 0: {
                                                ResultKt.throwOnFailure((Object)object);
                                                this.label = 1;
                                                Object object3 = FutureKt.await((CompletionStage)this.$client.models().list(), (Continuation)((Continuation)this));
                                                if (object3 != object2) return object3;
                                                return object2;
                                            }
                                            case 1: {
                                                void $result;
                                                ResultKt.throwOnFailure((Object)$result);
                                                Object object3 = $result;
                                                return object3;
                                            }
                                        }
                                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                    }

                                    public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                                    }

                                    public final Object invoke(CoroutineScope p1, Continuation<? super ModelListPageAsync> p2) {
                                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                                    }
                                }), (Continuation)((Continuation)this));
                                if (v1 == var4_2) {
                                    return var4_2;
                                }
                                ** GOTO lbl20
                            }
                            case 1: {
                                var3_4 = (Ref.ObjectRef)this.L$1;
                                responsePage = (Ref.ObjectRef)this.L$0;
                                ResultKt.throwOnFailure((Object)$result);
                                v1 = $result;
lbl20:
                                // 2 sources

                                var3_4.element = v1;
                                v2 = responsePage.element;
                                Intrinsics.checkNotNullExpressionValue((Object)v2, (String)"element");
                                OpenAiApiResponseValidator.INSTANCE.execute((ModelListPageAsync)v2);
                                this.$openAiModels.addAll(((ModelListPageAsync)responsePage.element).data());
lbl26:
                                // 2 sources

                                while (((ModelListPageAsync)responsePage.element).hasNextPage()) {
                                    var3_4 = responsePage;
                                    v3 = Duration.ofSeconds(10L);
                                    Intrinsics.checkNotNullExpressionValue((Object)v3, (String)"ofSeconds(...)");
                                    this.L$0 = responsePage;
                                    this.L$1 = var3_4;
                                    this.label = 2;
                                    v4 = TimeKt.withTimeout((Duration)v3, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super ModelListPageAsync>, Object>((Ref.ObjectRef<ModelListPageAsync>)responsePage, null){
                                        int label;
                                        final /* synthetic */ Ref.ObjectRef<ModelListPageAsync> $responsePage;
                                        {
                                            this.$responsePage = $responsePage;
                                            super(2, $completion);
                                        }

                                        /*
                                         * WARNING - void declaration
                                         * Enabled force condition propagation
                                         * Lifted jumps to return sites
                                         */
                                        public final Object invokeSuspend(Object object) {
                                            Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                            switch (this.label) {
                                                case 0: {
                                                    ResultKt.throwOnFailure((Object)object);
                                                    this.label = 1;
                                                    Object object3 = FutureKt.await((CompletionStage)((ModelListPageAsync)this.$responsePage.element).nextPage(), (Continuation)((Continuation)this));
                                                    if (object3 != object2) return object3;
                                                    return object2;
                                                }
                                                case 1: {
                                                    void $result;
                                                    ResultKt.throwOnFailure((Object)$result);
                                                    Object object3 = $result;
                                                    return object3;
                                                }
                                            }
                                            throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                        }

                                        public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                                            return (Continuation)new /* invalid duplicate definition of identical inner class */;
                                        }

                                        public final Object invoke(CoroutineScope p1, Continuation<? super ModelListPageAsync> p2) {
                                            return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                                        }
                                    }), (Continuation)((Continuation)this));
                                    if (v4 == var4_2) {
                                        return var4_2;
                                    }
                                    ** GOTO lbl43
                                }
                                break;
                            }
                            case 2: {
                                var3_4 = (Ref.ObjectRef)this.L$1;
                                responsePage = (Ref.ObjectRef)this.L$0;
                                ResultKt.throwOnFailure((Object)$result);
                                v4 = $result;
lbl43:
                                // 2 sources

                                var3_4.element = v4;
                                v5 = responsePage.element;
                                Intrinsics.checkNotNullExpressionValue((Object)v5, (String)"element");
                                OpenAiApiResponseValidator.INSTANCE.execute((ModelListPageAsync)v5);
                                this.$openAiModels.addAll(((ModelListPageAsync)responsePage.element).data());
                                ** GOTO lbl26
                            }
                        }
                        return Unit.INSTANCE;
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (Continuation)$continuation);
                if (v0 == var6_5) {
                    return var6_5;
                }
                ** GOTO lbl23
            }
            case 1: {
                openAiModels = (List)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl23:
                // 2 sources

                return openAiModels;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private final ModelConfig toModelConfig(String providerUUID, ModelDetails model2) {
        Pair<Integer, Integer> pair = OpenAiUtilsKt.tokenLimit(model2.getIdentifier());
        int hardcodedInputLimit = ((Number)pair.component1()).intValue();
        int hardcodedOutputLimit = ((Number)pair.component2()).intValue();
        int inputTokenLimit = model2.getInputTokenLimit() > 0 ? model2.getInputTokenLimit() : hardcodedInputLimit;
        int outputTokenLimit = model2.getOutputTokenLimit() > 0 ? model2.getOutputTokenLimit() : hardcodedOutputLimit;
        String string = model2.getIdentifier();
        String string2 = model2.getName();
        Set set = OpenAiChatModelProviderKt.access$getSUPPORTED_BLOB_TYPES$p();
        return new ModelConfig(string, PROVIDER_CLASS, providerUUID, string2, null, set, inputTokenLimit, outputTokenLimit, true, true, false, null, false, false, false, 26640, null);
    }

    private final ModelDetails toModelDetails(Model model2) {
        Integer contextLength;
        Object object;
        String modelId = model2.id();
        Pair<Integer, Integer> pair = OpenAiUtilsKt.tokenLimit(modelId);
        int hardcodedInputLimit = ((Number)pair.component1()).intValue();
        int hardcodedOutputLimit = ((Number)pair.component2()).intValue();
        Map additionalProperties = model2._additionalProperties();
        Object object2 = this;
        try {
            OpenAiChatModelProvider $this$toModelDetails_u24lambda_u240 = object2;
            boolean bl = false;
            Object object3 = (JsonValue)additionalProperties.get("context_length");
            if (object3 == null || (object3 = (Integer)object3.convert(Integer.TYPE)) == null) {
                JsonValue jsonValue = (JsonValue)additionalProperties.get("input_token_limit");
                object3 = jsonValue != null ? (Integer)jsonValue.convert(Integer.TYPE) : null;
            }
            object = Result.constructor-impl((Object)object3);
        }
        catch (Throwable throwable) {
            object = Result.constructor-impl((Object)ResultKt.createFailure((Throwable)throwable));
        }
        object2 = object;
        Integer n = contextLength = (Integer)(Result.isFailure-impl((Object)object2) ? null : object2);
        return new ModelDetails(modelId, modelId, false, null, n != null ? n : hardcodedInputLimit, hardcodedOutputLimit, OpenAiChatModelProviderKt.getModelCreatedOrDefault(model2), null, 136, null);
    }

    private static final StudioBotSettingsNotificationService _init_$lambda$0() {
        return StudioBotSettingsNotificationService.Companion.getInstance();
    }

    private static final StudioBotFlags _init_$lambda$1() {
        return StudioBotFlags.Companion.getInstance();
    }

    private static final ModelDataStateManager _init_$lambda$2() {
        return ModelDataStateManager.Companion.getInstance();
    }

    private static final RemoteModelProvidersApiKeyService _init_$lambda$3() {
        return RemoteModelProvidersApiKeyService.Companion.getInstance();
    }

    private static final ChatApi getModel$lambda$0(OpenAiChatModelProvider this$0, ProviderDetails $remoteModelProvider, String $baseUrl) {
        String string = ((RemoteModelProvidersApiKeyService)this$0.apiKeyService.invoke()).getApiKey($remoteModelProvider.getProviderUUID());
        if (string == null) {
            string = "";
        }
        String apiKey2 = string;
        return (ChatApi)this$0.chatClientCache.get((Object)new ApiClientParameters($baseUrl, apiKey2));
    }

    public OpenAiChatModelProvider() {
        this(null, null, null, null, null, 31, null);
    }

    public static final /* synthetic */ Object access$fetchModelData(OpenAiChatModelProvider $this, OpenAIClientAsync client2, Continuation $completion) {
        return $this.fetchModelData(client2, (Continuation<? super List<Model>>)$completion);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\"\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0002\b\n\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0002\b\u0080\b\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0005\u0010\u0006J\t\u0010\n\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u000b\u001a\u00020\u0003H\u00c6\u0003J\u001d\u0010\f\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\r\u001a\u00020\u000e2\b\u0010\u000f\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0010\u001a\u00020\u0011H\u00d6\u0081\u0004J\n\u0010\u0012\u001a\u00020\u0003H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\bR\u0011\u0010\u0004\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\b\u00a8\u0006\u0013"}, d2={"Lcom/android/studio/ml/backends/openai/OpenAiChatModelProvider$ApiClientParameters;", "", "baseUrl", "", "apiKey", "<init>", "(Ljava/lang/String;Ljava/lang/String;)V", "getBaseUrl", "()Ljava/lang/String;", "getApiKey", "component1", "component2", "copy", "equals", "", "other", "hashCode", "", "toString", "aiplugin.backends.third-party"})
    public static final class ApiClientParameters {
        @NotNull
        private final String baseUrl;
        @NotNull
        private final String apiKey;

        public ApiClientParameters(@NotNull String baseUrl, @NotNull String apiKey2) {
            Intrinsics.checkNotNullParameter((Object)baseUrl, (String)"baseUrl");
            Intrinsics.checkNotNullParameter((Object)apiKey2, (String)"apiKey");
            this.baseUrl = baseUrl;
            this.apiKey = apiKey2;
        }

        @NotNull
        public final String getBaseUrl() {
            return this.baseUrl;
        }

        @NotNull
        public final String getApiKey() {
            return this.apiKey;
        }

        @NotNull
        public final String component1() {
            return this.baseUrl;
        }

        @NotNull
        public final String component2() {
            return this.apiKey;
        }

        @NotNull
        public final ApiClientParameters copy(@NotNull String baseUrl, @NotNull String apiKey2) {
            Intrinsics.checkNotNullParameter((Object)baseUrl, (String)"baseUrl");
            Intrinsics.checkNotNullParameter((Object)apiKey2, (String)"apiKey");
            return new ApiClientParameters(baseUrl, apiKey2);
        }

        public static /* synthetic */ ApiClientParameters copy$default(ApiClientParameters apiClientParameters, String string, String string2, int n, Object object) {
            if ((n & 1) != 0) {
                string = apiClientParameters.baseUrl;
            }
            if ((n & 2) != 0) {
                string2 = apiClientParameters.apiKey;
            }
            return apiClientParameters.copy(string, string2);
        }

        @NotNull
        public String toString() {
            return "ApiClientParameters(baseUrl=" + this.baseUrl + ", apiKey=" + this.apiKey + ")";
        }

        public int hashCode() {
            int result2 = this.baseUrl.hashCode();
            result2 = result2 * 31 + this.apiKey.hashCode();
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof ApiClientParameters)) {
                return false;
            }
            ApiClientParameters apiClientParameters = (ApiClientParameters)other;
            if (!Intrinsics.areEqual((Object)this.baseUrl, (Object)apiClientParameters.baseUrl)) {
                return false;
            }
            return Intrinsics.areEqual((Object)this.apiKey, (Object)apiClientParameters.apiKey);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0014\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0002\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0007"}, d2={"Lcom/android/studio/ml/backends/openai/OpenAiChatModelProvider$Companion;", "", "<init>", "()V", "PROVIDER_CLASS", "", "MODELS_PATH", "aiplugin.backends.third-party"})
    public static final class Companion {
        private Companion() {
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}

