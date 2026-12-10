/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  kotlin.Metadata
 *  kotlin.Pair
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.flow.Flow
 *  kotlinx.coroutines.flow.FlowCollector
 *  kotlinx.coroutines.flow.FlowKt
 *  kotlinx.coroutines.flow.SharingStarted
 *  kotlinx.coroutines.flow.StateFlow
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.backends.local;

import com.android.studio.ml.ChatModelProvider;
import com.android.studio.ml.ChatModelProviderCoroutineScopeService;
import com.android.studio.ml.ChatModelProviderState;
import com.android.studio.ml.backends.ChatApi;
import com.android.studio.ml.backends.local.LocalChatModel;
import com.android.studio.ml.backends.local.LocalChatModelProvider$special$;
import com.android.studio.ml.backends.local.LocalChatModelProviderKt;
import com.android.studio.ml.backends.local.LocalModelFetcher;
import com.android.studio.ml.backends.local.openai.LocalOpenAiClient;
import com.android.studio.ml.bot.StudioBotFlags;
import com.android.studio.ml.bot.configuration.StudioBotSettingsNotificationService;
import com.android.studio.ml.modelproviders.data.ModelDataStateManager;
import com.android.studio.ml.modelproviders.data.ModelDetails;
import com.android.studio.ml.modelproviders.data.ProviderData;
import com.android.studio.ml.modelproviders.data.ProviderDetails;
import com.android.studio.ml.modelproviders.data.ProviderSettings;
import com.android.studio.ml.modelproviders.data.ProviderType;
import com.android.tools.idea.studiobot.Model;
import com.android.tools.idea.studiobot.ModelConfig;
import com.google.studiobot.agentsdk.models.ModelId;
import com.intellij.openapi.diagnostic.Logger;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import kotlin.Metadata;
import kotlin.Pair;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.flow.Flow;
import kotlinx.coroutines.flow.FlowCollector;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.SharingStarted;
import kotlinx.coroutines.flow.StateFlow;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000n\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\b\u0016\u0018\u0000 (2\u00020\u0001:\u0001(B1\u0012\u000e\b\u0002\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u0012\u000e\b\u0002\u0010\u0005\u001a\b\u0012\u0004\u0012\u00020\u00060\u0003\u0012\b\b\u0002\u0010\u0007\u001a\u00020\b\u00a2\u0006\u0004\b\t\u0010\nJ\u001c\u0010\u0011\u001a\b\u0012\u0004\u0012\u00020\u00130\u00122\u0006\u0010\u0014\u001a\u00020\u0015H\u0096@\u00a2\u0006\u0002\u0010\u0016J\b\u0010\u001c\u001a\u00020\u0019H\u0002J\u0016\u0010\u001d\u001a\b\u0012\u0004\u0012\u00020\u001e0\u00122\u0006\u0010\u001f\u001a\u00020 H\u0002J\u0012\u0010!\u001a\u0004\u0018\u00010\"2\u0006\u0010#\u001a\u00020$H\u0016J\u001c\u0010%\u001a\u0010\u0012\u0006\u0012\u0004\u0018\u00010\u0015\u0012\u0004\u0012\u00020\f0&2\u0006\u0010'\u001a\u00020\fR\u0014\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u000b\u001a\u00020\fX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000eR\u000e\u0010\u000f\u001a\u00020\u0010X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010\u0017\u001a\b\u0012\u0004\u0012\u00020\u00190\u0018X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001a\u0010\u001b\u00a8\u0006)"}, d2={"Lcom/android/studio/ml/backends/local/LocalChatModelProvider;", "Lcom/android/studio/ml/ChatModelProvider;", "studioBotFlags", "Lkotlin/Function0;", "Lcom/android/studio/ml/bot/StudioBotFlags;", "notificationService", "Lcom/android/studio/ml/bot/configuration/StudioBotSettingsNotificationService;", "coroutineScope", "Lkotlinx/coroutines/CoroutineScope;", "<init>", "(Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlinx/coroutines/CoroutineScope;)V", "name", "", "getName", "()Ljava/lang/String;", "logger", "Lcom/intellij/openapi/diagnostic/Logger;", "fetchModelsFromBackend", "", "Lcom/android/studio/ml/modelproviders/data/ModelDetails;", "port", "", "(ILkotlin/coroutines/Continuation;)Ljava/lang/Object;", "v1State", "Lkotlinx/coroutines/flow/StateFlow;", "Lcom/android/studio/ml/ChatModelProviderState;", "getV1State", "()Lkotlinx/coroutines/flow/StateFlow;", "getChatModelState", "providerModelConfigs", "Lcom/android/tools/idea/studiobot/ModelConfig;", "provider", "Lcom/android/studio/ml/modelproviders/data/ProviderDetails;", "getModel", "Lcom/android/tools/idea/studiobot/Model;", "modelId", "Lcom/google/studiobot/agentsdk/models/ModelId;", "splitForPortAndModelId", "Lkotlin/Pair;", "portWithId", "Companion", "aiplugin.backends.local"})
@SourceDebugExtension(value={"SMAP\nLocalChatModelProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 LocalChatModelProvider.kt\ncom/android/studio/ml/backends/local/LocalChatModelProvider\n+ 2 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n+ 3 Transform.kt\nkotlinx/coroutines/flow/FlowKt__TransformKt\n+ 4 Emitters.kt\nkotlinx/coroutines/flow/FlowKt__EmittersKt\n+ 5 SafeCollector.common.kt\nkotlinx/coroutines/flow/internal/SafeCollector_commonKt\n+ 6 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 7 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,214:1\n23#2:215\n49#3:216\n51#3:220\n46#4:217\n51#4:219\n105#5:218\n777#6:221\n873#6,2:222\n1391#6:224\n1480#6,5:225\n777#6:230\n873#6,2:231\n1586#6:233\n1661#6,3:234\n1#7:237\n*S KotlinDebug\n*F\n+ 1 LocalChatModelProvider.kt\ncom/android/studio/ml/backends/local/LocalChatModelProvider\n*L\n61#1:215\n72#1:216\n72#1:220\n72#1:217\n72#1:219\n72#1:218\n78#1:221\n78#1:222,2\n79#1:224\n79#1:225,5\n94#1:230\n94#1:231,2\n94#1:233\n94#1:234,3\n*E\n"})
public class LocalChatModelProvider
implements ChatModelProvider {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Function0<StudioBotFlags> studioBotFlags;
    @NotNull
    private final String name;
    @NotNull
    private final Logger logger;
    @NotNull
    private final StateFlow<ChatModelProviderState> v1State;
    @NotNull
    public static final String NAME = "Local";

    /*
     * WARNING - void declaration
     */
    public LocalChatModelProvider(@NotNull Function0<? extends StudioBotFlags> studioBotFlags, @NotNull Function0<? extends StudioBotSettingsNotificationService> notificationService, @NotNull CoroutineScope coroutineScope) {
        void $this$map$iv;
        Intrinsics.checkNotNullParameter(studioBotFlags, (String)"studioBotFlags");
        Intrinsics.checkNotNullParameter(notificationService, (String)"notificationService");
        Intrinsics.checkNotNullParameter((Object)coroutineScope, (String)"coroutineScope");
        this.studioBotFlags = studioBotFlags;
        this.name = NAME;
        Flow<Unit> $this$thisLogger$iv = this;
        boolean $i$f$thisLogger = false;
        Logger logger = Logger.getInstance(LocalChatModelProvider.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        this.logger = logger;
        $this$thisLogger$iv = ((StudioBotSettingsNotificationService)notificationService.invoke()).notificationsFlow(null);
        boolean $i$f$map = false;
        void $this$unsafeTransform$iv$iv = $this$map$iv;
        boolean $i$f$unsafeTransform = false;
        boolean $i$f$unsafeFlow = false;
        this.v1State = FlowKt.stateIn((Flow)((Flow)new Flow<ChatModelProviderState>((Flow)$this$unsafeTransform$iv$iv, this){
            final /* synthetic */ Flow $this_unsafeTransform$inlined;
            final /* synthetic */ LocalChatModelProvider this$0;
            {
                this.$this_unsafeTransform$inlined = flow;
                this.this$0 = localChatModelProvider;
            }

            public Object collect(FlowCollector collector2, Continuation $completion) {
                Continuation continuation = $completion;
                FlowCollector $this$unsafeTransform_u24lambda_u240 = collector2;
                boolean bl = false;
                Object object = this.$this_unsafeTransform$inlined.collect(new FlowCollector($this$unsafeTransform_u24lambda_u240, this.this$0){
                    final /* synthetic */ FlowCollector $this_unsafeFlow;
                    final /* synthetic */ LocalChatModelProvider this$0;
                    {
                        this.$this_unsafeFlow = $receiver;
                        this.this$0 = localChatModelProvider;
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
                                $i$a$-map-LocalChatModelProvider$v1State$1 = false;
                                $continuation.label = 1;
                                v0 = var9_10.emit((Object)LocalChatModelProvider.access$getChatModelState(this.this$0), (Continuation)$continuation);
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
        }), (CoroutineScope)coroutineScope, (SharingStarted)SharingStarted.Companion.getEagerly(), (Object)super.getChatModelState());
    }

    public /* synthetic */ LocalChatModelProvider(Function0 function0, Function0 function02, CoroutineScope coroutineScope, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 1) != 0) {
            function0 = LocalChatModelProvider::_init_$lambda$0;
        }
        if ((n & 2) != 0) {
            function02 = LocalChatModelProvider::_init_$lambda$1;
        }
        if ((n & 4) != 0) {
            coroutineScope = ChatModelProviderCoroutineScopeService.Companion.getInstance().getCoroutineScope();
        }
        this((Function0<? extends StudioBotFlags>)function0, (Function0<? extends StudioBotSettingsNotificationService>)function02, coroutineScope);
    }

    @Override
    @NotNull
    public String getName() {
        return this.name;
    }

    @Nullable
    public Object fetchModelsFromBackend(int port, @NotNull Continuation<? super List<ModelDetails>> $completion) {
        return LocalChatModelProvider.fetchModelsFromBackend$suspendImpl(this, port, $completion);
    }

    static /* synthetic */ Object fetchModelsFromBackend$suspendImpl(LocalChatModelProvider $this, int port, Continuation<? super List<ModelDetails>> $completion) {
        if (!((StudioBotFlags)$this.studioBotFlags.invoke()).isLocalModelsEnabled()) {
            return CollectionsKt.emptyList();
        }
        return new LocalModelFetcher(port).getLocalModelDetails($completion);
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
        void $this$filterTo$iv$iv;
        if (!((StudioBotFlags)this.studioBotFlags.invoke()).isLocalModelsEnabled()) {
            return ChatModelProviderState.Unavailable.INSTANCE;
        }
        ModelDataStateManager modelDataStateManager = ModelDataStateManager.Companion.getInstance();
        Iterable $this$filter$iv = modelDataStateManager.loadState();
        boolean $i$f$filter = false;
        Iterable iterable = $this$filter$iv;
        Iterable destination$iv$iv = new ArrayList();
        boolean $i$f$filterTo = false;
        for (Object element$iv$iv : $this$filterTo$iv$iv) {
            ProviderDetails it = (ProviderDetails)element$iv$iv;
            boolean bl = false;
            if (!(it.getProviderType() == ProviderType.LOCAL)) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        List localModelProviders = (List)destination$iv$iv;
        Iterable $this$flatMap$iv = localModelProviders;
        boolean $i$f$flatMap = false;
        destination$iv$iv = $this$flatMap$iv;
        Collection destination$iv$iv2 = new ArrayList();
        boolean $i$f$flatMapTo = false;
        for (Object element$iv$iv : $this$flatMapTo$iv$iv) {
            ProviderDetails it = (ProviderDetails)element$iv$iv;
            boolean bl = false;
            Iterable list$iv$iv = this.providerModelConfigs(it);
            CollectionsKt.addAll((Collection)destination$iv$iv2, (Iterable)list$iv$iv);
        }
        List configs = (List)destination$iv$iv2;
        return ChatModelProviderState.Companion.invoke(configs);
    }

    /*
     * WARNING - void declaration
     */
    private final List<ModelConfig> providerModelConfigs(ProviderDetails provider) {
        void $this$mapTo$iv$iv;
        void $this$map$iv;
        ModelDetails it;
        void $this$filterTo$iv$iv;
        ProviderData.LocalProviderData localProviderData;
        ProviderSettings providerSettings = provider.getProviderData();
        ProviderData.LocalProviderData localProviderData2 = localProviderData = providerSettings instanceof ProviderData.LocalProviderData ? (ProviderData.LocalProviderData)providerSettings : null;
        if (localProviderData == null) {
            this.logger.debug("Unexpected LOCAL provider with no LocalProviderData : " + provider.getDescription());
            return CollectionsKt.emptyList();
        }
        Integer port = StringsKt.toIntOrNull((String)localProviderData.getPort());
        if (port == null) {
            this.logger.debug("Unexpected LOCAL provider with no port : " + provider.getDescription() + ", " + localProviderData.getPort());
            return CollectionsKt.emptyList();
        }
        Iterable $this$filter$iv = provider.getModelList();
        boolean $i$f$filter = false;
        Iterable iterable = $this$filter$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterTo = false;
        for (Object element$iv$iv : $this$filterTo$iv$iv) {
            it = (ModelDetails)element$iv$iv;
            boolean bl = false;
            if (!it.getEnabled()) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        $this$filter$iv = (List)destination$iv$iv;
        boolean $i$f$map = false;
        $this$filterTo$iv$iv = $this$map$iv;
        destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        boolean $i$f$mapTo = false;
        for (Object item$iv$iv : $this$mapTo$iv$iv) {
            it = (ModelDetails)item$iv$iv;
            Collection collection = destination$iv$iv;
            boolean bl = false;
            collection.add(LocalChatModelProviderKt.access$toModelConfig(it, provider.getDescription()));
        }
        return (List)destination$iv$iv;
    }

    @Override
    @Nullable
    public Model getModel(@NotNull ModelId modelId) {
        ModelConfig modelConfig;
        Intrinsics.checkNotNullParameter((Object)modelId, (String)"modelId");
        if (!((StudioBotFlags)this.studioBotFlags.invoke()).isLocalModelsEnabled() || ModelId.Companion.isDefault(modelId) || !Intrinsics.areEqual((Object)((ModelId.Custom)modelId).getProviderClass(), (Object)NAME)) {
            return null;
        }
        Pair<Integer, String> pair = this.splitForPortAndModelId(((ModelId.Custom)modelId).getId());
        Integer port = (Integer)pair.component1();
        String id = (String)pair.component2();
        if (port == null) {
            return LocalChatModel.Companion.misconfiguredModel(id);
        }
        ChatApi chatApi2 = LocalOpenAiClient.Companion.chatApi(port);
        Object object = this.getV1State().getValue();
        Object object2 = object instanceof ChatModelProviderState.Available ? (ChatModelProviderState.Available)object : null;
        if (object2 != null && (object2 = ((ChatModelProviderState.Available)object2).getConfigs()) != null) {
            Object v1;
            block5: {
                Iterable iterable = (Iterable)object2;
                for (Object t : iterable) {
                    ModelConfig it = (ModelConfig)t;
                    boolean bl = false;
                    if (!Intrinsics.areEqual((Object)it.getId(), (Object)((ModelId.Custom)modelId).getId())) continue;
                    v1 = t;
                    break block5;
                }
                v1 = null;
            }
            modelConfig = v1;
        } else {
            modelConfig = null;
        }
        ModelConfig config = modelConfig;
        return config != null ? (Model)new LocalChatModel(chatApi2, id, config) : null;
    }

    @NotNull
    public final Pair<Integer, String> splitForPortAndModelId(@NotNull String portWithId) {
        Intrinsics.checkNotNullParameter((Object)portWithId, (String)"portWithId");
        return new Pair((Object)StringsKt.toIntOrNull((String)StringsKt.substringBefore$default((String)portWithId, (String)"/", null, (int)2, null)), (Object)StringsKt.substringAfter$default((String)portWithId, (String)"/", null, (int)2, null));
    }

    private static final StudioBotFlags _init_$lambda$0() {
        return StudioBotFlags.Companion.getInstance();
    }

    private static final StudioBotSettingsNotificationService _init_$lambda$1() {
        return StudioBotSettingsNotificationService.Companion.getInstance();
    }

    public LocalChatModelProvider() {
        this(null, null, null, 7, null);
    }

    public static final /* synthetic */ ChatModelProviderState access$getChatModelState(LocalChatModelProvider $this) {
        return $this.getChatModelState();
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0012\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0006"}, d2={"Lcom/android/studio/ml/backends/local/LocalChatModelProvider$Companion;", "", "<init>", "()V", "NAME", "", "aiplugin.backends.local"})
    public static final class Companion {
        private Companion() {
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}

