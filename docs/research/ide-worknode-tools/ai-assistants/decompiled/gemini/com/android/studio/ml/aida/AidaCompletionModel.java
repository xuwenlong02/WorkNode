/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  aida.io.grpc.Status
 *  aida.io.grpc.StatusRuntimeException
 *  aida.io.grpc.stub.StreamObserver
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.google.labs.aida.proto.AIServiceGrpc$AIServiceStub
 *  com.google.labs.aida.proto.CompletionRequest
 *  com.google.labs.aida.proto.CompletionResponse
 *  com.google.labs.aida.proto.GenerationSample
 *  com.google.labs.aida.proto.GenerationSample$Metadata$AttributionMetadata$Citation
 *  com.google.labs.aida.proto.UserTier
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.TextRange
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlin.time.Duration
 *  kotlinx.coroutines.CompletableDeferred
 *  kotlinx.coroutines.CompletableDeferredKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.aida;

import aida.io.grpc.Status;
import aida.io.grpc.StatusRuntimeException;
import aida.io.grpc.stub.StreamObserver;
import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.CompletionEvent;
import com.android.studio.ml.CompletionFlags;
import com.android.studio.ml.CompletionModel;
import com.android.studio.ml.MetricsReporter;
import com.android.studio.ml.SmlCodeCompletionEvent;
import com.android.studio.ml.SmlCodeCompletionRequest;
import com.android.studio.ml.SmlCodeCompletionResponse;
import com.android.studio.ml.SmlCodeCompletionSample;
import com.android.studio.ml.aida.AidaBackendFlags;
import com.android.studio.ml.aida.AidaCompletionModel;
import com.android.studio.ml.aida.AidaCompletionModelKt;
import com.android.studio.ml.aida.AidaEndpoint;
import com.android.studio.ml.aida.AidaProtoUtils;
import com.android.studio.ml.aida.HourlyRateLimiter;
import com.android.studio.ml.completion.metrics.SmlInlineCompletionMetricsService;
import com.android.studio.ml.metrics.ActionHistoryTracker;
import com.android.studio.ml.metrics.ActionType;
import com.android.studio.ml.metrics.SessionIdProvider;
import com.android.tools.idea.studiobot.Citation;
import com.android.tools.idea.studiobot.CitationAction;
import com.android.tools.idea.studiobot.mimetype.MimeTypeUtilsKt;
import com.google.labs.aida.proto.AIServiceGrpc;
import com.google.labs.aida.proto.CompletionRequest;
import com.google.labs.aida.proto.CompletionResponse;
import com.google.labs.aida.proto.GenerationSample;
import com.google.labs.aida.proto.UserTier;
import com.google.studiobot.agentsdk.models.ModelId;
import com.google.tools.intellij.aiplugin.logs.GeminiBackendLogger;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.TextRange;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.concurrent.TimeUnit;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlin.time.Duration;
import kotlinx.coroutines.CompletableDeferred;
import kotlinx.coroutines.CompletableDeferredKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

/*
 * Illegal identifiers - consider using --renameillegalidents true
 */
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000x\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\b\u0007\u0018\u00002\u00020\u0001B\u0019\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\b\b\u0002\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\u0017\u0010\u0018\u001a\u00020\u00192\u0006\u0010\u001a\u001a\u00020\u001bH\u0016\u00a2\u0006\u0004\b\u001c\u0010\u001dJ\b\u0010\u001e\u001a\u00020\u001fH\u0016J\u001e\u0010 \u001a\u00020!2\u0006\u0010\"\u001a\u00020#2\u0006\u0010$\u001a\u00020%H\u0096@\u00a2\u0006\u0002\u0010&J\u0010\u0010'\u001a\u00020(2\u0006\u0010)\u001a\u00020*H\u0002J\u0010\u0010+\u001a\u00020(2\u0006\u0010,\u001a\u00020-H\u0002R\u0010\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010\bR\u0014\u0010\t\u001a\u00020\nX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000b\u0010\fR\u0014\u0010\r\u001a\u00020\u000eX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000f\u0010\u0010R\u000e\u0010\u0011\u001a\u00020\u0012X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0013\u001a\u00020\u0014X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0015\u001a\u00020\u0016X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0017\u001a\u00020\u000eX\u0082D\u00a2\u0006\u0002\n\u0000\u00a8\u0006."}, d2={"Lcom/android/studio/ml/aida/AidaCompletionModel;", "Lcom/android/studio/ml/CompletionModel;", "completionsPerHour", "", "completionDeadline", "Lkotlin/time/Duration;", "<init>", "(IJLkotlin/jvm/internal/DefaultConstructorMarker;)V", "J", "id", "Lcom/google/studiobot/agentsdk/models/ModelId$Default;", "getId", "()Lcom/google/studiobot/agentsdk/models/ModelId$Default;", "displayName", "", "getDisplayName", "()Ljava/lang/String;", "ideaLogger", "Lcom/intellij/openapi/diagnostic/Logger;", "backendLogger", "Lcom/google/tools/intellij/aiplugin/logs/GeminiBackendLogger;", "completionRateLimiter", "Lcom/android/studio/ml/aida/HourlyRateLimiter;", "modelId", "isSupportedLanguage", "", "mimeType", "Lcom/android/tools/idea/studiobot/MimeType;", "isSupportedLanguage-qru2Y28", "(Ljava/lang/String;)Z", "flags", "Lcom/android/studio/ml/CompletionFlags;", "complete", "Lcom/android/studio/ml/SmlCodeCompletionResponse;", "project", "Lcom/intellij/openapi/project/Project;", "req", "Lcom/android/studio/ml/SmlCodeCompletionRequest;", "(Lcom/intellij/openapi/project/Project;Lcom/android/studio/ml/SmlCodeCompletionRequest;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "logCompletionRequest", "", "completeRequest", "Lcom/google/labs/aida/proto/CompletionRequest;", "logCompletionResponse", "response", "Lcom/google/labs/aida/proto/CompletionResponse;", "aiplugin.core.aicore"})
@StabilityInferred(parameters=0)
@SourceDebugExtension(value={"SMAP\nAidaCompletionModel.kt\nKotlin\n*S Kotlin\n*F\n+ 1 AidaCompletionModel.kt\ncom/android/studio/ml/aida/AidaCompletionModel\n+ 2 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n+ 3 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,200:1\n23#2:201\n1596#3:202\n1629#3,3:203\n1586#3:206\n1661#3,3:207\n1632#3:210\n777#3:211\n873#3,2:212\n1834#3,4:214\n1915#3,2:218\n*S KotlinDebug\n*F\n+ 1 AidaCompletionModel.kt\ncom/android/studio/ml/aida/AidaCompletionModel\n*L\n62#1:201\n120#1:202\n120#1:203,3\n124#1:206\n124#1:207,3\n120#1:210\n136#1:211\n136#1:212,2\n149#1:214,4\n179#1:218,2\n*E\n"})
public final class AidaCompletionModel
implements CompletionModel {
    private final long completionDeadline;
    @NotNull
    private final ModelId.Default id;
    @NotNull
    private final String displayName;
    @NotNull
    private final Logger ideaLogger;
    @NotNull
    private final GeminiBackendLogger backendLogger;
    @NotNull
    private final HourlyRateLimiter completionRateLimiter;
    @NotNull
    private final String modelId;
    public static final int $stable = 8;

    private AidaCompletionModel(int completionsPerHour, long completionDeadline) {
        this.completionDeadline = completionDeadline;
        this.id = new ModelId.Default("Gemini");
        this.displayName = "AIDA";
        AidaCompletionModel $this$thisLogger$iv = this;
        boolean $i$f$thisLogger = false;
        Logger logger = Logger.getInstance(AidaCompletionModel.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        this.ideaLogger = logger;
        this.backendLogger = GeminiBackendLogger.Companion.getINSTANCE();
        this.completionRateLimiter = new HourlyRateLimiter(completionsPerHour, null, 2, null);
        this.modelId = "com.android.studio.ml.AidaModel";
    }

    public /* synthetic */ AidaCompletionModel(int n, long l2, int n2, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n2 & 2) != 0) {
            l2 = AidaCompletionModelKt.access$getCOMPLETION_DEADLINE$p();
        }
        this(n, l2, null);
    }

    @Override
    @NotNull
    public ModelId.Default getId() {
        return this.id;
    }

    @Override
    @NotNull
    public String getDisplayName() {
        return this.displayName;
    }

    @Override
    public boolean isSupportedLanguage-qru2Y28(@NotNull String mimeType2) {
        Intrinsics.checkNotNullParameter((Object)mimeType2, (String)"mimeType");
        return MimeTypeUtilsKt.isText-qru2Y28(mimeType2);
    }

    @Override
    @NotNull
    public CompletionFlags flags() {
        return new CompletionFlags(){

            public boolean isFileContextEnabled() {
                return AidaBackendFlags.Companion.isFileContextForCompletionEnabled();
            }
        };
    }

    /*
     * Unable to fully structure code
     * Could not resolve type clashes
     */
    @Override
    @Nullable
    public Object complete(@NotNull Project var1_1, @NotNull SmlCodeCompletionRequest var2_2, @NotNull Continuation<? super SmlCodeCompletionResponse> $completion) {
        if (!($completion instanceof complete.1)) ** GOTO lbl-1000
        var41_4 = $completion;
        if ((var41_4.label & -2147483648) != 0) {
            var41_4.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ AidaCompletionModel this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.complete(null, null, (Continuation<? super SmlCodeCompletionResponse>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var52_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                if (!this.completionRateLimiter.acquire()) {
                    this.ideaLogger.warn("Exceeded rate limit");
                    return SmlCodeCompletionResponse.Companion.getEMPTY();
                }
                lastAction = AidaBackendFlags.Companion.isLastActionHistoryEnabled() != false ? ActionHistoryTracker.Companion.getInstance().getLastAction() : ActionType.Action.box-impl(ActionType.Companion.getUNKNOWN_ACTION-aSLa0kk());
                completeRequest = AidaProtoUtils.INSTANCE.completionRequest(req, SessionIdProvider.Companion.getSessionId(), lastAction);
                this.logCompletionRequest(completeRequest);
                deferred = CompletableDeferredKt.CompletableDeferred$default(null, (int)1, null);
                ((AIServiceGrpc.AIServiceStub)AidaEndpoint.Companion.getInstance().getAsyncStub().withDeadlineAfter(Duration.getInWholeMilliseconds-impl((long)this.completionDeadline), TimeUnit.MILLISECONDS)).completeCode(completeRequest, (StreamObserver)new StreamObserver<CompletionResponse>((CompletableDeferred<CompletionResponse>)deferred, this){
                    final /* synthetic */ CompletableDeferred<CompletionResponse> $deferred;
                    final /* synthetic */ AidaCompletionModel this$0;
                    {
                        this.$deferred = $deferred;
                        this.this$0 = $receiver;
                    }

                    public void onNext(CompletionResponse response2) {
                        Intrinsics.checkNotNullParameter((Object)response2, (String)"response");
                        this.$deferred.complete((Object)response2);
                    }

                    public void onError(Throwable t) {
                        Intrinsics.checkNotNullParameter((Object)t, (String)"t");
                        StatusRuntimeException statusRuntimeException = t instanceof StatusRuntimeException ? (StatusRuntimeException)t : null;
                        Status status2 = statusRuntimeException != null ? statusRuntimeException.getStatus() : null;
                        MetricsReporter.Companion.getInstance().logCompletionEvent(new CompletionEvent.CompletionRequestError(AidaCompletionModel.access$getModelId$p(this.this$0), status2));
                        AidaCompletionModel.access$getIdeaLogger$p(this.this$0).info("Completion request failed", t);
                        this.$deferred.complete(null);
                    }

                    public void onCompleted() {
                    }
                });
                $continuation.L$0 = req;
                $continuation.label = 1;
                v0 = deferred.await((Continuation)$continuation);
                if (v0 == var52_6) {
                    return var52_6;
                }
                ** GOTO lbl30
            }
            case 1: {
                req = (SmlCodeCompletionRequest)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl30:
                // 2 sources

                v1 = (CompletionResponse)v0;
                if (v1 == null) {
                    return SmlCodeCompletionResponse.Companion.getEMPTY();
                }
                response = v1;
                this.logCompletionResponse(response);
                v2 = response.getGeneratedSamplesList();
                Intrinsics.checkNotNullExpressionValue((Object)v2, (String)"getGeneratedSamplesList(...)");
                $this$mapIndexed$iv = v2;
                $i$f$mapIndexed = false;
                var11_14 = $this$mapIndexed$iv;
                destination$iv$iv /* !! */  = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$mapIndexed$iv, (int)10));
                $i$f$mapIndexedTo = false;
                index$iv$iv = 0;
                for (T item$iv$iv : $this$mapIndexedTo$iv$iv) {
                    if ((var17_25 = index$iv$iv++) < 0) {
                        CollectionsKt.throwIndexOverflow();
                    }
                    var18_27 = (GenerationSample)item$iv$iv;
                    var19_29 = var17_25;
                    var34_44 = destination$iv$iv /* !! */ ;
                    $i$a$-mapIndexed-AidaCompletionModel$complete$allSuggestions$1 = false;
                    Intrinsics.checkNotNullExpressionValue((Object)s.getGenerationString(), (String)"getGenerationString(...)");
                    v3 = s.getScore();
                    v4 = s.getMetadata().getAttributionMetadata().getCitationsList();
                    Intrinsics.checkNotNullExpressionValue((Object)v4, (String)"getCitationsList(...)");
                    var21_31 = v4;
                    var22_32 = v3;
                    $i$f$map = false;
                    var25_35 = $this$map$iv;
                    destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                    $i$f$mapTo = false;
                    for (T item$iv$iv : $this$mapTo$iv$iv) {
                        var30_40 = (GenerationSample.Metadata.AttributionMetadata.Citation)item$iv$iv;
                        var31_41 = destination$iv$iv;
                        $i$a$-map-AidaCompletionModel$complete$allSuggestions$1$1 = false;
                        var31_41.add(new Citation.Web(CitationAction.CITE_INDIRECT, it.getUri(), new TextRange(it.getStartIndex(), it.getEndIndex()), ((var33_43 = (CharSequence)it.getLicense()) == null || var33_43.length() == 0) != false ? null : it.getLicense()));
                    }
                    var31_41 = (List)destination$iv$iv;
                    var42_45 = index;
                    var43_46 = var31_41;
                    var44_47 = var22_32;
                    var45_48 = var23_33;
                    var34_44.add(new SmlCodeCompletionSample(var45_48, var44_47, var43_46, (int)var42_45));
                }
                allSuggestions = (List)destination$iv$iv /* !! */ ;
                $this$filter$iv = allSuggestions;
                $i$f$filter = false;
                destination$iv$iv /* !! */  = $this$filter$iv;
                destination$iv$iv = new ArrayList<E>();
                $i$f$filterTo = false;
                for (T element$iv$iv : $this$filterTo$iv$iv) {
                    it = (SmlCodeCompletionSample)element$iv$iv;
                    $i$a$-filter-AidaCompletionModel$complete$filteredSuggestions$1 = false;
                    if (!(it.getCitations().isEmpty() != false && AidaCompletionModelKt.access$hasRtlCharacters(it.getCompletion()) == false)) continue;
                    destination$iv$iv.add(element$iv$iv);
                }
                filteredSuggestions = (List)destination$iv$iv;
                $this$filter$iv = allSuggestions;
                var38_50 = allSuggestions.size();
                var37_51 = req.getMimeType-i_3W7CY();
                var36_52 = req.getTrigger();
                var35_53 = "com.android.studio.ml.AidaModel";
                var34_44 = SmlInlineCompletionMetricsService.Companion;
                $i$f$count = false;
                if ($this$count$iv instanceof Collection && ((Collection)$this$count$iv).isEmpty()) {
                    v5 = 0;
                } else {
                    count$iv = 0;
                    for (T element$iv : $this$count$iv) {
                        it = (SmlCodeCompletionSample)element$iv;
                        $i$a$-count-AidaCompletionModel$complete$3 = false;
                        v6 = !((Collection)it.getCitations()).isEmpty();
                        if (!v6 || ++count$iv >= 0) continue;
                        CollectionsKt.throwCountOverflow();
                    }
                    v5 = count$iv;
                }
                var39_54 = v5;
                var46_55 = null;
                var47_56 = var39_54;
                var48_57 = var38_50;
                var49_58 = var37_51;
                var50_59 = var36_52;
                var51_60 = var35_53;
                var34_44.recordCompletionResponseSuccess(new SmlCodeCompletionEvent.CompletionResponseSuccess(var51_60, var50_59, var49_58, var48_57, var47_56, var46_55));
                return new SmlCodeCompletionResponse(filteredSuggestions, response);
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private final void logCompletionRequest(CompletionRequest completeRequest) {
        String string = completeRequest.getPrefix();
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getPrefix(...)");
        String prefix = StringsKt.replace$default((String)AidaCompletionModelKt.ellipsize$default(string, 0, 1, null), (String)"\n", (String)"\\n", (boolean)false, (int)4, null);
        String string2 = completeRequest.getSuffix();
        Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"getSuffix(...)");
        String suffix = StringsKt.replace$default((String)AidaCompletionModelKt.ellipsize$default(string2, 0, 1, null), (String)"\n", (String)"\\n", (boolean)false, (int)4, null);
        int additionalFileCount = completeRequest.getAdditionalFilesCount();
        String currentFilePath = completeRequest.getCurrentFilePath();
        UserTier userTier = completeRequest.getMetadata().getUserTier();
        this.ideaLogger.info("completion request from file " + currentFilePath);
        this.backendLogger.info("completion request from file " + currentFilePath);
        this.backendLogger.info("prefix=`" + prefix + "` suffix=`" + suffix + "` contextFileCount=" + additionalFileCount + " userTier=" + userTier);
    }

    private final void logCompletionResponse(CompletionResponse response2) {
        String modelId = String.valueOf(response2.getMetadata().getInferenceOptionMetadata().getModelId().hashCode());
        List list = response2.getMetadata().getServerExperimentIdsList();
        Intrinsics.checkNotNullExpressionValue((Object)list, (String)"getServerExperimentIdsList(...)");
        String experiments = CollectionsKt.joinToString$default((Iterable)list, (CharSequence)", ", null, null, (int)0, null, null, (int)62, null);
        long rpcId = response2.getMetadata().getRpcGlobalId();
        int sampleCount = response2.getGeneratedSamplesCount();
        String metadata = "completion response: model-id: " + modelId + ", rpc-id=" + rpcId + ", experiments: [" + experiments + "], sample-count: " + sampleCount;
        this.ideaLogger.info(metadata);
        this.backendLogger.info(metadata);
        List list2 = response2.getGeneratedSamplesList();
        Intrinsics.checkNotNullExpressionValue((Object)list2, (String)"getGeneratedSamplesList(...)");
        Iterable $this$forEach$iv = list2;
        boolean $i$f$forEach = false;
        for (Object element$iv : $this$forEach$iv) {
            GenerationSample it = (GenerationSample)element$iv;
            boolean bl = false;
            int citationCount = it.getMetadata().getAttributionMetadata().getCitationsCount();
            int n = it.getSampleId();
            float f = it.getScore();
            String string = it.getGenerationString();
            Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getGenerationString(...)");
            this.backendLogger.info("sample-id: " + n + ", score: " + f + ", generation: " + AidaCompletionModelKt.ellipsize$default(string, 0, 1, null) + ", citation-count: " + citationCount);
        }
    }

    public /* synthetic */ AidaCompletionModel(int completionsPerHour, long completionDeadline, DefaultConstructorMarker $constructor_marker) {
        this(completionsPerHour, completionDeadline);
    }

    public static final /* synthetic */ String access$getModelId$p(AidaCompletionModel $this) {
        return $this.modelId;
    }

    public static final /* synthetic */ Logger access$getIdeaLogger$p(AidaCompletionModel $this) {
        return $this.ideaLogger;
    }
}

