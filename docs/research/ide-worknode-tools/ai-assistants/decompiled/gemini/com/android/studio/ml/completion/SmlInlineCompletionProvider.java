/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.codeInsight.inline.completion.DebouncedInlineCompletionProvider
 *  com.intellij.codeInsight.inline.completion.DefaultInlineCompletionInsertHandler
 *  com.intellij.codeInsight.inline.completion.InlineCompletionEvent
 *  com.intellij.codeInsight.inline.completion.InlineCompletionEvent$DirectCall
 *  com.intellij.codeInsight.inline.completion.InlineCompletionInsertEnvironment
 *  com.intellij.codeInsight.inline.completion.InlineCompletionInsertHandler
 *  com.intellij.codeInsight.inline.completion.InlineCompletionProviderPresentation
 *  com.intellij.codeInsight.inline.completion.InlineCompletionRequest
 *  com.intellij.codeInsight.inline.completion.elements.InlineCompletionElement
 *  com.intellij.codeInsight.inline.completion.suggestion.InlineCompletionSuggestion
 *  com.intellij.codeInsight.inline.completion.suggestion.InlineCompletionSuggestion$Empty
 *  com.intellij.codeInsight.inline.completion.suggestion.InlineCompletionSuggestionUpdateManager
 *  com.intellij.codeInsight.inline.completion.suggestion.InlineCompletionVariant
 *  com.intellij.codeInsight.inline.completion.suggestion.InlineCompletionVariant$Companion
 *  com.intellij.codeInsight.lookup.LookupEx
 *  com.intellij.codeInsight.lookup.LookupManager
 *  com.intellij.codeWithMe.ClientId
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.editor.RangeMarker
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.UserDataHolder
 *  com.intellij.openapi.util.registry.Registry
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.psi.PsiElement
 *  com.intellij.psi.PsiFile
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.Boxing
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.time.Duration
 *  kotlin.time.DurationKt
 *  kotlin.time.DurationUnit
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.DelayKt
 *  kotlinx.coroutines.Job
 *  kotlinx.coroutines.Job$DefaultImpls
 *  kotlinx.coroutines.flow.Flow
 *  kotlinx.coroutines.flow.FlowKt
 *  kotlinx.datetime.Clock$System
 *  kotlinx.datetime.Instant
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.annotations.VisibleForTesting
 */
package com.android.studio.ml.completion;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.CompletionEvent;
import com.android.studio.ml.CompletionModel;
import com.android.studio.ml.ModelProvider;
import com.android.studio.ml.SmlCodeCompletionRequest;
import com.android.studio.ml.SmlCodeCompletionResponse;
import com.android.studio.ml.SmlCodeCompletionSample;
import com.android.studio.ml.bot.StudioBotFlags;
import com.android.studio.ml.bot.features.FeatureCategory;
import com.android.studio.ml.bot.features.ModelManagerV1;
import com.android.studio.ml.completion.CompletionElementUtilKt;
import com.android.studio.ml.completion.CompletionRequestMetadataKt;
import com.android.studio.ml.completion.DeferredMultilineSuggestion;
import com.android.studio.ml.completion.SmlInlineCompletionConfiguration;
import com.android.studio.ml.completion.SmlInlineCompletionEventListenerService;
import com.android.studio.ml.completion.SmlInlineCompletionProvider;
import com.android.studio.ml.completion.SmlInlineCompletionProviderKt;
import com.android.studio.ml.completion.SmlInlineCompletionSuggestionUpdateManager;
import com.android.studio.ml.completion.VariantUserDataKt;
import com.android.studio.ml.completion.metrics.SmlInlineCompletionMetricsService;
import com.android.studio.ml.util.CoroutineScopesKt;
import com.android.tools.idea.studiobot.MimeType;
import com.android.tools.idea.studiobot.StudioBot;
import com.android.tools.idea.studiobot.mimetype.MimeTypeUtilsKt;
import com.google.studiobot.agentsdk.permissions.AiExcludeService;
import com.intellij.codeInsight.inline.completion.DebouncedInlineCompletionProvider;
import com.intellij.codeInsight.inline.completion.DefaultInlineCompletionInsertHandler;
import com.intellij.codeInsight.inline.completion.InlineCompletionEvent;
import com.intellij.codeInsight.inline.completion.InlineCompletionInsertEnvironment;
import com.intellij.codeInsight.inline.completion.InlineCompletionInsertHandler;
import com.intellij.codeInsight.inline.completion.InlineCompletionProviderPresentation;
import com.intellij.codeInsight.inline.completion.InlineCompletionRequest;
import com.intellij.codeInsight.inline.completion.elements.InlineCompletionElement;
import com.intellij.codeInsight.inline.completion.suggestion.InlineCompletionSuggestion;
import com.intellij.codeInsight.inline.completion.suggestion.InlineCompletionSuggestionUpdateManager;
import com.intellij.codeInsight.inline.completion.suggestion.InlineCompletionVariant;
import com.intellij.codeInsight.lookup.LookupEx;
import com.intellij.codeInsight.lookup.LookupManager;
import com.intellij.codeWithMe.ClientId;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.editor.RangeMarker;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.UserDataHolder;
import com.intellij.openapi.util.registry.Registry;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.psi.PsiElement;
import com.intellij.psi.PsiFile;
import java.util.ArrayList;
import java.util.List;
import javax.swing.JComponent;
import javax.swing.JLabel;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.time.Duration;
import kotlin.time.DurationKt;
import kotlin.time.DurationUnit;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.DelayKt;
import kotlinx.coroutines.Job;
import kotlinx.coroutines.flow.Flow;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.datetime.Clock;
import kotlinx.datetime.Instant;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.annotations.VisibleForTesting;

/*
 * Illegal identifiers - consider using --renameillegalidents true
 */
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0082\u0001\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0006\b\u0007\u0018\u00002\u00020\u0001:\u00039:;B\u0015\u0012\f\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u00a2\u0006\u0004\b\u0005\u0010\u0006B\t\b\u0016\u00a2\u0006\u0004\b\u0005\u0010\u0007J\u0018\u0010\u001f\u001a\u00020 2\u0006\u0010!\u001a\u00020\"H\u0094@\u00a2\u0006\u0004\b#\u0010$J\u0016\u0010%\u001a\u00020&2\u0006\u0010!\u001a\u00020\"H\u0096@\u00a2\u0006\u0002\u0010$J\u0016\u0010'\u001a\u00020(2\u0006\u0010!\u001a\u00020\"H\u0086@\u00a2\u0006\u0002\u0010$J$\u0010)\u001a\u0004\u0018\u00010&2\u0006\u0010!\u001a\u00020\"2\b\u0010*\u001a\u0004\u0018\u00010+2\u0006\u0010,\u001a\u00020-H\u0002J(\u0010.\u001a\u0004\u0018\u00010&2\u0006\u0010/\u001a\u0002002\u0006\u0010!\u001a\u00020\"2\u0006\u0010,\u001a\u00020-H\u0082@\u00a2\u0006\u0002\u00101J\u0010\u00102\u001a\u00020(2\u0006\u00103\u001a\u000204H\u0016R\u0014\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\b\u001a\u00020\tX\u0082\u0004\u00a2\u0006\u0002\n\u0000R \u0010\n\u001a\u0004\u0018\u00010\u000b8\u0000@\u0000X\u0081\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\f\u0010\r\"\u0004\b\u000e\u0010\u000fR\u000e\u0010\u0010\u001a\u00020\u0011X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0016\u0010\u0012\u001a\u00020\u0013X\u0096\u0004\u00a2\u0006\n\n\u0002\u0010\u0016\u001a\u0004\b\u0014\u0010\u0015R\u0014\u0010\u0017\u001a\u00020\u00188VX\u0096\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0019\u0010\u001aR\u0014\u0010\u001b\u001a\u00020\u001c8VX\u0096\u0004\u00a2\u0006\u0006\u001a\u0004\b\u001d\u0010\u001eR\u0014\u00105\u001a\u000206X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b7\u00108\u00a8\u0006<"}, d2={"Lcom/android/studio/ml/completion/SmlInlineCompletionProvider;", "Lcom/intellij/codeInsight/inline/completion/DebouncedInlineCompletionProvider;", "modelManager", "Lkotlin/Function0;", "Lcom/android/studio/ml/bot/features/ModelManagerV1;", "<init>", "(Lkotlin/jvm/functions/Function0;)V", "()V", "clock", "Lkotlinx/datetime/Clock$System;", "debounceScope", "Lkotlinx/coroutines/CoroutineScope;", "getDebounceScope$aiplugin_core_aicore", "()Lkotlinx/coroutines/CoroutineScope;", "setDebounceScope$aiplugin_core_aicore", "(Lkotlinx/coroutines/CoroutineScope;)V", "logger", "Lcom/intellij/openapi/diagnostic/Logger;", "id", "Lcom/intellij/codeInsight/inline/completion/InlineCompletionProviderID;", "getId-S2YkoFA", "()Ljava/lang/String;", "Ljava/lang/String;", "providerPresentation", "Lcom/intellij/codeInsight/inline/completion/InlineCompletionProviderPresentation;", "getProviderPresentation", "()Lcom/intellij/codeInsight/inline/completion/InlineCompletionProviderPresentation;", "suggestionUpdateManager", "Lcom/intellij/codeInsight/inline/completion/suggestion/InlineCompletionSuggestionUpdateManager;", "getSuggestionUpdateManager", "()Lcom/intellij/codeInsight/inline/completion/suggestion/InlineCompletionSuggestionUpdateManager;", "getDebounceDelay", "Lkotlin/time/Duration;", "request", "Lcom/intellij/codeInsight/inline/completion/InlineCompletionRequest;", "getDebounceDelay-3nIYWDw", "(Lcom/intellij/codeInsight/inline/completion/InlineCompletionRequest;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "getSuggestionDebounced", "Lcom/intellij/codeInsight/inline/completion/suggestion/InlineCompletionSuggestion;", "shouldRequestCompletion", "", "createSuggestionFromDeferred", "deferredSuggestion", "Lcom/android/studio/ml/completion/DeferredMultilineSuggestion;", "requestStartTime", "Lkotlinx/datetime/Instant;", "createSuggestionFromProvider", "project", "Lcom/intellij/openapi/project/Project;", "(Lcom/intellij/openapi/project/Project;Lcom/intellij/codeInsight/inline/completion/InlineCompletionRequest;Lkotlinx/datetime/Instant;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "isEnabled", "event", "Lcom/intellij/codeInsight/inline/completion/InlineCompletionEvent;", "insertHandler", "Lcom/intellij/codeInsight/inline/completion/InlineCompletionInsertHandler;", "getInsertHandler", "()Lcom/intellij/codeInsight/inline/completion/InlineCompletionInsertHandler;", "SmlInlineCompletionProviderPresentation", "SmlInlineCompletionInsertHandler", "SmlInlineCompletionSuggestion", "aiplugin.core.aicore"})
@StabilityInferred(parameters=0)
@SourceDebugExtension(value={"SMAP\nSmlInlineCompletionProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 SmlInlineCompletionProvider.kt\ncom/android/studio/ml/completion/SmlInlineCompletionProvider\n+ 2 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n+ 3 service.kt\ncom/intellij/openapi/components/ServiceKt\n+ 4 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 5 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,429:1\n23#2:430\n42#3,3:431\n1#4:434\n1586#5:435\n1661#5,3:436\n1586#5:439\n1661#5,3:440\n*S KotlinDebug\n*F\n+ 1 SmlInlineCompletionProvider.kt\ncom/android/studio/ml/completion/SmlInlineCompletionProvider\n*L\n106#1:430\n171#1:431,3\n221#1:435\n221#1:436,3\n233#1:439\n233#1:440,3\n*E\n"})
public final class SmlInlineCompletionProvider
extends DebouncedInlineCompletionProvider {
    @NotNull
    private final Function0<ModelManagerV1> modelManager;
    @NotNull
    private final Clock.System clock;
    @VisibleForTesting
    @Nullable
    private CoroutineScope debounceScope;
    @NotNull
    private final Logger logger;
    @NotNull
    private final String id;
    @NotNull
    private final InlineCompletionInsertHandler insertHandler;
    public static final int $stable = 8;

    public SmlInlineCompletionProvider(@NotNull Function0<? extends ModelManagerV1> modelManager) {
        Intrinsics.checkNotNullParameter(modelManager, (String)"modelManager");
        this.modelManager = modelManager;
        this.clock = Clock.System.INSTANCE;
        SmlInlineCompletionProvider $this$thisLogger$iv = this;
        boolean $i$f$thisLogger = false;
        Logger logger = Logger.getInstance(SmlInlineCompletionProvider.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        this.logger = logger;
        this.id = SmlInlineCompletionProviderKt.getSML_INLINE_COMPLETION_PROVIDER_ID();
        this.insertHandler = (InlineCompletionInsertHandler)SmlInlineCompletionInsertHandler.INSTANCE;
    }

    public SmlInlineCompletionProvider() {
        this((Function0<? extends ModelManagerV1>)((Function0)SmlInlineCompletionProvider::_init_$lambda$0));
    }

    @Nullable
    public final CoroutineScope getDebounceScope$aiplugin_core_aicore() {
        return this.debounceScope;
    }

    public final void setDebounceScope$aiplugin_core_aicore(@Nullable CoroutineScope coroutineScope) {
        this.debounceScope = coroutineScope;
    }

    @NotNull
    public String getId-S2YkoFA() {
        return this.id;
    }

    @NotNull
    public InlineCompletionProviderPresentation getProviderPresentation() {
        return SmlInlineCompletionProviderPresentation.INSTANCE;
    }

    @NotNull
    public InlineCompletionSuggestionUpdateManager getSuggestionUpdateManager() {
        return (InlineCompletionSuggestionUpdateManager)SmlInlineCompletionSuggestionUpdateManager.INSTANCE;
    }

    @Nullable
    protected Object getDebounceDelay-3nIYWDw(@NotNull InlineCompletionRequest request2, @NotNull Continuation<? super Duration> $completion) {
        if (StudioBotFlags.Companion.getInstance().isDebounceAfterFetchingEnabled()) {
            return Duration.box-impl((long)Duration.Companion.getZERO-UwyO8pc());
        }
        if (request2.getEvent() instanceof InlineCompletionEvent.DirectCall || DeferredMultilineSuggestion.Companion.existsOnEditor(request2.getEditor())) {
            return Duration.box-impl((long)Duration.Companion.getZERO-UwyO8pc());
        }
        return Duration.box-impl((long)DurationKt.toDuration((int)Registry.Companion.get("com.android.studio.ml.completion.debounceMs").asInteger(), (DurationUnit)DurationUnit.MILLISECONDS));
    }

    /*
     * Unable to fully structure code
     */
    @Nullable
    public Object getSuggestionDebounced(@NotNull InlineCompletionRequest var1_1, @NotNull Continuation<? super InlineCompletionSuggestion> $completion) {
        if (!($completion instanceof getSuggestionDebounced.1)) ** GOTO lbl-1000
        var13_3 = $completion;
        if ((var13_3.label & -2147483648) != 0) {
            var13_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                Object L$1;
                Object L$2;
                Object L$3;
                Object L$4;
                /* synthetic */ Object result;
                final /* synthetic */ SmlInlineCompletionProvider this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.getSuggestionDebounced(null, (Continuation<? super InlineCompletionSuggestion>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var14_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                hasDeferredSuggestion = DeferredMultilineSuggestion.Companion.existsOnEditor(request.getEditor());
                v0 = request.getFile().getProject();
                Intrinsics.checkNotNullExpressionValue((Object)v0, (String)"getProject(...)");
                project = v0;
                v1 = this.debounceScope;
                if (v1 == null) {
                    v1 = CoroutineScopesKt.getCoroutineScope(project);
                }
                scope = v1;
                debounceAfterFetchingJob = BuildersKt.launch$default((CoroutineScope)scope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(request, hasDeferredSuggestion != false, null){
                    int label;
                    final /* synthetic */ InlineCompletionRequest $request;
                    final /* synthetic */ boolean $hasDeferredSuggestion;
                    {
                        this.$request = $request;
                        this.$hasDeferredSuggestion = $hasDeferredSuggestion;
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
                                boolean experimentDisabled;
                                ResultKt.throwOnFailure((Object)object);
                                boolean showImmediately = this.$request.getEvent() instanceof InlineCompletionEvent.DirectCall || this.$hasDeferredSuggestion;
                                boolean bl = experimentDisabled = !StudioBotFlags.Companion.getInstance().isDebounceAfterFetchingEnabled();
                                long duration = showImmediately || experimentDisabled ? Duration.Companion.getZERO-UwyO8pc() : DurationKt.toDuration((long)StudioBotFlags.Companion.getInstance().debounceAfterFetchingMs(), (DurationUnit)DurationUnit.MILLISECONDS);
                                this.label = 1;
                                Object object3 = DelayKt.delay-VtjQ1oo((long)duration, (Continuation)((Continuation)this));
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
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (int)3, null);
                var11_11 = now = this.clock.now();
                $continuation.L$0 = request;
                $continuation.L$1 = project;
                $continuation.L$2 = debounceAfterFetchingJob;
                $continuation.L$3 = var11_11;
                $continuation.label = 1;
                v2 = this.getDebounceDelay-3nIYWDw(request, (Continuation<? super Duration>)$continuation);
                if (v2 == var14_5) {
                    return var14_5;
                }
                ** GOTO lbl38
            }
            case 1: {
                var11_11 = (Instant)$continuation.L$3;
                debounceAfterFetchingJob = (Job)$continuation.L$2;
                project = (Project)$continuation.L$1;
                request = (InlineCompletionRequest)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v2 = $result;
lbl38:
                // 2 sources

                requestStartTime = var11_11.minus-LRDsOJo(((Duration)v2).unbox-impl());
                deferredSuggestion = DeferredMultilineSuggestion.Companion.getFromEditorAndClear(request.getEditor());
                $continuation.L$0 = request;
                $continuation.L$1 = project;
                $continuation.L$2 = debounceAfterFetchingJob;
                $continuation.L$3 = requestStartTime;
                $continuation.L$4 = deferredSuggestion;
                $continuation.label = 2;
                v3 = this.shouldRequestCompletion(request, (Continuation<? super Boolean>)$continuation);
                if (v3 == var14_5) {
                    return var14_5;
                }
                ** GOTO lbl58
            }
            case 2: {
                deferredSuggestion = (DeferredMultilineSuggestion)$continuation.L$4;
                requestStartTime = (Instant)$continuation.L$3;
                debounceAfterFetchingJob = (Job)$continuation.L$2;
                project = (Project)$continuation.L$1;
                request = (InlineCompletionRequest)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v3 = $result;
lbl58:
                // 2 sources

                if (!((Boolean)v3).booleanValue()) {
                    Job.DefaultImpls.cancel$default((Job)debounceAfterFetchingJob, null, (int)1, null);
                    return InlineCompletionSuggestion.Empty.INSTANCE;
                }
                v4 = this.createSuggestionFromDeferred(request, deferredSuggestion, requestStartTime);
                if (v4 != null) ** GOTO lbl78
                $continuation.L$0 = debounceAfterFetchingJob;
                $continuation.L$1 = null;
                $continuation.L$2 = null;
                $continuation.L$3 = null;
                $continuation.L$4 = null;
                $continuation.label = 3;
                v5 = this.createSuggestionFromProvider(project, request, requestStartTime, (Continuation<? super InlineCompletionSuggestion>)$continuation);
                if (v5 == var14_5) {
                    return var14_5;
                }
                ** GOTO lbl77
            }
            case 3: {
                debounceAfterFetchingJob = (Job)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v5 = $result;
lbl77:
                // 2 sources

                v4 = (InlineCompletionSuggestion)v5;
lbl78:
                // 2 sources

                suggestion = v4;
                $continuation.L$0 = suggestion;
                $continuation.L$1 = null;
                $continuation.L$2 = null;
                $continuation.L$3 = null;
                $continuation.L$4 = null;
                $continuation.label = 4;
                v6 = debounceAfterFetchingJob.join((Continuation)$continuation);
                if (v6 == var14_5) {
                    return var14_5;
                }
                ** GOTO lbl93
            }
            case 4: {
                suggestion = (InlineCompletionSuggestion)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v6 = $result;
lbl93:
                // 2 sources

                if ((v7 = suggestion) == null) {
                    v7 = (InlineCompletionSuggestion)InlineCompletionSuggestion.Empty.INSTANCE;
                }
                return v7;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    @Nullable
    public final Object shouldRequestCompletion(@NotNull InlineCompletionRequest request2, @NotNull Continuation<? super Boolean> $completion) {
        LookupEx lookupEx = LookupManager.getActiveLookup((Editor)request2.getEditor());
        boolean bl = lookupEx != null ? lookupEx.isFocused() : false;
        if (bl) {
            return Boxing.boxBoolean((boolean)false);
        }
        VirtualFile virtualFile2 = request2.getFile().getVirtualFile();
        boolean $i$f$service = false;
        Class<StudioBot> serviceClass$iv = StudioBot.class;
        Object object = ApplicationManager.getApplication().getService(serviceClass$iv);
        if (object == null) {
            throw new RuntimeException("Cannot find service " + serviceClass$iv.getName() + " (classloader=" + serviceClass$iv.getClassLoader() + ", client=" + ClientId.Companion.getCurrentOrNull() + ')');
        }
        StudioBot studioBot = (StudioBot)object;
        Project project2 = request2.getFile().getProject();
        Intrinsics.checkNotNullExpressionValue((Object)project2, (String)"getProject(...)");
        AiExcludeService aiExcludeService = studioBot.aiExcludeService(project2);
        Intrinsics.checkNotNull((Object)virtualFile2);
        return Boxing.boxBoolean((aiExcludeService.getExclusionStatus(virtualFile2) == AiExcludeService.ExclusionStatus.ALLOWED ? 1 : 0) != 0);
    }

    private final InlineCompletionSuggestion createSuggestionFromDeferred(InlineCompletionRequest request2, DeferredMultilineSuggestion deferredSuggestion, Instant requestStartTime) {
        if (deferredSuggestion == null || deferredSuggestion.getElements().isEmpty()) {
            return null;
        }
        if (requestStartTime.compareTo(deferredSuggestion.getSuggestionExpiration()) > 0 || request2.getStartOffset() != deferredSuggestion.getCursorOffset()) {
            this.logger.warn("Deferred suggestion is expired.");
            return null;
        }
        SmlInlineCompletionMetricsService.Companion.getInstance(request2.getEditor()).recordCompletionResponse-0rIaXyY(deferredSuggestion.getOriginalCompletionResponse(), CollectionsKt.listOf((Object)deferredSuggestion.getOriginalSuggestionIndex()), ModelProvider.Companion.activeModelProvider().getId(), CompletionEvent.Trigger.AUTOMATIC, deferredSuggestion.getOriginalRequestMimeType-i_3W7CY(), requestStartTime);
        List variants = CollectionsKt.listOf((Object)InlineCompletionVariant.Companion.build$default((InlineCompletionVariant.Companion)InlineCompletionVariant.Companion, null, (Flow)FlowKt.asFlow((Iterable)deferredSuggestion.getElements()), (int)1, null));
        return new SmlInlineCompletionSuggestion(variants);
    }

    /*
     * Unable to fully structure code
     * Could not resolve type clashes
     */
    private final Object createSuggestionFromProvider(Project var1_1, InlineCompletionRequest var2_2, Instant var3_3, Continuation<? super InlineCompletionSuggestion> $completion) {
        block12: {
            if (!($completion instanceof createSuggestionFromProvider.1)) ** GOTO lbl-1000
            var24_5 = $completion;
            if ((var24_5.label & -2147483648) != 0) {
                var24_5.label -= -2147483648;
            } else lbl-1000:
            // 2 sources

            {
                $continuation = new ContinuationImpl(this, $completion){
                    Object L$0;
                    Object L$1;
                    Object L$2;
                    Object L$3;
                    Object L$4;
                    /* synthetic */ Object result;
                    final /* synthetic */ SmlInlineCompletionProvider this$0;
                    int label;
                    {
                        this.this$0 = this$0;
                        super($completion);
                    }

                    @Nullable
                    public final Object invokeSuspend(@NotNull Object $result) {
                        this.result = $result;
                        this.label |= Integer.MIN_VALUE;
                        return SmlInlineCompletionProvider.access$createSuggestionFromProvider(this.this$0, null, null, null, (Continuation)this);
                    }
                };
            }
            $result = $continuation.result;
            var25_7 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
            switch ($continuation.label) {
                case 0: {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = (CompletionModel)((ModelManagerV1)this.modelManager.invoke()).getModel(FeatureCategory.CodeCompletion.INSTANCE).getValue();
                    if (v0 == null) {
                        return null;
                    }
                    completionModel = v0;
                    completionFlags = completionModel.flags();
                    trigger = request.getEvent() instanceof InlineCompletionEvent.DirectCall != false ? CompletionEvent.Trigger.USER : CompletionEvent.Trigger.AUTOMATIC;
                    v1 = smlCompletionRequest = SmlInlineCompletionProviderKt.access$createSmlCompletionRequest(request, completionFlags.isFileContextEnabled(), trigger, CompletionRequestMetadataKt.extractCodeCompletionMetadata(request.getEvent()));
                    if (v1 == null) break;
                    it = v1;
                    $i$a$-let-SmlInlineCompletionProvider$createSuggestionFromProvider$smlCompletionResponse$1 = false;
                    $continuation.L$0 = request;
                    $continuation.L$1 = requestStartTime;
                    $continuation.L$2 = completionModel;
                    $continuation.L$3 = trigger;
                    $continuation.L$4 = smlCompletionRequest;
                    $continuation.label = 1;
                    v2 = completionModel.complete((Project)project, it, (Continuation<? super SmlCodeCompletionResponse>)$continuation);
                    if (v2 == var25_7) {
                        return var25_7;
                    }
                    ** GOTO lbl41
                }
                case 1: {
                    $i$a$-let-SmlInlineCompletionProvider$createSuggestionFromProvider$smlCompletionResponse$1 = false;
                    smlCompletionRequest = (SmlCodeCompletionRequest)$continuation.L$4;
                    trigger = (CompletionEvent.Trigger)$continuation.L$3;
                    completionModel = (CompletionModel)$continuation.L$2;
                    requestStartTime = (Instant)$continuation.L$1;
                    request = (InlineCompletionRequest)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v2 = $result;
lbl41:
                    // 2 sources

                    v3 = (SmlCodeCompletionResponse)v2;
                    break block12;
                }
            }
            v3 = smlCompletionResponse = null;
        }
        if (smlCompletionResponse == null || smlCompletionResponse.getSuggestions().isEmpty()) {
            return InlineCompletionSuggestion.Empty.INSTANCE;
        }
        $this$map$iv = smlCompletionResponse.getSuggestions();
        $i$f$map = false;
        var13_16 = $this$map$iv;
        destination$iv$iv /* !! */  = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        $i$f$mapTo = false;
        for (T item$iv$iv : $this$mapTo$iv$iv) {
            var18_24 = (SmlCodeCompletionSample)item$iv$iv;
            var22_30 = destination$iv$iv /* !! */ ;
            $i$a$-map-SmlInlineCompletionProvider$createSuggestionFromProvider$completionVariants$1 = false;
            elements = CompletionElementUtilKt.toInlineCompletionElements(suggestion.getCompletion(), smlCompletionRequest, request.getFile());
            v4 = request.getFile().getProject();
            Intrinsics.checkNotNullExpressionValue((Object)v4, (String)"getProject(...)");
            v5 = SmlInlineCompletionSuggestionUpdateManager.INSTANCE.buildInitialVariantForMultiline(v4, elements);
            if (v5 == null) {
                v5 = InlineCompletionVariant.Companion.build$default((InlineCompletionVariant.Companion)InlineCompletionVariant.Companion, null, (Flow)FlowKt.asFlow((Iterable)elements), (int)1, null);
            }
            variant = v5;
            VariantUserDataKt.setSmlCodeCompletionResponse((UserDataHolder)variant.getData(), smlCompletionResponse);
            VariantUserDataKt.setOriginalSuggestionIndex((UserDataHolder)variant.getData(), Boxing.boxInt((int)suggestion.getIndex()));
            var22_30.add(variant);
        }
        completionVariants = (List)destination$iv$iv /* !! */ ;
        $this$map$iv = smlCompletionResponse.getSuggestions();
        $i$f$map = false;
        destination$iv$iv /* !! */  = $this$map$iv;
        destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        $i$f$mapTo = false;
        for (T item$iv$iv : $this$mapTo$iv$iv) {
            $i$a$-map-SmlInlineCompletionProvider$createSuggestionFromProvider$completionVariants$1 = (SmlCodeCompletionSample)item$iv$iv;
            var22_30 = destination$iv$iv;
            $i$a$-map-SmlInlineCompletionProvider$createSuggestionFromProvider$originalSuggestionIndices$1 = false;
            var22_30.add(Boxing.boxInt((int)it.getIndex()));
        }
        originalSuggestionIndices = (List)destination$iv$iv;
        SmlInlineCompletionMetricsService.Companion.getInstance(request.getEditor()).recordCompletionResponse-0rIaXyY(smlCompletionResponse, originalSuggestionIndices, completionModel.getId().toString(), trigger, smlCompletionRequest.getMimeType-i_3W7CY(), requestStartTime);
        return new SmlInlineCompletionSuggestion(completionVariants);
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    public boolean isEnabled(@NotNull InlineCompletionEvent event) {
        Intrinsics.checkNotNullParameter((Object)event, (String)"event");
        if (!SmlInlineCompletionConfiguration.Companion.shouldShowCompletion()) {
            return false;
        }
        InlineCompletionRequest inlineCompletionRequest = event.toRequest();
        if (inlineCompletionRequest == null) {
            return false;
        }
        InlineCompletionRequest completionRequest = inlineCompletionRequest;
        PsiFile file2 = completionRequest.getFile();
        String string = MimeTypeUtilsKt.forPsiElement(MimeType.Companion, (PsiElement)file2);
        if (string == null) {
            return false;
        }
        String fileType = string;
        Project project2 = file2.getProject();
        Intrinsics.checkNotNullExpressionValue((Object)project2, (String)"getProject(...)");
        if (!SmlInlineCompletionProviderKt.isCompletionEnabled-KNTSmik(fileType, project2, (ModelManagerV1)this.modelManager.invoke())) {
            return false;
        }
        SmlInlineCompletionEventListenerService.Companion.getInstance().ensureRegistered(completionRequest.getEditor());
        return true;
    }

    @NotNull
    public InlineCompletionInsertHandler getInsertHandler() {
        return this.insertHandler;
    }

    private static final ModelManagerV1 _init_$lambda$0() {
        return ModelManagerV1.Companion.getInstance();
    }

    public static final /* synthetic */ Object access$createSuggestionFromProvider(SmlInlineCompletionProvider $this, Project project2, InlineCompletionRequest request2, Instant requestStartTime, Continuation $completion) {
        return $this.createSuggestionFromProvider(project2, request2, requestStartTime, (Continuation<? super InlineCompletionSuggestion>)$completion);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\b\u00c7\u0002\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u001e\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\t2\f\u0010\n\u001a\b\u0012\u0004\u0012\u00020\f0\u000bH\u0016J\u0018\u0010\r\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\t2\u0006\u0010\u000e\u001a\u00020\u000fH\u0002R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0010"}, d2={"Lcom/android/studio/ml/completion/SmlInlineCompletionProvider$SmlInlineCompletionInsertHandler;", "Lcom/intellij/codeInsight/inline/completion/DefaultInlineCompletionInsertHandler;", "<init>", "()V", "clock", "Lkotlinx/datetime/Clock$System;", "afterInsertion", "", "environment", "Lcom/intellij/codeInsight/inline/completion/InlineCompletionInsertEnvironment;", "elements", "", "Lcom/intellij/codeInsight/inline/completion/elements/InlineCompletionElement;", "storeDeferredSuggestion", "insertionTime", "Lkotlinx/datetime/Instant;", "aiplugin.core.aicore"})
    @StabilityInferred(parameters=0)
    public static final class SmlInlineCompletionInsertHandler
    extends DefaultInlineCompletionInsertHandler {
        @NotNull
        public static final SmlInlineCompletionInsertHandler INSTANCE = new SmlInlineCompletionInsertHandler();
        @NotNull
        private static final Clock.System clock = Clock.System.INSTANCE;
        public static final int $stable = 8;

        private SmlInlineCompletionInsertHandler() {
        }

        public void afterInsertion(@NotNull InlineCompletionInsertEnvironment environment2, @NotNull List<? extends InlineCompletionElement> elements) {
            Intrinsics.checkNotNullParameter((Object)environment2, (String)"environment");
            Intrinsics.checkNotNullParameter(elements, (String)"elements");
            super.afterInsertion(environment2, elements);
            Instant insertionTime = clock.now();
            RangeMarker rangeMarker = environment2.getEditor().getDocument().createRangeMarker(environment2.getInsertedRange());
            Intrinsics.checkNotNullExpressionValue((Object)rangeMarker, (String)"createRangeMarker(...)");
            RangeMarker insertedMarker = rangeMarker;
            SmlInlineCompletionMetricsService.Companion.getInstance(environment2.getEditor()).recordCompletionAccepted(insertionTime, insertedMarker);
            this.storeDeferredSuggestion(environment2, insertionTime);
        }

        private final void storeDeferredSuggestion(InlineCompletionInsertEnvironment environment2, Instant insertionTime) {
            List<InlineCompletionElement> list = VariantUserDataKt.getDeferredElements((UserDataHolder)environment2);
            if (list == null) {
                return;
            }
            List<InlineCompletionElement> deferredElements = list;
            SmlCodeCompletionResponse smlCodeCompletionResponse = VariantUserDataKt.getSmlCodeCompletionResponse((UserDataHolder)environment2);
            if (smlCodeCompletionResponse == null) {
                return;
            }
            SmlCodeCompletionResponse originalResponse = smlCodeCompletionResponse;
            Integer n = VariantUserDataKt.getOriginalSuggestionIndex((UserDataHolder)environment2);
            if (n == null) {
                return;
            }
            int suggestionIndex = n;
            String string = MimeTypeUtilsKt.forPsiElement(MimeType.Companion, (PsiElement)environment2.getFile());
            if (string == null) {
                return;
            }
            String originalRequestMimeType = string;
            Instant suggestionExpiration = insertionTime.plus-LRDsOJo(SmlInlineCompletionProviderKt.access$getDEFERRED_SUGGESTION_EXPIRATION$p());
            DeferredMultilineSuggestion deferredSuggestionInfo = new DeferredMultilineSuggestion(deferredElements, environment2.getInsertedRange().getEndOffset(), suggestionExpiration, originalRequestMimeType, originalResponse, suggestionIndex, null);
            deferredSuggestionInfo.storeOnEditor(environment2.getEditor());
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u00c7\u0002\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0012\u0010\u0004\u001a\u00020\u00052\b\u0010\u0006\u001a\u0004\u0018\u00010\u0007H\u0016\u00a8\u0006\b"}, d2={"Lcom/android/studio/ml/completion/SmlInlineCompletionProvider$SmlInlineCompletionProviderPresentation;", "Lcom/intellij/codeInsight/inline/completion/InlineCompletionProviderPresentation;", "<init>", "()V", "getTooltip", "Ljavax/swing/JComponent;", "project", "Lcom/intellij/openapi/project/Project;", "aiplugin.core.aicore"})
    @StabilityInferred(parameters=1)
    public static final class SmlInlineCompletionProviderPresentation
    implements InlineCompletionProviderPresentation {
        @NotNull
        public static final SmlInlineCompletionProviderPresentation INSTANCE = new SmlInlineCompletionProviderPresentation();
        public static final int $stable;

        private SmlInlineCompletionProviderPresentation() {
        }

        @NotNull
        public JComponent getTooltip(@Nullable Project project2) {
            return new JLabel();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0005\b\u0002\u0018\u00002\u00020\u0001B\u0015\u0012\f\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u00a2\u0006\u0004\b\u0005\u0010\u0006J\u0014\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003H\u0096@\u00a2\u0006\u0002\u0010\bR\u0014\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\t"}, d2={"Lcom/android/studio/ml/completion/SmlInlineCompletionProvider$SmlInlineCompletionSuggestion;", "Lcom/intellij/codeInsight/inline/completion/suggestion/InlineCompletionSuggestion;", "variants", "", "Lcom/intellij/codeInsight/inline/completion/suggestion/InlineCompletionVariant;", "<init>", "(Ljava/util/List;)V", "getVariants", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.core.aicore"})
    private static final class SmlInlineCompletionSuggestion
    implements InlineCompletionSuggestion {
        @NotNull
        private final List<InlineCompletionVariant> variants;

        public SmlInlineCompletionSuggestion(@NotNull List<? extends InlineCompletionVariant> variants) {
            Intrinsics.checkNotNullParameter(variants, (String)"variants");
            this.variants = variants;
        }

        @Nullable
        public Object getVariants(@NotNull Continuation<? super List<? extends InlineCompletionVariant>> $completion) {
            return this.variants;
        }
    }
}

