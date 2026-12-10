/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.SetsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.functions.Function3
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlin.time.DurationKt
 *  kotlin.time.DurationUnit
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.CoroutineScopeKt
 *  kotlinx.coroutines.DelayKt
 *  kotlinx.coroutines.flow.Flow
 *  kotlinx.coroutines.flow.FlowCollector
 *  kotlinx.coroutines.flow.FlowKt
 *  kotlinx.coroutines.flow.MutableStateFlow
 *  kotlinx.coroutines.flow.SharingStarted
 *  kotlinx.coroutines.flow.StateFlow
 *  kotlinx.coroutines.flow.StateFlowKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.backends.local.gemma;

import com.android.studio.ml.backends.StreamGenerateContentAPI;
import com.android.studio.ml.backends.local.gemma.GemmaModelApi;
import com.android.studio.ml.backends.local.gemma.GemmaModelProviderSettingsKt;
import com.android.studio.ml.backends.local.gemma.GemmaModelService;
import com.android.studio.ml.backends.local.gemma.InferenceEngineProvider;
import com.android.studio.ml.backends.local.gemma.LocalGemmaModel;
import com.android.studio.ml.backends.local.gemma.ModelFormat;
import com.android.studio.ml.backends.local.gemma.ModelStatus;
import com.android.studio.ml.bot.StudioBotFlags;
import com.android.studio.ml.bot.configuration.StudioBotSettingsNotificationService;
import com.android.studio.ml.modelproviders.data.ModelDataStateManager;
import com.android.studio.ml.modelproviders.data.ModelDetails;
import com.android.studio.ml.modelproviders.data.ProviderData;
import com.android.studio.ml.modelproviders.data.ProviderDetails;
import com.android.studio.ml.modelproviders.data.ProviderType;
import com.android.studio.ml.util.CoroutineScopesKt;
import com.google.studiobot.agentsdk.models.ModelApiProvider;
import com.google.studiobot.agentsdk.models.ModelApiProviderState;
import com.google.studiobot.datamodel.data.MimeType;
import com.google.studiobot.datamodel.models.ModelApi;
import com.google.studiobot.datamodel.models.ModelConfig;
import com.google.studiobot.datamodel.models.ModelRunningState;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.collections.SetsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.functions.Function3;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlin.time.DurationKt;
import kotlin.time.DurationUnit;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.CoroutineScopeKt;
import kotlinx.coroutines.DelayKt;
import kotlinx.coroutines.flow.Flow;
import kotlinx.coroutines.flow.FlowCollector;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.MutableStateFlow;
import kotlinx.coroutines.flow.SharingStarted;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0080\u0001\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\u0010\"\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0004\u0018\u0000 32\u00020\u0001:\u00013BQ\u0012\b\b\u0002\u0010\u0002\u001a\u00020\u0003\u0012\u000e\b\u0002\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u0012\u000e\b\u0002\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\b0\u0005\u0012\u000e\b\u0002\u0010\t\u001a\b\u0012\u0004\u0012\u00020\n0\u0005\u0012\u000e\b\u0002\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\f0\u0005\u00a2\u0006\u0004\b\r\u0010\u000eJ\u001a\u0010\u0019\u001a\u0014\u0012\u0010\u0012\u000e\u0012\u0004\u0012\u00020\u0018\u0012\u0004\u0012\u00020\u001c0\u001b0\u001aH\u0002J*\u0010\"\u001a\u00020\u001f2\u0012\u0010#\u001a\u000e\u0012\u0004\u0012\u00020\u0018\u0012\u0004\u0012\u00020\u001c0\u001b2\f\u0010$\u001a\b\u0012\u0004\u0012\u00020\u00180\u0017H\u0002JB\u0010%\u001a\u0004\u0018\u00010&2\u0006\u0010'\u001a\u00020(2\u0006\u0010)\u001a\u00020*2\u0006\u0010+\u001a\u00020,2\u0012\u0010#\u001a\u000e\u0012\u0004\u0012\u00020\u0018\u0012\u0004\u0012\u00020\u001c0\u001b2\f\u0010$\u001a\b\u0012\u0004\u0012\u00020\u00180\u0017J\u0010\u0010-\u001a\u0004\u0018\u00010\u00182\u0006\u0010.\u001a\u00020*J\u0018\u0010/\u001a\u0002002\u0006\u00101\u001a\u00020\u00182\u0006\u00102\u001a\u00020,H\u0002R\u0014\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\b0\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\t\u001a\b\u0012\u0004\u0012\u00020\n0\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\f0\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u000f\u001a\u00020\u0010X\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0011\u0010\u0012R\u0014\u0010\u0013\u001a\u00020\u0010X\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0014\u0010\u0012R\u001a\u0010\u0015\u001a\u000e\u0012\n\u0012\b\u0012\u0004\u0012\u00020\u00180\u00170\u0016X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010\u001d\u001a\b\u0012\u0004\u0012\u00020\u001f0\u001eX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b \u0010!\u00a8\u00064"}, d2={"Lcom/android/studio/ml/backends/local/gemma/GemmaModelApiProvider;", "Lcom/google/studiobot/agentsdk/models/ModelApiProvider;", "coroutineScope", "Lkotlinx/coroutines/CoroutineScope;", "studioBotSettingsNotificationService", "Lkotlin/Function0;", "Lcom/android/studio/ml/bot/configuration/StudioBotSettingsNotificationService;", "studioBotFlags", "Lcom/android/studio/ml/bot/StudioBotFlags;", "modelDataStateManager", "Lcom/android/studio/ml/modelproviders/data/ModelDataStateManager;", "gemmaModelService", "Lcom/android/studio/ml/backends/local/gemma/GemmaModelService;", "<init>", "(Lkotlinx/coroutines/CoroutineScope;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;)V", "id", "", "getId", "()Ljava/lang/String;", "name", "getName", "loadedModelsFlow", "Lkotlinx/coroutines/flow/MutableStateFlow;", "", "Lcom/android/studio/ml/backends/local/gemma/LocalGemmaModel;", "modelFilesState", "Lkotlinx/coroutines/flow/Flow;", "", "Lcom/android/studio/ml/backends/local/gemma/ModelStatus;", "state", "Lkotlinx/coroutines/flow/StateFlow;", "Lcom/google/studiobot/agentsdk/models/ModelApiProviderState;", "getState", "()Lkotlinx/coroutines/flow/StateFlow;", "computeState", "modelStates", "loadedModels", "createModelAPI", "Lcom/google/studiobot/datamodel/models/ModelApi;", "providerDetails", "Lcom/android/studio/ml/modelproviders/data/ProviderDetails;", "modelDetails", "Lcom/android/studio/ml/modelproviders/data/ModelDetails;", "engineProvider", "Lcom/android/studio/ml/backends/local/gemma/InferenceEngineProvider;", "findLocalGemmaModel", "modelSettings", "toModelConfig", "Lcom/google/studiobot/datamodel/models/ModelConfig;", "model", "provider", "Companion", "aiplugin.backends.local"})
@SourceDebugExtension(value={"SMAP\nGemmaModelApiProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 GemmaModelApiProvider.kt\ncom/android/studio/ml/backends/local/gemma/GemmaModelApiProvider\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,166:1\n296#2,2:167\n1642#2,10:169\n1915#2:179\n1916#2:181\n1652#2:182\n296#2,2:184\n1#3:180\n1#3:183\n*S KotlinDebug\n*F\n+ 1 GemmaModelApiProvider.kt\ncom/android/studio/ml/backends/local/gemma/GemmaModelApiProvider\n*L\n101#1:167,2\n103#1:169,10\n103#1:179\n103#1:181\n103#1:182\n134#1:184,2\n103#1:180\n*E\n"})
public final class GemmaModelApiProvider
implements ModelApiProvider {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Function0<StudioBotSettingsNotificationService> studioBotSettingsNotificationService;
    @NotNull
    private final Function0<StudioBotFlags> studioBotFlags;
    @NotNull
    private final Function0<ModelDataStateManager> modelDataStateManager;
    @NotNull
    private final Function0<GemmaModelService> gemmaModelService;
    @NotNull
    private final String id;
    @NotNull
    private final String name;
    @NotNull
    private final MutableStateFlow<Set<LocalGemmaModel>> loadedModelsFlow;
    @NotNull
    private final StateFlow<ModelApiProviderState> state;
    @NotNull
    public static final String ID = "com.android.studio.ml.backends.local.gemma.Gemma";
    @NotNull
    public static final String NAME = "Gemma";

    public GemmaModelApiProvider(@NotNull CoroutineScope coroutineScope, @NotNull Function0<? extends StudioBotSettingsNotificationService> studioBotSettingsNotificationService, @NotNull Function0<? extends StudioBotFlags> studioBotFlags, @NotNull Function0<? extends ModelDataStateManager> modelDataStateManager, @NotNull Function0<? extends GemmaModelService> gemmaModelService) {
        Intrinsics.checkNotNullParameter((Object)coroutineScope, (String)"coroutineScope");
        Intrinsics.checkNotNullParameter(studioBotSettingsNotificationService, (String)"studioBotSettingsNotificationService");
        Intrinsics.checkNotNullParameter(studioBotFlags, (String)"studioBotFlags");
        Intrinsics.checkNotNullParameter(modelDataStateManager, (String)"modelDataStateManager");
        Intrinsics.checkNotNullParameter(gemmaModelService, (String)"gemmaModelService");
        this.studioBotSettingsNotificationService = studioBotSettingsNotificationService;
        this.studioBotFlags = studioBotFlags;
        this.modelDataStateManager = modelDataStateManager;
        this.gemmaModelService = gemmaModelService;
        this.id = ID;
        this.name = NAME;
        this.loadedModelsFlow = StateFlowKt.MutableStateFlow((Object)SetsKt.emptySet());
        BuildersKt.launch$default((CoroutineScope)coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
            int label;
            private /* synthetic */ Object L$0;
            final /* synthetic */ GemmaModelApiProvider this$0;
            {
                this.this$0 = $receiver;
                super(2, $completion);
            }

            /*
             * Unable to fully structure code
             */
            public final Object invokeSuspend(Object var1_1) {
                block12: {
                    var21_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                    block2 : switch (this.label) {
                        case 0: {
                            ResultKt.throwOnFailure((Object)var1_1);
                            $this$launch = (CoroutineScope)this.L$0;
lbl6:
                            // 3 sources

                            while (CoroutineScopeKt.isActive((CoroutineScope)$this$launch)) {
                                engineProvider = InferenceEngineProvider.Companion.findInferenceEngineProvider(ModelFormat.GGUF);
                                if (engineProvider == null) break block2;
                                this.L$0 = $this$launch;
                                this.label = 1;
                                v0 = engineProvider.loadedModels((Continuation<? super List<String>>)((Continuation)this));
                                ** if (v0 != var21_2) goto lbl16
lbl15:
                                // 1 sources

                                return var21_2;
lbl16:
                                // 1 sources

                                ** GOTO lbl24
                            }
                            break;
                        }
                        case 1: {
                            $this$launch = (CoroutineScope)this.L$0;
                            try {
                                ResultKt.throwOnFailure((Object)$result);
                                v0 = $result;
lbl24:
                                // 2 sources

                                var5_7 = (Iterable)v0;
                                var6_8 = this.this$0;
                                $i$f$mapNotNull = false;
                                var8_10 = $this$mapNotNull$iv;
                                destination$iv$iv = new ArrayList<E>();
                                $i$f$mapNotNullTo = false;
                                $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
                                $i$f$forEach = false;
                                var13_15 = $this$forEach$iv$iv$iv.iterator();
                                while (var13_15.hasNext()) {
                                    element$iv$iv = element$iv$iv$iv = var13_15.next();
                                    $i$a$-forEach-CollectionsKt___CollectionsKt$mapNotNullTo$1$iv$iv = false;
                                    it = (String)element$iv$iv;
                                    $i$a$-mapNotNull-GemmaModelApiProvider$5$currentState$1 = false;
                                    if (((GemmaModelService)GemmaModelApiProvider.access$getGemmaModelService$p(var6_8).invoke()).findModelByFileName(it) == null) continue;
                                    $i$a$-let-CollectionsKt___CollectionsKt$mapNotNullTo$1$1$iv$iv = false;
                                    destination$iv$iv.add(it$iv$iv);
                                }
                                currentState = CollectionsKt.toSet((Iterable)((List)destination$iv$iv));
                                if (!Intrinsics.areEqual((Object)GemmaModelApiProvider.access$getLoadedModelsFlow$p(this.this$0).getValue(), (Object)currentState)) {
                                    GemmaModelApiProvider.access$getLoadedModelsFlow$p(this.this$0).setValue((Object)currentState);
                                }
                                break block12;
                            }
                            catch (Exception var4_6) {
                                GemmaModelApiProvider.access$getLoadedModelsFlow$p(this.this$0).setValue((Object)SetsKt.emptySet());
                            }
                            break block12;
                        }
                    }
                    GemmaModelApiProvider.access$getLoadedModelsFlow$p(this.this$0).setValue((Object)SetsKt.emptySet());
                }
                this.L$0 = $this$launch;
                this.label = 2;
                v1 = DelayKt.delay-VtjQ1oo((long)DurationKt.toDuration((int)1000, (DurationUnit)DurationUnit.MILLISECONDS), (Continuation)((Continuation)this));
                if (v1 != var21_2) ** GOTO lbl6
                return var21_2;
                {
                    case 2: {
                        $this$launch = (CoroutineScope)this.L$0;
                        ResultKt.throwOnFailure((Object)$result);
                        v1 = $result;
                        ** GOTO lbl6
                    }
                }
                return Unit.INSTANCE;
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                var var3_3 = new /* invalid duplicate definition of identical inner class */;
                var3_3.L$0 = value;
                return (Continuation)var3_3;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
        this.state = FlowKt.stateIn((Flow)FlowKt.combine(this.modelFilesState(), (Flow)((Flow)this.loadedModelsFlow), (Function3)((Function3)new Function3<Map<LocalGemmaModel, ? extends ModelStatus>, Set<? extends LocalGemmaModel>, Continuation<? super ModelApiProviderState>, Object>(this, null){
            int label;
            /* synthetic */ Object L$0;
            /* synthetic */ Object L$1;
            final /* synthetic */ GemmaModelApiProvider this$0;
            {
                this.this$0 = $receiver;
                super(3, $completion);
            }

            public final Object invokeSuspend(Object object) {
                IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        Map modelStates = (Map)this.L$0;
                        Set loadedModels = (Set)this.L$1;
                        return GemmaModelApiProvider.access$computeState(this.this$0, modelStates, loadedModels);
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Object invoke(Map<LocalGemmaModel, ? extends ModelStatus> p1, Set<? extends LocalGemmaModel> p2, Continuation<? super ModelApiProviderState> p3) {
                var var4_4 = new /* invalid duplicate definition of identical inner class */;
                var4_4.L$0 = p1;
                var4_4.L$1 = p2;
                return var4_4.invokeSuspend(Unit.INSTANCE);
            }
        })), (CoroutineScope)coroutineScope, (SharingStarted)SharingStarted.Companion.getLazily(), (Object)ModelApiProviderState.Unavailable.INSTANCE);
    }

    public /* synthetic */ GemmaModelApiProvider(CoroutineScope coroutineScope, Function0 function0, Function0 function02, Function0 function03, Function0 function04, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 1) != 0) {
            coroutineScope = CoroutineScopesKt.getApplicationScope();
        }
        if ((n & 2) != 0) {
            function0 = GemmaModelApiProvider::_init_$lambda$0;
        }
        if ((n & 4) != 0) {
            function02 = (Function0)new Function0<StudioBotFlags>((Object)StudioBotFlags.Companion){

                public final StudioBotFlags invoke() {
                    return ((StudioBotFlags.Companion)this.receiver).getInstance();
                }
            };
        }
        if ((n & 8) != 0) {
            function03 = GemmaModelApiProvider::_init_$lambda$1;
        }
        if ((n & 0x10) != 0) {
            function04 = GemmaModelApiProvider::_init_$lambda$2;
        }
        this(coroutineScope, (Function0<? extends StudioBotSettingsNotificationService>)function0, (Function0<? extends StudioBotFlags>)function02, (Function0<? extends ModelDataStateManager>)function03, (Function0<? extends GemmaModelService>)function04);
    }

    @Override
    @NotNull
    public String getId() {
        return this.id;
    }

    @Override
    @NotNull
    public String getName() {
        return this.name;
    }

    private final Flow<Map<LocalGemmaModel, ModelStatus>> modelFilesState() {
        Flow settingFlow2 = FlowKt.onStart(((StudioBotSettingsNotificationService)this.studioBotSettingsNotificationService.invoke()).notificationsFlow(null), (Function2)((Function2)new Function2<FlowCollector<? super Unit>, Continuation<? super Unit>, Object>(null){
            int label;
            private /* synthetic */ Object L$0;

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
                        FlowCollector $this$onStart = (FlowCollector)this.L$0;
                        this.label = 1;
                        Object object3 = $this$onStart.emit((Object)Unit.INSTANCE, (Continuation)this);
                        if (object3 != object2) return Unit.INSTANCE;
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                var var3_3 = new /* invalid duplicate definition of identical inner class */;
                var3_3.L$0 = value;
                return (Continuation)var3_3;
            }

            public final Object invoke(FlowCollector<? super Unit> p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }));
        return FlowKt.flowCombine((Flow)((Flow)((GemmaModelService)this.gemmaModelService.invoke()).getModelStates()), (Flow)settingFlow2, (Function3)((Function3)new Function3<Map<LocalGemmaModel, ? extends ModelStatus>, Unit, Continuation<? super Map<LocalGemmaModel, ? extends ModelStatus>>, Object>(null){
            int label;
            /* synthetic */ Object L$0;

            public final Object invokeSuspend(Object object) {
                IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        Map modelStates = (Map)this.L$0;
                        return modelStates;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Object invoke(Map<LocalGemmaModel, ? extends ModelStatus> p1, Unit p2, Continuation<? super Map<LocalGemmaModel, ? extends ModelStatus>> p3) {
                var var4_4 = new /* invalid duplicate definition of identical inner class */;
                var4_4.L$0 = p1;
                return var4_4.invokeSuspend(Unit.INSTANCE);
            }
        }));
    }

    @Override
    @NotNull
    public StateFlow<ModelApiProviderState> getState() {
        return this.state;
    }

    /*
     * WARNING - void declaration
     */
    private final ModelApiProviderState computeState(Map<LocalGemmaModel, ? extends ModelStatus> modelStates, Set<? extends LocalGemmaModel> loadedModels) {
        void $this$mapNotNullTo$iv$iv;
        Object v1;
        InferenceEngineProvider engineProvider;
        block5: {
            if (!((StudioBotFlags)this.studioBotFlags.invoke()).isLocalGemmaEnabled()) {
                return ModelApiProviderState.Unavailable.INSTANCE;
            }
            InferenceEngineProvider inferenceEngineProvider = InferenceEngineProvider.Companion.findInferenceEngineProvider(ModelFormat.GGUF);
            if (inferenceEngineProvider == null) {
                return ModelApiProviderState.Unavailable.INSTANCE;
            }
            engineProvider = inferenceEngineProvider;
            Iterable $this$firstOrNull$iv = ((ModelDataStateManager)this.modelDataStateManager.invoke()).loadState();
            boolean $i$f$firstOrNull = false;
            for (Object element$iv : $this$firstOrNull$iv) {
                ProviderDetails it = (ProviderDetails)element$iv;
                boolean bl = false;
                if (!(it.getProviderType() == ProviderType.GEMMA)) continue;
                v1 = element$iv;
                break block5;
            }
            v1 = null;
        }
        ProviderDetails providerDetails = v1;
        if (providerDetails == null) {
            return ModelApiProviderState.Unavailable.INSTANCE;
        }
        ProviderDetails userSettings = providerDetails;
        Iterable $this$mapNotNull$iv = userSettings.getModelList();
        boolean $i$f$mapNotNull = false;
        Iterable iterable = $this$mapNotNull$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$mapNotNullTo = false;
        void $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
        boolean $i$f$forEach = false;
        Iterator iterator = $this$forEach$iv$iv$iv.iterator();
        while (iterator.hasNext()) {
            ModelApi it$iv$iv;
            Object element$iv$iv$iv;
            Object element$iv$iv = element$iv$iv$iv = iterator.next();
            boolean bl = false;
            ModelDetails it = (ModelDetails)element$iv$iv;
            boolean bl2 = false;
            if (this.createModelAPI(userSettings, it, engineProvider, modelStates, loadedModels) == null) continue;
            boolean bl3 = false;
            destination$iv$iv.add(it$iv$iv);
        }
        List models2 = (List)destination$iv$iv;
        return ModelApiProviderState.Companion.invoke(models2);
    }

    @Nullable
    public final ModelApi createModelAPI(@NotNull ProviderDetails providerDetails, @NotNull ModelDetails modelDetails, @NotNull InferenceEngineProvider engineProvider, @NotNull Map<LocalGemmaModel, ? extends ModelStatus> modelStates, @NotNull Set<? extends LocalGemmaModel> loadedModels) {
        Integer n;
        Object object;
        Intrinsics.checkNotNullParameter((Object)providerDetails, (String)"providerDetails");
        Intrinsics.checkNotNullParameter((Object)modelDetails, (String)"modelDetails");
        Intrinsics.checkNotNullParameter((Object)engineProvider, (String)"engineProvider");
        Intrinsics.checkNotNullParameter(modelStates, (String)"modelStates");
        Intrinsics.checkNotNullParameter(loadedModels, (String)"loadedModels");
        if (!modelDetails.getEnabled()) {
            return null;
        }
        LocalGemmaModel localGemmaModel = this.findLocalGemmaModel(modelDetails);
        if (localGemmaModel == null) {
            return null;
        }
        LocalGemmaModel gemmaModel = localGemmaModel;
        if (!Intrinsics.areEqual((Object)modelStates.get((Object)gemmaModel), (Object)ModelStatus.Ready.INSTANCE)) {
            return null;
        }
        ModelConfig modelConfig = this.toModelConfig(gemmaModel, engineProvider);
        Object object2 = providerDetails.getProviderData();
        ProviderData.GemmaProviderData gemmaProviderData = object2 instanceof ProviderData.GemmaProviderData ? (ProviderData.GemmaProviderData)object2 : null;
        if (gemmaProviderData == null) {
            return null;
        }
        ProviderData.GemmaProviderData gemmaProviderData2 = gemmaProviderData;
        object2 = gemmaProviderData2.getStorageLocation();
        if (StringsKt.isBlank((CharSequence)object2)) {
            boolean bl = false;
            object = GemmaModelProviderSettingsKt.getDEFAULT_STORAGE_LOCATION();
        } else {
            object = object2;
        }
        String baseLocation = (String)object;
        String[] bl = new String[]{gemmaModel.getDirectory()};
        Path modelDir = Path.of(baseLocation, bl);
        GemmaModelService gemmaModelService = (GemmaModelService)this.gemmaModelService.invoke();
        Intrinsics.checkNotNull((Object)modelDir);
        List<Path> expectedModelPaths = gemmaModelService.effectiveFileList(gemmaModel, modelDir, ModelFormat.GGUF);
        Integer n2 = gemmaProviderData2.getInactivityTimeoutMinutes();
        int it = ((Number)n2).intValue();
        boolean bl2 = false;
        Integer n3 = n = it > 0 ? n2 : null;
        long inactivityTimeout = n != null ? DurationKt.toDuration((int)n, (DurationUnit)DurationUnit.MINUTES) : DurationKt.toDuration((int)5, (DurationUnit)DurationUnit.MINUTES);
        ModelRunningState modelState = loadedModels.contains((Object)gemmaModel) ? ModelRunningState.Running : ModelRunningState.Stopped;
        String string = modelConfig.getId();
        if (string == null) {
            string = "gemma-4";
        }
        StreamGenerateContentAPI streamGenerateContentAPI = engineProvider.createGenerateContentAPI-SxA4cEA(string, expectedModelPaths, inactivityTimeout);
        if (streamGenerateContentAPI == null) {
            return null;
        }
        StreamGenerateContentAPI api = streamGenerateContentAPI;
        return new GemmaModelApi(modelConfig, modelState, api);
    }

    @Nullable
    public final LocalGemmaModel findLocalGemmaModel(@NotNull ModelDetails modelSettings) {
        Object v0;
        block1: {
            Intrinsics.checkNotNullParameter((Object)modelSettings, (String)"modelSettings");
            Iterable $this$firstOrNull$iv = (Iterable)LocalGemmaModel.getEntries();
            boolean $i$f$firstOrNull = false;
            for (Object element$iv : $this$firstOrNull$iv) {
                LocalGemmaModel it = (LocalGemmaModel)((Object)element$iv);
                boolean bl = false;
                if (!Intrinsics.areEqual((Object)it.getId(), (Object)modelSettings.getIdentifier())) continue;
                v0 = element$iv;
                break block1;
            }
            v0 = null;
        }
        return v0;
    }

    private final ModelConfig toModelConfig(LocalGemmaModel model2, InferenceEngineProvider provider) {
        String string = model2.getId() + "-" + provider.getId();
        String string2 = provider.getId();
        String string3 = model2.getDisplayName();
        Object[] objectArray = new MimeType[]{MimeType.box-impl(MimeType.Companion.getPNG-5GkL9EM()), MimeType.box-impl(MimeType.Companion.getJPEG-5GkL9EM()), MimeType.box-impl(MimeType.Companion.getWEBP-5GkL9EM())};
        Set set = SetsKt.setOf((Object[])objectArray);
        return new ModelConfig(string, string2, NAME, string3, null, set, 128000, 32000, false, true, false, null, false, false, false, 26640, null);
    }

    private static final StudioBotSettingsNotificationService _init_$lambda$0() {
        return StudioBotSettingsNotificationService.Companion.getInstance();
    }

    private static final ModelDataStateManager _init_$lambda$1() {
        return ModelDataStateManager.Companion.getInstance();
    }

    private static final GemmaModelService _init_$lambda$2() {
        return GemmaModelService.Companion.getInstance();
    }

    public GemmaModelApiProvider() {
        this(null, null, null, null, null, 31, null);
    }

    public static final /* synthetic */ Function0 access$getGemmaModelService$p(GemmaModelApiProvider $this) {
        return $this.gemmaModelService;
    }

    public static final /* synthetic */ MutableStateFlow access$getLoadedModelsFlow$p(GemmaModelApiProvider $this) {
        return $this.loadedModelsFlow;
    }

    public static final /* synthetic */ ModelApiProviderState access$computeState(GemmaModelApiProvider $this, Map modelStates, Set loadedModels) {
        return $this.computeState(modelStates, loadedModels);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0014\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0002\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0007"}, d2={"Lcom/android/studio/ml/backends/local/gemma/GemmaModelApiProvider$Companion;", "", "<init>", "()V", "ID", "", "NAME", "aiplugin.backends.local"})
    public static final class Companion {
        private Companion() {
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}

