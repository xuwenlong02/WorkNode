/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.anthropic.client.AnthropicClientAsync
 *  com.anthropic.client.okhttp.AnthropicOkHttpClientAsync
 *  com.anthropic.client.okhttp.AnthropicOkHttpClientAsync$Builder
 *  com.anthropic.models.messages.MessageCreateParams$Builder
 *  com.anthropic.models.messages.Model
 *  com.anthropic.models.messages.Model$Value
 *  com.anthropic.models.messages.ThinkingConfigAdaptive
 *  com.anthropic.models.messages.ThinkingConfigAdaptive$Display
 *  com.anthropic.models.messages.ThinkingConfigDisabled
 *  com.anthropic.models.models.ModelInfo
 *  com.anthropic.models.models.ModelListPageAsync
 *  kotlin.Metadata
 *  kotlin.Pair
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
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.Regex
 *  kotlin.text.StringsKt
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
 *  kotlinx.datetime.ConvertersKt
 *  kotlinx.datetime.Instant
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.backends.anthropic;

import com.android.studio.ml.ChatModelProvider;
import com.android.studio.ml.ChatModelProviderCoroutineScopeService;
import com.android.studio.ml.ChatModelProviderState;
import com.android.studio.ml.backends.RemoteModelProvideType;
import com.android.studio.ml.backends.RemoteModelProviders;
import com.android.studio.ml.backends.anthropic.AnthropicChatModelProvider;
import com.android.studio.ml.backends.anthropic.AnthropicChatModelProvider$special$;
import com.android.studio.ml.backends.anthropic.AnthropicChatModelProviderKt;
import com.android.studio.ml.backends.anthropic.AnthropicModel;
import com.android.studio.ml.backends.settings.RemoteModelProvidersApiKeyService;
import com.android.studio.ml.bot.StudioBotFlags;
import com.android.studio.ml.bot.configuration.StudioBotSettingsNotificationService;
import com.android.studio.ml.modelproviders.data.ModelDataStateManager;
import com.android.studio.ml.modelproviders.data.ModelDetails;
import com.android.studio.ml.modelproviders.data.ProviderData;
import com.android.studio.ml.modelproviders.data.ProviderDetails;
import com.android.studio.ml.modelproviders.data.ProviderSettings;
import com.android.tools.idea.studiobot.MimeType;
import com.android.tools.idea.studiobot.ModelConfig;
import com.android.tools.idea.studiobot.ThinkingConfig;
import com.anthropic.client.AnthropicClientAsync;
import com.anthropic.client.okhttp.AnthropicOkHttpClientAsync;
import com.anthropic.models.messages.MessageCreateParams;
import com.anthropic.models.messages.Model;
import com.anthropic.models.messages.ThinkingConfigAdaptive;
import com.anthropic.models.messages.ThinkingConfigDisabled;
import com.anthropic.models.models.ModelInfo;
import com.anthropic.models.models.ModelListPageAsync;
import com.google.studiobot.agentsdk.models.ModelId;
import java.time.Duration;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.List;
import java.util.Set;
import java.util.concurrent.CompletionStage;
import kotlin.Metadata;
import kotlin.Pair;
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
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.Regex;
import kotlin.text.StringsKt;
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
import kotlinx.datetime.ConvertersKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000t\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0003\b\u0016\u0018\u0000 /2\u00020\u0001:\u0001/BA\u0012\u000e\b\u0002\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u0012\u000e\b\u0002\u0010\u0005\u001a\b\u0012\u0004\u0012\u00020\u00060\u0003\u0012\u000e\b\u0002\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\b0\u0003\u0012\b\b\u0002\u0010\t\u001a\u00020\n\u00a2\u0006\u0004\b\u000b\u0010\fJ\b\u0010\u001a\u001a\u00020\u0017H\u0002J\u0012\u0010\u001b\u001a\u0004\u0018\u00010\u001c2\u0006\u0010\u001d\u001a\u00020\u001eH\u0016J4\u0010\u001f\u001a\b\u0012\u0004\u0012\u00020!0 2\u0006\u0010\"\u001a\u00020\u000e2\u0006\u0010\u000f\u001a\u00020\u000e2\u0006\u0010\r\u001a\u00020\u000e2\u0006\u0010#\u001a\u00020\u000eH\u0096@\u00a2\u0006\u0002\u0010$J \u0010%\u001a\u00020&2\u0006\u0010\"\u001a\u00020\u000e2\u0006\u0010\u001d\u001a\u00020\u000e2\u0006\u0010'\u001a\u00020\u000eH\u0002J \u0010(\u001a\u00020!2\u0006\u0010\u001d\u001a\u00020\u000e2\u0006\u0010'\u001a\u00020\u000e2\u0006\u0010)\u001a\u00020*H\u0002J\u001c\u0010+\u001a\u00020\u00112\u0006\u0010\r\u001a\u00020\u000e2\n\b\u0002\u0010\u000f\u001a\u0004\u0018\u00010\u000eH\u0002J\u0010\u0010,\u001a\u00020-2\u0006\u0010.\u001a\u00020\u000eH\u0002R\u0014\u0010\u0005\u001a\b\u0012\u0004\u0012\u00020\u00060\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\b0\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0010\u0010\r\u001a\u0004\u0018\u00010\u000eX\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u0010\u0010\u000f\u001a\u0004\u0018\u00010\u000eX\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u0010\u0010\u0010\u001a\u0004\u0018\u00010\u0011X\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0012\u001a\u00020\u000eX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0013\u0010\u0014R\u001a\u0010\u0015\u001a\b\u0012\u0004\u0012\u00020\u00170\u0016X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0018\u0010\u0019\u00a8\u00060"}, d2={"Lcom/android/studio/ml/backends/anthropic/AnthropicChatModelProvider;", "Lcom/android/studio/ml/ChatModelProvider;", "notificationService", "Lkotlin/Function0;", "Lcom/android/studio/ml/bot/configuration/StudioBotSettingsNotificationService;", "modelDataStateManager", "Lcom/android/studio/ml/modelproviders/data/ModelDataStateManager;", "apiKeyService", "Lcom/android/studio/ml/backends/settings/RemoteModelProvidersApiKeyService;", "coroutineScope", "Lkotlinx/coroutines/CoroutineScope;", "<init>", "(Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlinx/coroutines/CoroutineScope;)V", "apiKey", "", "baseUrl", "clientAsync", "Lcom/anthropic/client/AnthropicClientAsync;", "name", "getName", "()Ljava/lang/String;", "v1State", "Lkotlinx/coroutines/flow/StateFlow;", "Lcom/android/studio/ml/ChatModelProviderState;", "getV1State", "()Lkotlinx/coroutines/flow/StateFlow;", "getChatModelState", "getModel", "Lcom/android/tools/idea/studiobot/Model;", "modelId", "Lcom/google/studiobot/agentsdk/models/ModelId;", "fetchModels", "", "Lcom/android/studio/ml/modelproviders/data/ModelDetails;", "providerUUID", "apiKeyHeader", "(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "toModelConfig", "Lcom/android/tools/idea/studiobot/ModelConfig;", "modelDisplayName", "toModelDetails", "modelReleaseDate", "Lkotlinx/datetime/Instant;", "clientForKey", "outputTokenLimit", "", "id", "Companion", "aiplugin.backends.third-party"})
@SourceDebugExtension(value={"SMAP\nAnthropicChatModelProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 AnthropicChatModelProvider.kt\ncom/android/studio/ml/backends/anthropic/AnthropicChatModelProvider\n+ 2 Transform.kt\nkotlinx/coroutines/flow/FlowKt__TransformKt\n+ 3 Emitters.kt\nkotlinx/coroutines/flow/FlowKt__EmittersKt\n+ 4 SafeCollector.common.kt\nkotlinx/coroutines/flow/internal/SafeCollector_commonKt\n+ 5 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,251:1\n49#2:252\n51#2:256\n46#3:253\n51#3:255\n105#4:254\n1391#5:257\n1480#5,2:258\n777#5:260\n873#5,2:261\n1586#5:263\n1661#5,3:264\n1482#5,3:267\n1080#5:270\n1586#5:271\n1661#5,3:272\n*S KotlinDebug\n*F\n+ 1 AnthropicChatModelProvider.kt\ncom/android/studio/ml/backends/anthropic/AnthropicChatModelProvider\n*L\n78#1:252\n78#1:256\n78#1:253\n78#1:255\n78#1:254\n86#1:257\n86#1:258,2\n87#1:260\n87#1:261,2\n87#1:263\n87#1:264,3\n86#1:267,3\n120#1:270\n121#1:271\n121#1:272,3\n*E\n"})
public class AnthropicChatModelProvider
implements ChatModelProvider {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Function0<ModelDataStateManager> modelDataStateManager;
    @NotNull
    private final Function0<RemoteModelProvidersApiKeyService> apiKeyService;
    @Nullable
    private String apiKey;
    @Nullable
    private String baseUrl;
    @Nullable
    private AnthropicClientAsync clientAsync;
    @NotNull
    private final String name;
    @NotNull
    private final StateFlow<ChatModelProviderState> v1State;
    @NotNull
    public static final String PROVIDER_CLASS = "anthropic";
    @NotNull
    private static final String API_VERSION = "/v1";
    @NotNull
    public static final String MODELS_ENDPOINT = "/models";
    @NotNull
    public static final String MODELS_PATH = "/v1/models";
    @NotNull
    private static final Regex VERSION_PATTERN = new Regex("/v\\d+$");

    /*
     * WARNING - void declaration
     */
    public AnthropicChatModelProvider(@NotNull Function0<? extends StudioBotSettingsNotificationService> notificationService, @NotNull Function0<? extends ModelDataStateManager> modelDataStateManager, @NotNull Function0<? extends RemoteModelProvidersApiKeyService> apiKeyService, @NotNull CoroutineScope coroutineScope) {
        void $this$map$iv;
        Intrinsics.checkNotNullParameter(notificationService, (String)"notificationService");
        Intrinsics.checkNotNullParameter(modelDataStateManager, (String)"modelDataStateManager");
        Intrinsics.checkNotNullParameter(apiKeyService, (String)"apiKeyService");
        Intrinsics.checkNotNullParameter((Object)coroutineScope, (String)"coroutineScope");
        this.modelDataStateManager = modelDataStateManager;
        this.apiKeyService = apiKeyService;
        this.name = PROVIDER_CLASS;
        Flow<Unit> flow = ((StudioBotSettingsNotificationService)notificationService.invoke()).notificationsFlow(null);
        boolean $i$f$map = false;
        void $this$unsafeTransform$iv$iv = $this$map$iv;
        boolean $i$f$unsafeTransform = false;
        boolean $i$f$unsafeFlow = false;
        this.v1State = FlowKt.stateIn((Flow)((Flow)new Flow<ChatModelProviderState>((Flow)$this$unsafeTransform$iv$iv, this){
            final /* synthetic */ Flow $this_unsafeTransform$inlined;
            final /* synthetic */ AnthropicChatModelProvider this$0;
            {
                this.$this_unsafeTransform$inlined = flow;
                this.this$0 = anthropicChatModelProvider;
            }

            public Object collect(FlowCollector collector2, Continuation $completion) {
                Continuation continuation = $completion;
                FlowCollector $this$unsafeTransform_u24lambda_u240 = collector2;
                boolean bl = false;
                Object object = this.$this_unsafeTransform$inlined.collect(new FlowCollector($this$unsafeTransform_u24lambda_u240, this.this$0){
                    final /* synthetic */ FlowCollector $this_unsafeFlow;
                    final /* synthetic */ AnthropicChatModelProvider this$0;
                    {
                        this.$this_unsafeFlow = $receiver;
                        this.this$0 = anthropicChatModelProvider;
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
                                $i$a$-map-AnthropicChatModelProvider$v1State$1 = false;
                                $continuation.label = 1;
                                v0 = var9_10.emit((Object)AnthropicChatModelProvider.access$getChatModelState(this.this$0), (Continuation)$continuation);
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

    public /* synthetic */ AnthropicChatModelProvider(Function0 function0, Function0 function02, Function0 function03, CoroutineScope coroutineScope, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 1) != 0) {
            function0 = AnthropicChatModelProvider::_init_$lambda$0;
        }
        if ((n & 2) != 0) {
            function02 = AnthropicChatModelProvider::_init_$lambda$1;
        }
        if ((n & 4) != 0) {
            function03 = AnthropicChatModelProvider::_init_$lambda$2;
        }
        if ((n & 8) != 0) {
            coroutineScope = ChatModelProviderCoroutineScopeService.Companion.getInstance().getCoroutineScope();
        }
        this((Function0<? extends StudioBotSettingsNotificationService>)function0, (Function0<? extends ModelDataStateManager>)function02, (Function0<? extends RemoteModelProvidersApiKeyService>)function03, coroutineScope);
    }

    @Override
    @NotNull
    public String getName() {
        return this.name;
    }

    @Override
    @NotNull
    public StateFlow<ChatModelProviderState> getV1State() {
        return this.v1State;
    }

    /*
     * WARNING - void declaration
     */
    private final ChatModelProviderState getChatModelState() {
        void $this$flatMapTo$iv$iv;
        if (!StudioBotFlags.Companion.getInstance().isRemoteModelsEnabled()) {
            return ChatModelProviderState.Unavailable.INSTANCE;
        }
        List<ProviderDetails> savedProviders = RemoteModelProviders.INSTANCE.remoteProvidersFromSettings((ModelDataStateManager)this.modelDataStateManager.invoke(), RemoteModelProvideType.Anthropic);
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
                collection.add(this.toModelConfig(provider.getProviderUUID(), it.getIdentifier(), it.getName()));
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
        ProviderData.RemoteProviderData remoteProviderData;
        Intrinsics.checkNotNullParameter((Object)modelId, (String)"modelId");
        if (!StudioBotFlags.Companion.getInstance().isRemoteModelsEnabled() || ModelId.Companion.isDefault(modelId)) {
            return null;
        }
        if (!Intrinsics.areEqual((Object)((ModelId.Custom)modelId).getProviderClass(), (Object)PROVIDER_CLASS)) {
            return null;
        }
        Pair<ProviderDetails, ModelDetails> pair = RemoteModelProviders.INSTANCE.findModelDetails((ModelDataStateManager)this.modelDataStateManager.invoke(), RemoteModelProvideType.Anthropic, ((ModelId.Custom)modelId).getProviderName(), ((ModelId.Custom)modelId).getId());
        ProviderDetails modelProvider = (ProviderDetails)pair.component1();
        ModelDetails model2 = (ModelDetails)pair.component2();
        if (modelProvider == null || model2 == null || !model2.getEnabled()) {
            return null;
        }
        ModelConfig modelConfig = this.toModelConfig(modelProvider.getProviderUUID(), model2.getIdentifier(), model2.getName());
        ProviderSettings providerSettings = modelProvider.getProviderData();
        ProviderData.RemoteProviderData remoteProviderData2 = remoteProviderData = providerSettings instanceof ProviderData.RemoteProviderData ? (ProviderData.RemoteProviderData)providerSettings : null;
        String baseUrl = remoteProviderData2 != null ? remoteProviderData2.getUrl() : null;
        Function0 clientProvider = () -> AnthropicChatModelProvider.getModel$lambda$0(this, modelProvider, baseUrl);
        return new AnthropicModel(modelConfig, model2.getIdentifier(), clientProvider, null, 8, null);
    }

    @Nullable
    public Object fetchModels(@NotNull String providerUUID, @NotNull String baseUrl, @NotNull String apiKey2, @NotNull String apiKeyHeader, @NotNull Continuation<? super List<ModelDetails>> $completion) {
        return AnthropicChatModelProvider.fetchModels$suspendImpl(this, providerUUID, baseUrl, apiKey2, apiKeyHeader, $completion);
    }

    /*
     * Unable to fully structure code
     */
    static /* synthetic */ Object fetchModels$suspendImpl(AnthropicChatModelProvider var0, String var1_1, String var2_2, String var3_3, String var4_4, Continuation<? super List<ModelDetails>> $completion) {
        if (!($completion instanceof fetchModels.1)) ** GOTO lbl-1000
        var19_6 = $completion;
        if ((var19_6.label & -2147483648) != 0) {
            var19_6.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(var0, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ AnthropicChatModelProvider this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return AnthropicChatModelProvider.fetchModels$suspendImpl(this.this$0, null, null, null, null, (Continuation<? super List<ModelDetails>>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var20_8 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                client = $this.clientForKey((String)apiKey, (String)baseUrl);
                $continuation.L$0 = $this;
                $continuation.label = 1;
                v0 = BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super ModelListPageAsync>, Object>(client, null){
                    int label;
                    final /* synthetic */ AnthropicClientAsync $client;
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
                                Duration duration = Duration.ofSeconds(5L);
                                Intrinsics.checkNotNullExpressionValue((Object)duration, (String)"ofSeconds(...)");
                                this.label = 1;
                                Object object3 = TimeKt.withTimeout((Duration)duration, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super ModelListPageAsync>, Object>(this.$client, null){
                                    int label;
                                    final /* synthetic */ AnthropicClientAsync $client;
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
                }), (Continuation)$continuation);
                if (v0 == var20_8) {
                    return var20_8;
                }
                ** GOTO lbl23
            }
            case 1: {
                $this = (AnthropicChatModelProvider)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl23:
                // 2 sources

                models = ((ModelListPageAsync)v0).data();
                $this$sortedByDescending$iv = models;
                $i$f$sortedByDescending = false;
                $this$map$iv = CollectionsKt.sortedWith((Iterable)$this$sortedByDescending$iv, (Comparator)new Comparator(){

                    public final int compare(T a, T b) {
                        ModelInfo it = (ModelInfo)b;
                        boolean bl = false;
                        Comparable comparable = AnthropicChatModelProvider.Companion.getModelCreatedOrDefault$aiplugin_backends_third_party(it);
                        it = (ModelInfo)a;
                        Comparable comparable2 = comparable;
                        bl = false;
                        return ComparisonsKt.compareValues((Comparable)comparable2, (Comparable)AnthropicChatModelProvider.Companion.getModelCreatedOrDefault$aiplugin_backends_third_party(it));
                    }
                });
                $i$f$map = false;
                var10_13 = $this$map$iv;
                destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                $i$f$mapTo = false;
                for (T item$iv$iv : $this$mapTo$iv$iv) {
                    var15_18 = (ModelInfo)item$iv$iv;
                    var17_20 = destination$iv$iv;
                    $i$a$-map-AnthropicChatModelProvider$fetchModels$3 = false;
                    v1 = it.id();
                    v2 = it.displayName();
                    v3 = AnthropicChatModelProvider.Companion.getModelCreatedOrDefault$aiplugin_backends_third_party((ModelInfo)it).toInstant();
                    Intrinsics.checkNotNullExpressionValue((Object)v3, (String)"toInstant(...)");
                    var17_20.add($this.toModelDetails(v1, v2, ConvertersKt.toKotlinInstant((Instant)v3)));
                }
                return (List)destination$iv$iv;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private final ModelConfig toModelConfig(String providerUUID, String modelId, String modelDisplayName) {
        Set<MimeType> set = AnthropicChatModelProviderKt.getSupportedImageMimeTypes();
        int n = this.outputTokenLimit(modelId);
        return new ModelConfig(modelId, PROVIDER_CLASS, providerUUID, modelDisplayName, null, set, 200000, n, true, true, false, null, false, false, false, 26640, null);
    }

    private final ModelDetails toModelDetails(String modelId, String modelDisplayName, kotlinx.datetime.Instant modelReleaseDate) {
        return new ModelDetails(modelDisplayName, modelId, false, null, 200000, this.outputTokenLimit(modelId), modelReleaseDate, null, 136, null);
    }

    private final synchronized AnthropicClientAsync clientForKey(String apiKey2, String baseUrl) {
        AnthropicOkHttpClientAsync.Builder builder;
        AnthropicClientAsync anthropicClientAsync = this.clientAsync;
        if (anthropicClientAsync != null) {
            AnthropicClientAsync it = anthropicClientAsync;
            boolean bl = false;
            if (Intrinsics.areEqual((Object)this.apiKey, (Object)apiKey2) && Intrinsics.areEqual((Object)this.baseUrl, (Object)baseUrl)) {
                return it;
            }
        }
        AnthropicOkHttpClientAsync.Builder $this$clientForKey_u24lambda_u241 = builder = AnthropicOkHttpClientAsync.Companion.builder().fromEnv().apiKey(apiKey2);
        boolean bl = false;
        CharSequence charSequence = baseUrl;
        if (!(charSequence == null || StringsKt.isBlank((CharSequence)charSequence))) {
            $this$clientForKey_u24lambda_u241.baseUrl(baseUrl);
        }
        AnthropicClientAsync client2 = builder.build();
        this.apiKey = apiKey2;
        this.baseUrl = baseUrl;
        AnthropicClientAsync anthropicClientAsync2 = this.clientAsync;
        if (anthropicClientAsync2 != null) {
            anthropicClientAsync2.close();
        }
        this.clientAsync = client2;
        return client2;
    }

    static /* synthetic */ AnthropicClientAsync clientForKey$default(AnthropicChatModelProvider anthropicChatModelProvider, String string, String string2, int n, Object object) {
        if (object != null) {
            throw new UnsupportedOperationException("Super calls with default arguments not supported in this target, function: clientForKey");
        }
        if ((n & 2) != 0) {
            string2 = null;
        }
        return anthropicChatModelProvider.clientForKey(string, string2);
    }

    private final int outputTokenLimit(String id) {
        return switch (WhenMappings.$EnumSwitchMapping$0[Model.Companion.of(id).value().ordinal()]) {
            case 1, 2 -> 128000;
            default -> 64000;
        };
    }

    private static final StudioBotSettingsNotificationService _init_$lambda$0() {
        return StudioBotSettingsNotificationService.Companion.getInstance();
    }

    private static final ModelDataStateManager _init_$lambda$1() {
        return ModelDataStateManager.Companion.getInstance();
    }

    private static final RemoteModelProvidersApiKeyService _init_$lambda$2() {
        return RemoteModelProvidersApiKeyService.Companion.getInstance();
    }

    private static final AnthropicClientAsync getModel$lambda$0(AnthropicChatModelProvider this$0, ProviderDetails $modelProvider, String $baseUrl) {
        String string = ((RemoteModelProvidersApiKeyService)this$0.apiKeyService.invoke()).getApiKey($modelProvider.getProviderUUID());
        if (string == null) {
            string = "";
        }
        String apiKey2 = string;
        return this$0.clientForKey(apiKey2, $baseUrl);
    }

    public AnthropicChatModelProvider() {
        this(null, null, null, null, 15, null);
    }

    public static final /* synthetic */ ChatModelProviderState access$getChatModelState(AnthropicChatModelProvider $this) {
        return $this.getChatModelState();
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000:\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0011\u0010\r\u001a\u00020\u000e*\u00020\u000fH\u0000\u00a2\u0006\u0002\b\u0010J\u001c\u0010\u0011\u001a\u00020\u0012*\u00020\u00132\u0006\u0010\u0014\u001a\u00020\u00052\b\u0010\u0015\u001a\u0004\u0018\u00010\u0016R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0005X\u0082T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0007\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\b\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u0011\u0010\t\u001a\u00020\n\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000b\u0010\f\u00a8\u0006\u0017"}, d2={"Lcom/android/studio/ml/backends/anthropic/AnthropicChatModelProvider$Companion;", "", "<init>", "()V", "PROVIDER_CLASS", "", "API_VERSION", "MODELS_ENDPOINT", "MODELS_PATH", "VERSION_PATTERN", "Lkotlin/text/Regex;", "getVERSION_PATTERN", "()Lkotlin/text/Regex;", "getModelCreatedOrDefault", "Ljava/time/OffsetDateTime;", "Lcom/anthropic/models/models/ModelInfo;", "getModelCreatedOrDefault$aiplugin_backends_third_party", "configureThinking", "", "Lcom/anthropic/models/messages/MessageCreateParams$Builder;", "id", "thinkingConfig", "Lcom/android/tools/idea/studiobot/ThinkingConfig;", "aiplugin.backends.third-party"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final Regex getVERSION_PATTERN() {
            return VERSION_PATTERN;
        }

        @NotNull
        public final OffsetDateTime getModelCreatedOrDefault$aiplugin_backends_third_party(@NotNull ModelInfo $this$getModelCreatedOrDefault) {
            Intrinsics.checkNotNullParameter((Object)$this$getModelCreatedOrDefault, (String)"<this>");
            if ($this$getModelCreatedOrDefault._createdAt().isNull() || $this$getModelCreatedOrDefault._createdAt().isMissing()) {
                OffsetDateTime offsetDateTime = OffsetDateTime.MIN;
                Intrinsics.checkNotNullExpressionValue((Object)offsetDateTime, (String)"MIN");
                return offsetDateTime;
            }
            return $this$getModelCreatedOrDefault.createdAt();
        }

        public final void configureThinking(@NotNull MessageCreateParams.Builder $this$configureThinking, @NotNull String id, @Nullable ThinkingConfig thinkingConfig) {
            Intrinsics.checkNotNullParameter((Object)$this$configureThinking, (String)"<this>");
            Intrinsics.checkNotNullParameter((Object)id, (String)"id");
            switch (WhenMappings.$EnumSwitchMapping$0[Model.Companion.of(id).value().ordinal()]) {
                case 1: 
                case 2: 
                case 3: 
                case 4: 
                case 5: 
                case 6: 
                case 7: 
                case 8: 
                case 9: 
                case 10: 
                case 11: 
                case 12: 
                case 13: {
                    MessageCreateParams.Builder builder;
                    ThinkingConfig thinkingConfig2 = thinkingConfig;
                    if (thinkingConfig2 != null ? Intrinsics.areEqual((Object)thinkingConfig2.getIncludeThoughts(), (Object)true) : false) {
                        Integer n = thinkingConfig.getThinkingBudget();
                        builder = $this$configureThinking.enabledThinking(n != null ? (long)n.intValue() : 8192L);
                        break;
                    }
                    builder = $this$configureThinking.thinking(ThinkingConfigDisabled.Companion.builder().build());
                    break;
                }
                default: {
                    ThinkingConfig thinkingConfig3 = thinkingConfig;
                    MessageCreateParams.Builder builder = (thinkingConfig3 != null ? Intrinsics.areEqual((Object)thinkingConfig3.getIncludeThoughts(), (Object)true) : false) ? $this$configureThinking.thinking(ThinkingConfigAdaptive.Companion.builder().display(ThinkingConfigAdaptive.Display.SUMMARIZED).build()) : $this$configureThinking.thinking(ThinkingConfigDisabled.Companion.builder().build());
                }
            }
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }

        @Metadata(mv={2, 0, 0}, k=3, xi=48)
        public static final class WhenMappings {
            public static final /* synthetic */ int[] $EnumSwitchMapping$0;

            static {
                int[] nArray = new int[Model.Value.values().length];
                try {
                    nArray[Model.Value.CLAUDE_HAIKU_4_5.ordinal()] = 1;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_HAIKU_4_5_20251001.ordinal()] = 2;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_OPUS_4_5.ordinal()] = 3;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_OPUS_4_5_20251101.ordinal()] = 4;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_SONNET_4_5.ordinal()] = 5;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_SONNET_4_5_20250929.ordinal()] = 6;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_OPUS_4_1.ordinal()] = 7;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_OPUS_4_1_20250805.ordinal()] = 8;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_OPUS_4_0.ordinal()] = 9;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_OPUS_4_20250514.ordinal()] = 10;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_SONNET_4_0.ordinal()] = 11;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_SONNET_4_20250514.ordinal()] = 12;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[Model.Value.CLAUDE_3_HAIKU_20240307.ordinal()] = 13;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                $EnumSwitchMapping$0 = nArray;
            }
        }
    }

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class WhenMappings {
        public static final /* synthetic */ int[] $EnumSwitchMapping$0;

        static {
            int[] nArray = new int[Model.Value.values().length];
            try {
                nArray[Model.Value.CLAUDE_OPUS_4_7.ordinal()] = 1;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            try {
                nArray[Model.Value.CLAUDE_OPUS_4_6.ordinal()] = 2;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            $EnumSwitchMapping$0 = nArray;
        }
    }
}

