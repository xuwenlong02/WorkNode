/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.google.api.client.http.HttpHeaders
 *  com.google.api.services.cloudcode_pa.v1internal.model.ServerProcessingDetails
 *  com.google.api.services.cloudcode_pa.v1internal.model.Suggestion
 *  com.intellij.codeWithMe.ClientId
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Key
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.SetsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlinx.coroutines.flow.StateFlow
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.tools.intellij.aiplugin;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.CompletionModel;
import com.android.studio.ml.ErrorHandler;
import com.android.studio.ml.SmlCodeCompletionRequest;
import com.android.studio.ml.SmlCodeCompletionResponse;
import com.android.tools.idea.studiobot.Citation;
import com.android.tools.idea.studiobot.MimeType;
import com.android.tools.idea.studiobot.mimetype.MimeTypeUtilsKt;
import com.google.api.client.http.HttpHeaders;
import com.google.api.services.cloudcode_pa.v1internal.model.ServerProcessingDetails;
import com.google.api.services.cloudcode_pa.v1internal.model.Suggestion;
import com.google.studiobot.agentsdk.models.ModelId;
import com.google.tools.intellij.aiplugin.CompletionGenerationRequest;
import com.google.tools.intellij.aiplugin.analytics.CompletionCommonMetricsMetadata;
import com.google.tools.intellij.aiplugin.logs.GeminiBackendLogger;
import com.google.tools.intellij.aiplugin.network.NetworkStatusService;
import com.google.tools.intellij.aiplugin.quota.QuotaService;
import com.google.tools.intellij.aiplugin.recitation.RecitationUtils;
import com.intellij.codeWithMe.ClientId;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Key;
import java.util.Collection;
import java.util.List;
import java.util.Set;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.collections.SetsKt;
import kotlin.coroutines.Continuation;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlinx.coroutines.flow.StateFlow;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

/*
 * Illegal identifiers - consider using --renameillegalidents true
 */
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000v\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\b\u0007\u0018\u0000 .2\u00020\u0001:\u0002-.B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0017\u0010\u0010\u001a\u00020\u00112\u0006\u0010\u0012\u001a\u00020\u0013H\u0016\u00a2\u0006\u0004\b\u0014\u0010\u0015J\u001e\u0010\u001e\u001a\u00020\u001f2\u0006\u0010 \u001a\u00020!2\u0006\u0010\"\u001a\u00020#H\u0096@\u00a2\u0006\u0002\u0010$J\u0016\u0010%\u001a\b\u0012\u0004\u0012\u00020'0&2\u0006\u0010(\u001a\u00020)H\u0002J\u0010\u0010*\u001a\u00020+2\u0006\u0010,\u001a\u00020\tH\u0002R\u0014\u0010\u0004\u001a\u00020\u0005X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007R\u0014\u0010\b\u001a\u00020\tX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000bR\u000e\u0010\f\u001a\u00020\rX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u000e\u001a\u00020\u000fX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010\u0016\u001a\b\u0012\u0004\u0012\u00020\u00180\u0017X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0019\u0010\u001aR\u001a\u0010\u001b\u001a\b\u0012\u0004\u0012\u00020\u001c0\u0017X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001d\u0010\u001a\u00a8\u0006/"}, d2={"Lcom/google/tools/intellij/aiplugin/AiPluginCompletionModel;", "Lcom/android/studio/ml/CompletionModel;", "<init>", "()V", "id", "Lcom/google/studiobot/agentsdk/models/ModelId$Default;", "getId", "()Lcom/google/studiobot/agentsdk/models/ModelId$Default;", "displayName", "", "getDisplayName", "()Ljava/lang/String;", "logger", "Lcom/intellij/openapi/diagnostic/Logger;", "backendLogger", "Lcom/google/tools/intellij/aiplugin/logs/GeminiBackendLogger;", "isSupportedLanguage", "", "mimeType", "Lcom/android/tools/idea/studiobot/MimeType;", "isSupportedLanguage-qru2Y28", "(Ljava/lang/String;)Z", "networkStatus", "Lkotlinx/coroutines/flow/StateFlow;", "Lcom/android/studio/ml/CompletionModel$NetworkStatus;", "getNetworkStatus", "()Lkotlinx/coroutines/flow/StateFlow;", "quotaStatus", "Lcom/android/studio/ml/CompletionModel$QuotaStatus;", "getQuotaStatus", "complete", "Lcom/android/studio/ml/SmlCodeCompletionResponse;", "project", "Lcom/intellij/openapi/project/Project;", "req", "Lcom/android/studio/ml/SmlCodeCompletionRequest;", "(Lcom/intellij/openapi/project/Project;Lcom/android/studio/ml/SmlCodeCompletionRequest;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "buildCitationsList", "", "Lcom/android/tools/idea/studiobot/Citation;", "suggestion", "Lcom/google/api/services/cloudcode_pa/v1internal/model/Suggestion;", "getErrorSource", "Lcom/android/studio/ml/ErrorHandler$ErrorSource;", "completionMethod", "CompleteCodeMetadata", "Companion", "aiplugin.ij-platform"})
@StabilityInferred(parameters=0)
@SourceDebugExtension(value={"SMAP\nAiPluginCompletionModel.kt\nKotlin\n*S Kotlin\n*F\n+ 1 AiPluginCompletionModel.kt\ncom/google/tools/intellij/aiplugin/AiPluginCompletionModel\n+ 2 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n+ 3 service.kt\ncom/intellij/openapi/components/ServiceKt\n+ 4 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 5 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,375:1\n23#2:376\n23#2:410\n42#3,3:377\n42#3,3:381\n42#3,3:384\n42#3,3:392\n42#3,3:398\n42#3,3:407\n42#3,3:411\n42#3,3:414\n1#4:380\n777#5:387\n873#5,2:388\n777#5:390\n873#5:391\n874#5:395\n777#5:396\n873#5:397\n874#5:401\n1596#5:402\n1629#5,4:403\n*S KotlinDebug\n*F\n+ 1 AiPluginCompletionModel.kt\ncom/google/tools/intellij/aiplugin/AiPluginCompletionModel\n*L\n79#1:376\n181#1:410\n84#1:377,3\n96#1:381,3\n97#1:384,3\n121#1:392,3\n125#1:398,3\n174#1:407,3\n204#1:411,3\n205#1:414,3\n116#1:387\n116#1:388,2\n121#1:390\n121#1:391\n121#1:395\n124#1:396\n124#1:397\n124#1:401\n162#1:402\n162#1:403,4\n*E\n"})
public final class AiPluginCompletionModel
implements CompletionModel {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final ModelId.Default id = new ModelId.Default("Gemini");
    @NotNull
    private final String displayName;
    @NotNull
    private final Logger logger;
    @NotNull
    private final GeminiBackendLogger backendLogger;
    @NotNull
    private final StateFlow<CompletionModel.NetworkStatus> networkStatus;
    @NotNull
    private final StateFlow<CompletionModel.QuotaStatus> quotaStatus;
    public static final int $stable = 8;
    @NotNull
    private static final Set<MimeType> supportedLanguages;
    @NotNull
    private static final Key<Integer> RESPONSE_RECEIVED_INDEX;

    public AiPluginCompletionModel() {
        this.displayName = "GCA";
        AiPluginCompletionModel $this$thisLogger$iv = this;
        boolean $i$f$thisLogger = false;
        Logger logger = Logger.getInstance(AiPluginCompletionModel.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        this.logger = logger;
        this.backendLogger = GeminiBackendLogger.Companion.getINSTANCE();
        boolean $i$f$service = false;
        Class<NetworkStatusService> serviceClass$iv = NetworkStatusService.class;
        Object object = ApplicationManager.getApplication().getService(serviceClass$iv);
        if (object == null) {
            throw new RuntimeException("Cannot find service " + serviceClass$iv.getName() + " (classloader=" + serviceClass$iv.getClassLoader() + ", client=" + ClientId.Companion.getCurrentOrNull() + ')');
        }
        this.networkStatus = ((NetworkStatusService)object).getNetworkStatus();
        this.quotaStatus = QuotaService.Companion.getInstance().getQuotaStatus();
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
        return MimeTypeUtilsKt.isText-qru2Y28(mimeType2) || supportedLanguages.contains(MimeType.box-impl(MimeTypeUtilsKt.base-qru2Y28(mimeType2)));
    }

    @Override
    @NotNull
    public StateFlow<CompletionModel.NetworkStatus> getNetworkStatus() {
        return this.networkStatus;
    }

    @Override
    @NotNull
    public StateFlow<CompletionModel.QuotaStatus> getQuotaStatus() {
        return this.quotaStatus;
    }

    /*
     * Exception decompiling
     */
    @Override
    @Nullable
    public Object complete(@NotNull Project var1_1, @NotNull SmlCodeCompletionRequest var2_2, @NotNull Continuation<? super SmlCodeCompletionResponse> $completion) {
        /*
         * This method has failed to decompile.  When submitting a bug report, please provide this stack trace, and (if you hold appropriate legal rights) the relevant class file.
         * 
         * org.benf.cfr.reader.util.ConfusedCFRException: Tried to end blocks [1[TRYBLOCK]], but top level block is 13[WHILELOOP]
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.processEndingBlocks(Op04StructuredStatement.java:435)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.buildNestedBlocks(Op04StructuredStatement.java:484)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op03SimpleStatement.createInitialStructuredBlock(Op03SimpleStatement.java:736)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisInner(CodeAnalyser.java:850)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisOrWrapFail(CodeAnalyser.java:278)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysis(CodeAnalyser.java:201)
         *     at org.benf.cfr.reader.entities.attributes.AttributeCode.analyse(AttributeCode.java:94)
         *     at org.benf.cfr.reader.entities.Method.analyse(Method.java:531)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseMid(ClassFile.java:1055)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseTop(ClassFile.java:942)
         *     at org.benf.cfr.reader.Driver.doJarVersionTypes(Driver.java:257)
         *     at org.benf.cfr.reader.Driver.doJar(Driver.java:139)
         *     at org.benf.cfr.reader.CfrDriverImpl.analyse(CfrDriverImpl.java:76)
         *     at org.benf.cfr.reader.Main.main(Main.java:54)
         */
        throw new IllegalStateException("Decompilation failed");
    }

    private final List<Citation> buildCitationsList(Suggestion suggestion) {
        boolean $i$f$service = false;
        Class<RecitationUtils> serviceClass$iv = RecitationUtils.class;
        Object object = ApplicationManager.getApplication().getService(serviceClass$iv);
        if (object == null) {
            throw new RuntimeException("Cannot find service " + serviceClass$iv.getName() + " (classloader=" + serviceClass$iv.getClassLoader() + ", client=" + ClientId.Companion.getCurrentOrNull() + ')');
        }
        $i$f$service = false;
        serviceClass$iv = RecitationUtils.class;
        Object object2 = ApplicationManager.getApplication().getService(serviceClass$iv);
        if (object2 == null) {
            throw new RuntimeException("Cannot find service " + serviceClass$iv.getName() + " (classloader=" + serviceClass$iv.getClassLoader() + ", client=" + ClientId.Companion.getCurrentOrNull() + ')');
        }
        return CollectionsKt.plus((Collection)((RecitationUtils)object).buildCitationsList(suggestion.getCitations()), (Iterable)((RecitationUtils)object2).buildPromptCitationsList(suggestion.getPromptCitations()));
    }

    private final ErrorHandler.ErrorSource getErrorSource(String completionMethod) {
        String string = completionMethod;
        return Intrinsics.areEqual((Object)string, (Object)"CompleteCode") ? ErrorHandler.ErrorSource.CompleteCode : (Intrinsics.areEqual((Object)string, (Object)"GenerateCode") ? ErrorHandler.ErrorSource.GenerateCode : ErrorHandler.ErrorSource.Unknown);
    }

    static {
        Object[] objectArray = new MimeType[]{MimeType.box-impl(MimeType.Companion.getDART-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getBATCH-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getPOWERSHELL-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getSHELL-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getSWIFT-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getXSL-i_3W7CY())};
        supportedLanguages = SetsKt.setOf((Object[])objectArray);
        Key key = Key.create((String)"AiPluginCompletionModel.RESPONSE_RECEIVED_INDEX");
        Intrinsics.checkNotNullExpressionValue((Object)key, (String)"create(...)");
        RESPONSE_RECEIVED_INDEX = key;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000*\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\"\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u0017\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\bR$\u0010\t\u001a\u0015\u0012\f\u0012\n \f*\u0004\u0018\u00010\u000b0\u000b0\n\u00a2\u0006\u0002\b\r\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000f\u00a8\u0006\u0010"}, d2={"Lcom/google/tools/intellij/aiplugin/AiPluginCompletionModel$Companion;", "", "<init>", "()V", "supportedLanguages", "", "Lcom/android/tools/idea/studiobot/MimeType;", "getSupportedLanguages", "()Ljava/util/Set;", "RESPONSE_RECEIVED_INDEX", "Lcom/intellij/openapi/util/Key;", "", "kotlin.jvm.PlatformType", "Lorg/jetbrains/annotations/NotNull;", "getRESPONSE_RECEIVED_INDEX", "()Lcom/intellij/openapi/util/Key;", "aiplugin.ij-platform"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final Set<MimeType> getSupportedLanguages() {
            return supportedLanguages;
        }

        @NotNull
        public final Key<Integer> getRESPONSE_RECEIVED_INDEX() {
            return RESPONSE_RECEIVED_INDEX;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000F\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0018\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0002\b\u0087\b\u0018\u00002\u00020\u0001BG\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0005\u0012\u0006\u0010\u0007\u001a\u00020\b\u0012\b\u0010\t\u001a\u0004\u0018\u00010\n\u0012\f\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\r0\f\u0012\u0006\u0010\u000e\u001a\u00020\u000f\u00a2\u0006\u0004\b\u0010\u0010\u0011J\t\u0010\u001f\u001a\u00020\u0003H\u00c6\u0003J\t\u0010 \u001a\u00020\u0005H\u00c6\u0003J\t\u0010!\u001a\u00020\u0005H\u00c6\u0003J\t\u0010\"\u001a\u00020\bH\u00c6\u0003J\u000b\u0010#\u001a\u0004\u0018\u00010\nH\u00c6\u0003J\u000f\u0010$\u001a\b\u0012\u0004\u0012\u00020\r0\fH\u00c6\u0003J\t\u0010%\u001a\u00020\u000fH\u00c6\u0003JW\u0010&\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u00052\b\b\u0002\u0010\u0006\u001a\u00020\u00052\b\b\u0002\u0010\u0007\u001a\u00020\b2\n\b\u0002\u0010\t\u001a\u0004\u0018\u00010\n2\u000e\b\u0002\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\r0\f2\b\b\u0002\u0010\u000e\u001a\u00020\u000fH\u00c6\u0001J\u0014\u0010'\u001a\u00020(2\b\u0010)\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010*\u001a\u00020+H\u00d6\u0081\u0004J\n\u0010,\u001a\u00020\u0005H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0012\u0010\u0013R\u0011\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0014\u0010\u0015R\u0011\u0010\u0006\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0016\u0010\u0015R\u0011\u0010\u0007\u001a\u00020\b\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0017\u0010\u0018R\u0013\u0010\t\u001a\u0004\u0018\u00010\n\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0019\u0010\u001aR\u0017\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\r0\f\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001b\u0010\u001cR\u0011\u0010\u000e\u001a\u00020\u000f\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001d\u0010\u001e\u00a8\u0006-"}, d2={"Lcom/google/tools/intellij/aiplugin/AiPluginCompletionModel$CompleteCodeMetadata;", "", "request", "Lcom/google/tools/intellij/aiplugin/CompletionGenerationRequest;", "sessionIndex", "", "completionIndex", "responseHeaders", "Lcom/google/api/client/http/HttpHeaders;", "processingDetails", "Lcom/google/api/services/cloudcode_pa/v1internal/model/ServerProcessingDetails;", "suggestions", "", "Lcom/google/api/services/cloudcode_pa/v1internal/model/Suggestion;", "metricsMetadata", "Lcom/google/tools/intellij/aiplugin/analytics/CompletionCommonMetricsMetadata;", "<init>", "(Lcom/google/tools/intellij/aiplugin/CompletionGenerationRequest;Ljava/lang/String;Ljava/lang/String;Lcom/google/api/client/http/HttpHeaders;Lcom/google/api/services/cloudcode_pa/v1internal/model/ServerProcessingDetails;Ljava/util/List;Lcom/google/tools/intellij/aiplugin/analytics/CompletionCommonMetricsMetadata;)V", "getRequest", "()Lcom/google/tools/intellij/aiplugin/CompletionGenerationRequest;", "getSessionIndex", "()Ljava/lang/String;", "getCompletionIndex", "getResponseHeaders", "()Lcom/google/api/client/http/HttpHeaders;", "getProcessingDetails", "()Lcom/google/api/services/cloudcode_pa/v1internal/model/ServerProcessingDetails;", "getSuggestions", "()Ljava/util/List;", "getMetricsMetadata", "()Lcom/google/tools/intellij/aiplugin/analytics/CompletionCommonMetricsMetadata;", "component1", "component2", "component3", "component4", "component5", "component6", "component7", "copy", "equals", "", "other", "hashCode", "", "toString", "aiplugin.ij-platform"})
    @StabilityInferred(parameters=0)
    public static final class CompleteCodeMetadata {
        @NotNull
        private final CompletionGenerationRequest request;
        @NotNull
        private final String sessionIndex;
        @NotNull
        private final String completionIndex;
        @NotNull
        private final HttpHeaders responseHeaders;
        @Nullable
        private final ServerProcessingDetails processingDetails;
        @NotNull
        private final List<Suggestion> suggestions;
        @NotNull
        private final CompletionCommonMetricsMetadata metricsMetadata;
        public static final int $stable = 8;

        public CompleteCodeMetadata(@NotNull CompletionGenerationRequest request2, @NotNull String sessionIndex, @NotNull String completionIndex, @NotNull HttpHeaders responseHeaders, @Nullable ServerProcessingDetails processingDetails, @NotNull List<Suggestion> suggestions, @NotNull CompletionCommonMetricsMetadata metricsMetadata) {
            Intrinsics.checkNotNullParameter((Object)request2, (String)"request");
            Intrinsics.checkNotNullParameter((Object)sessionIndex, (String)"sessionIndex");
            Intrinsics.checkNotNullParameter((Object)completionIndex, (String)"completionIndex");
            Intrinsics.checkNotNullParameter((Object)responseHeaders, (String)"responseHeaders");
            Intrinsics.checkNotNullParameter(suggestions, (String)"suggestions");
            Intrinsics.checkNotNullParameter((Object)metricsMetadata, (String)"metricsMetadata");
            this.request = request2;
            this.sessionIndex = sessionIndex;
            this.completionIndex = completionIndex;
            this.responseHeaders = responseHeaders;
            this.processingDetails = processingDetails;
            this.suggestions = suggestions;
            this.metricsMetadata = metricsMetadata;
        }

        @NotNull
        public final CompletionGenerationRequest getRequest() {
            return this.request;
        }

        @NotNull
        public final String getSessionIndex() {
            return this.sessionIndex;
        }

        @NotNull
        public final String getCompletionIndex() {
            return this.completionIndex;
        }

        @NotNull
        public final HttpHeaders getResponseHeaders() {
            return this.responseHeaders;
        }

        @Nullable
        public final ServerProcessingDetails getProcessingDetails() {
            return this.processingDetails;
        }

        @NotNull
        public final List<Suggestion> getSuggestions() {
            return this.suggestions;
        }

        @NotNull
        public final CompletionCommonMetricsMetadata getMetricsMetadata() {
            return this.metricsMetadata;
        }

        @NotNull
        public final CompletionGenerationRequest component1() {
            return this.request;
        }

        @NotNull
        public final String component2() {
            return this.sessionIndex;
        }

        @NotNull
        public final String component3() {
            return this.completionIndex;
        }

        @NotNull
        public final HttpHeaders component4() {
            return this.responseHeaders;
        }

        @Nullable
        public final ServerProcessingDetails component5() {
            return this.processingDetails;
        }

        @NotNull
        public final List<Suggestion> component6() {
            return this.suggestions;
        }

        @NotNull
        public final CompletionCommonMetricsMetadata component7() {
            return this.metricsMetadata;
        }

        @NotNull
        public final CompleteCodeMetadata copy(@NotNull CompletionGenerationRequest request2, @NotNull String sessionIndex, @NotNull String completionIndex, @NotNull HttpHeaders responseHeaders, @Nullable ServerProcessingDetails processingDetails, @NotNull List<Suggestion> suggestions, @NotNull CompletionCommonMetricsMetadata metricsMetadata) {
            Intrinsics.checkNotNullParameter((Object)request2, (String)"request");
            Intrinsics.checkNotNullParameter((Object)sessionIndex, (String)"sessionIndex");
            Intrinsics.checkNotNullParameter((Object)completionIndex, (String)"completionIndex");
            Intrinsics.checkNotNullParameter((Object)responseHeaders, (String)"responseHeaders");
            Intrinsics.checkNotNullParameter(suggestions, (String)"suggestions");
            Intrinsics.checkNotNullParameter((Object)metricsMetadata, (String)"metricsMetadata");
            return new CompleteCodeMetadata(request2, sessionIndex, completionIndex, responseHeaders, processingDetails, suggestions, metricsMetadata);
        }

        public static /* synthetic */ CompleteCodeMetadata copy$default(CompleteCodeMetadata completeCodeMetadata, CompletionGenerationRequest completionGenerationRequest, String string, String string2, HttpHeaders httpHeaders, ServerProcessingDetails serverProcessingDetails, List list, CompletionCommonMetricsMetadata completionCommonMetricsMetadata, int n, Object object) {
            if ((n & 1) != 0) {
                completionGenerationRequest = completeCodeMetadata.request;
            }
            if ((n & 2) != 0) {
                string = completeCodeMetadata.sessionIndex;
            }
            if ((n & 4) != 0) {
                string2 = completeCodeMetadata.completionIndex;
            }
            if ((n & 8) != 0) {
                httpHeaders = completeCodeMetadata.responseHeaders;
            }
            if ((n & 0x10) != 0) {
                serverProcessingDetails = completeCodeMetadata.processingDetails;
            }
            if ((n & 0x20) != 0) {
                list = completeCodeMetadata.suggestions;
            }
            if ((n & 0x40) != 0) {
                completionCommonMetricsMetadata = completeCodeMetadata.metricsMetadata;
            }
            return completeCodeMetadata.copy(completionGenerationRequest, string, string2, httpHeaders, serverProcessingDetails, list, completionCommonMetricsMetadata);
        }

        @NotNull
        public String toString() {
            return "CompleteCodeMetadata(request=" + this.request + ", sessionIndex=" + this.sessionIndex + ", completionIndex=" + this.completionIndex + ", responseHeaders=" + this.responseHeaders + ", processingDetails=" + this.processingDetails + ", suggestions=" + this.suggestions + ", metricsMetadata=" + this.metricsMetadata + ")";
        }

        public int hashCode() {
            int result2 = this.request.hashCode();
            result2 = result2 * 31 + this.sessionIndex.hashCode();
            result2 = result2 * 31 + this.completionIndex.hashCode();
            result2 = result2 * 31 + this.responseHeaders.hashCode();
            result2 = result2 * 31 + (this.processingDetails == null ? 0 : this.processingDetails.hashCode());
            result2 = result2 * 31 + ((Object)this.suggestions).hashCode();
            result2 = result2 * 31 + this.metricsMetadata.hashCode();
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof CompleteCodeMetadata)) {
                return false;
            }
            CompleteCodeMetadata completeCodeMetadata = (CompleteCodeMetadata)other;
            if (!Intrinsics.areEqual((Object)this.request, (Object)completeCodeMetadata.request)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.sessionIndex, (Object)completeCodeMetadata.sessionIndex)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.completionIndex, (Object)completeCodeMetadata.completionIndex)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.responseHeaders, (Object)completeCodeMetadata.responseHeaders)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.processingDetails, (Object)completeCodeMetadata.processingDetails)) {
                return false;
            }
            if (!Intrinsics.areEqual(this.suggestions, completeCodeMetadata.suggestions)) {
                return false;
            }
            return Intrinsics.areEqual((Object)this.metricsMetadata, (Object)completeCodeMetadata.metricsMetadata);
        }
    }
}

