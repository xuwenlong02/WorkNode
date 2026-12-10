/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.codeInsight.inline.completion.InlineCompletionProviderID
 *  com.intellij.codeInsight.inline.completion.InlineCompletionRequest
 *  com.intellij.codeWithMe.ClientId
 *  com.intellij.openapi.application.ActionsKt
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.components.ComponentManager
 *  com.intellij.openapi.components.ServicesKt
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.fileEditor.impl.EditorHistoryManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.TextRange
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.openapi.vfs.VirtualFileUtil
 *  com.intellij.psi.PsiElement
 *  kotlin.Metadata
 *  kotlin.collections.ArraysKt
 *  kotlin.collections.CollectionsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlin.time.DurationKt
 *  kotlin.time.DurationUnit
 *  kotlinx.coroutines.flow.StateFlow
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.VisibleForTesting
 */
package com.android.studio.ml.completion;

import com.android.studio.ml.ActiveOnboardingProvider;
import com.android.studio.ml.CompletionEvent;
import com.android.studio.ml.CompletionModel;
import com.android.studio.ml.SmlCodeCompletionRequest;
import com.android.studio.ml.bot.configuration.StudioBotAppSettings;
import com.android.studio.ml.bot.configuration.StudioBotAppSettingsKt;
import com.android.studio.ml.bot.features.FeatureCategory;
import com.android.studio.ml.bot.features.ModelManagerV1;
import com.android.studio.ml.bot.ui.onboarding.OnboardingState;
import com.android.studio.ml.deprecation.GeminiServiceDeprecation;
import com.android.studio.ml.templates.RulesPromptsProvider;
import com.android.tools.idea.studiobot.MimeType;
import com.android.tools.idea.studiobot.StudioBot;
import com.android.tools.idea.studiobot.mimetype.MimeTypeUtilsKt;
import com.google.studiobot.agentsdk.permissions.AiExcludeService;
import com.intellij.codeInsight.inline.completion.InlineCompletionProviderID;
import com.intellij.codeInsight.inline.completion.InlineCompletionRequest;
import com.intellij.codeWithMe.ClientId;
import com.intellij.openapi.application.ActionsKt;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.components.ComponentManager;
import com.intellij.openapi.components.ServicesKt;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.fileEditor.impl.EditorHistoryManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.TextRange;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.openapi.vfs.VirtualFileUtil;
import com.intellij.psi.PsiElement;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Set;
import kotlin.Metadata;
import kotlin.collections.ArraysKt;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlin.time.DurationKt;
import kotlin.time.DurationUnit;
import kotlinx.coroutines.flow.StateFlow;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.VisibleForTesting;

/*
 * Illegal identifiers - consider using --renameillegalidents true
 */
@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000^\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0010\u000b\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0000\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\u001a\f\u0010\u000b\u001a\u00020\f*\u00020\rH\u0002\u001a\u0012\u0010\u000e\u001a\b\u0012\u0004\u0012\u00020\u00100\u000f*\u00020\rH\u0002\u001a\u0012\u0010\u0011\u001a\b\u0012\u0004\u0012\u00020\u00120\u000f*\u00020\rH\u0002\u001a(\u0010\u0013\u001a\u0004\u0018\u00010\u0014*\u00020\r2\u0006\u0010\u0015\u001a\u00020\f2\u0006\u0010\u0016\u001a\u00020\u00172\b\u0010\u0018\u001a\u0004\u0018\u00010\u0019H\u0002\u001a%\u0010\u001a\u001a\u00020\f2\u0006\u0010\u001b\u001a\u00020\u001c2\u0006\u0010\u001d\u001a\u00020\u001e2\u0006\u0010\u001f\u001a\u00020 \u00a2\u0006\u0004\b!\u0010\"\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u0010\u0010\u0002\u001a\u00020\u00018\u0006X\u0087T\u00a2\u0006\u0002\n\u0000\"\u0010\u0010\u0003\u001a\u00020\u0004X\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010\u0005\"\u0018\u0010\u0006\u001a\u00020\u00078\u0006X\u0087\u0004\u00a2\u0006\n\n\u0002\u0010\n\u001a\u0004\b\b\u0010\t\u00a8\u0006#"}, d2={"MAX_RELATED_FILES", "", "MAX_RELATED_FILE_CHARS", "DEFERRED_SUGGESTION_EXPIRATION", "Lkotlin/time/Duration;", "J", "SML_INLINE_COMPLETION_PROVIDER_ID", "Lcom/intellij/codeInsight/inline/completion/InlineCompletionProviderID;", "getSML_INLINE_COMPLETION_PROVIDER_ID", "()Ljava/lang/String;", "Ljava/lang/String;", "isOnBlankLine", "", "Lcom/intellij/codeInsight/inline/completion/InlineCompletionRequest;", "getRules", "", "", "getRelatedFileContext", "Lcom/android/studio/ml/SmlCodeCompletionRequest$RelatedFile;", "createSmlCompletionRequest", "Lcom/android/studio/ml/SmlCodeCompletionRequest;", "includeRelatedFiles", "trigger", "Lcom/android/studio/ml/CompletionEvent$Trigger;", "completionRequestMetadata", "", "isCompletionEnabled", "mimeType", "Lcom/android/tools/idea/studiobot/MimeType;", "project", "Lcom/intellij/openapi/project/Project;", "modelManager", "Lcom/android/studio/ml/bot/features/ModelManagerV1;", "isCompletionEnabled-KNTSmik", "(Ljava/lang/String;Lcom/intellij/openapi/project/Project;Lcom/android/studio/ml/bot/features/ModelManagerV1;)Z", "aiplugin.core.aicore"})
@SourceDebugExtension(value={"SMAP\nSmlInlineCompletionProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 SmlInlineCompletionProvider.kt\ncom/android/studio/ml/completion/SmlInlineCompletionProviderKt\n+ 2 service.kt\ncom/intellij/openapi/components/ServiceKt\n+ 3 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 4 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n+ 5 services.kt\ncom/intellij/openapi/components/ServicesKt\n+ 6 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,429:1\n42#2,3:430\n832#3:433\n862#3,2:434\n832#3:436\n862#3,2:437\n23#4:439\n30#5,2:440\n1#6:442\n*S KotlinDebug\n*F\n+ 1 SmlInlineCompletionProvider.kt\ncom/android/studio/ml/completion/SmlInlineCompletionProviderKt\n*L\n324#1:430,3\n329#1:433\n329#1:434,2\n330#1:436\n330#1:437,2\n362#1:439\n383#1:440,2\n*E\n"})
public final class SmlInlineCompletionProviderKt {
    private static final int MAX_RELATED_FILES = 10;
    @VisibleForTesting
    public static final int MAX_RELATED_FILE_CHARS = 50000;
    private static final long DEFERRED_SUGGESTION_EXPIRATION = DurationKt.toDuration((int)1, (DurationUnit)DurationUnit.SECONDS);
    @VisibleForTesting
    @NotNull
    private static final String SML_INLINE_COMPLETION_PROVIDER_ID = InlineCompletionProviderID.constructor-impl((String)"SmlInlineCompletionProvider");

    @NotNull
    public static final String getSML_INLINE_COMPLETION_PROVIDER_ID() {
        return SML_INLINE_COMPLETION_PROVIDER_ID;
    }

    private static final boolean isOnBlankLine(InlineCompletionRequest $this$isOnBlankLine) {
        int lineNumber = $this$isOnBlankLine.getDocument().getLineNumber($this$isOnBlankLine.getEndOffset());
        int lineStartOffset = $this$isOnBlankLine.getDocument().getLineStartOffset(lineNumber);
        int lineEndOffset = $this$isOnBlankLine.getDocument().getLineEndOffset(lineNumber);
        String string = $this$isOnBlankLine.getDocument().getText(new TextRange(lineStartOffset, lineEndOffset));
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getText(...)");
        String lineText = string;
        return StringsKt.isBlank((CharSequence)lineText);
    }

    private static final List<String> getRules(InlineCompletionRequest $this$getRules) {
        RulesPromptsProvider rulesPromptsProvider = new RulesPromptsProvider(null, 1, null);
        Project project2 = $this$getRules.getFile().getProject();
        Intrinsics.checkNotNullExpressionValue((Object)project2, (String)"getProject(...)");
        return rulesPromptsProvider.getRuleTexts(project2);
    }

    private static final List<SmlCodeCompletionRequest.RelatedFile> getRelatedFileContext(InlineCompletionRequest $this$getRelatedFileContext) {
        List list;
        VirtualFile it;
        Iterable $this$filterNotTo$iv$iv;
        Iterable $this$filterNot$iv;
        Project project2 = $this$getRelatedFileContext.getFile().getProject();
        Intrinsics.checkNotNullExpressionValue((Object)project2, (String)"getProject(...)");
        Project project3 = project2;
        boolean $i$f$service = false;
        Object serviceClass$iv = StudioBot.class;
        Object object = ApplicationManager.getApplication().getService(serviceClass$iv);
        if (object == null) {
            throw new RuntimeException("Cannot find service " + ((Class)serviceClass$iv).getName() + " (classloader=" + ((Class)serviceClass$iv).getClassLoader() + ", client=" + ClientId.Companion.getCurrentOrNull() + ')');
        }
        AiExcludeService aiExcludeService = ((StudioBot)object).aiExcludeService(project3);
        serviceClass$iv = CollectionsKt.asReversed((List)EditorHistoryManager.Companion.getInstance(project3).getFileList());
        boolean $i$f$filterNot = false;
        void var6_8 = $this$filterNot$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterNotTo = false;
        for (Object element$iv$iv : $this$filterNotTo$iv$iv) {
            it = (VirtualFile)element$iv$iv;
            boolean bl = false;
            if (Intrinsics.areEqual((Object)it, (Object)$this$getRelatedFileContext.getFile().getVirtualFile()) || aiExcludeService.isFileExcluded(it)) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        $this$filterNot$iv = (List)destination$iv$iv;
        $i$f$filterNot = false;
        $this$filterNotTo$iv$iv = $this$filterNot$iv;
        destination$iv$iv = new ArrayList();
        $i$f$filterNotTo = false;
        for (Object element$iv$iv : $this$filterNotTo$iv$iv) {
            it = (VirtualFile)element$iv$iv;
            boolean bl = false;
            if (it.getFileType().isBinary()) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        List recentOpenedFiles = CollectionsKt.take((Iterable)((List)destination$iv$iv), (int)10);
        VirtualFile[] virtualFileArray = FileEditorManager.getInstance((Project)project3).getOpenFiles();
        Intrinsics.checkNotNullExpressionValue((Object)virtualFileArray, (String)"getOpenFiles(...)");
        Set openFiles = ArraysKt.toSet((Object[])virtualFileArray);
        List $this$getRelatedFileContext_u24lambda_u242 = list = CollectionsKt.createListBuilder();
        boolean bl = false;
        int remainingChars = 50000;
        for (VirtualFile file2 : recentOpenedFiles) {
            String docContent = (String)ActionsKt.runReadAction(() -> SmlInlineCompletionProviderKt.getRelatedFileContext$lambda$2$0(file2));
            String string = docContent;
            if (string == null) {
                string = VirtualFileUtil.readText((VirtualFile)file2);
            }
            String content2 = string;
            String truncatedContent = StringsKt.take((String)content2, (int)remainingChars);
            SmlCodeCompletionRequest.RelatedFileReason reason = openFiles.contains(file2) ? SmlCodeCompletionRequest.RelatedFileReason.CurrentlyOpen : SmlCodeCompletionRequest.RelatedFileReason.RecentlyOpened;
            String string2 = file2.getPath();
            Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"getPath(...)");
            $this$getRelatedFileContext_u24lambda_u242.add(new SmlCodeCompletionRequest.RelatedFile(string2, truncatedContent, reason));
            if ((remainingChars -= truncatedContent.length()) != 0) continue;
            break;
        }
        return CollectionsKt.build((List)list);
    }

    private static final SmlCodeCompletionRequest createSmlCompletionRequest(InlineCompletionRequest $this$createSmlCompletionRequest, boolean includeRelatedFiles, CompletionEvent.Trigger trigger, Object completionRequestMetadata) {
        String mimeType2 = MimeTypeUtilsKt.forPsiElement(MimeType.Companion, (PsiElement)$this$createSmlCompletionRequest.getFile());
        if (mimeType2 == null) {
            InlineCompletionRequest $this$thisLogger$iv = $this$createSmlCompletionRequest;
            boolean $i$f$thisLogger = false;
            Logger logger = Logger.getInstance(InlineCompletionRequest.class);
            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
            logger.error("Execution should never reach this point for an unsupported language.");
            return null;
        }
        CharSequence charSequence = $this$createSmlCompletionRequest.getDocument().getCharsSequence();
        Intrinsics.checkNotNullExpressionValue((Object)charSequence, (String)"getCharsSequence(...)");
        CharSequence content2 = charSequence;
        String string = ((Object)StringsKt.take((CharSequence)content2, (int)$this$createSmlCompletionRequest.getEndOffset())).toString();
        String string2 = ((Object)StringsKt.drop((CharSequence)content2, (int)$this$createSmlCompletionRequest.getEndOffset())).toString();
        Object object = $this$createSmlCompletionRequest.getFile().getVirtualFile();
        if (object == null || (object = object.getPath()) == null) {
            String string3 = $this$createSmlCompletionRequest.getFile().getName();
            object = string3;
            Intrinsics.checkNotNullExpressionValue((Object)string3, (String)"getName(...)");
        }
        return new SmlCodeCompletionRequest(string, string2, (String)object, mimeType2, SmlInlineCompletionProviderKt.isOnBlankLine($this$createSmlCompletionRequest), includeRelatedFiles ? SmlInlineCompletionProviderKt.getRelatedFileContext($this$createSmlCompletionRequest) : CollectionsKt.emptyList(), SmlInlineCompletionProviderKt.getRules($this$createSmlCompletionRequest), trigger, completionRequestMetadata, null);
    }

    public static final boolean isCompletionEnabled-KNTSmik(@NotNull String mimeType2, @NotNull Project project2, @NotNull ModelManagerV1 modelManager) {
        OnboardingState.State onboardingState2;
        Intrinsics.checkNotNullParameter((Object)mimeType2, (String)"mimeType");
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)modelManager, (String)"modelManager");
        if (!GeminiServiceDeprecation.checkWithinSlo-8Mi8wO0$default(GeminiServiceDeprecation.Companion.getInstance(), true, 0L, false, 6, null)) {
            return false;
        }
        ComponentManager $this$service$iv = (ComponentManager)project2;
        boolean $i$f$service = false;
        Class<ActiveOnboardingProvider> serviceClass$iv = ActiveOnboardingProvider.class;
        Object object = $this$service$iv.getService(serviceClass$iv);
        if (object == null) {
            throw ServicesKt.serviceNotFoundError((ComponentManager)$this$service$iv, serviceClass$iv);
        }
        StateFlow<OnboardingState.State> stateFlow = (StateFlow<OnboardingState.State>)((ActiveOnboardingProvider)object).getOnboardingState().getValue();
        OnboardingState.State state2 = stateFlow != null && (stateFlow = stateFlow.getCurrentState()) != null ? (OnboardingState.State)((Object)stateFlow.getValue()) : (onboardingState2 = null);
        if (onboardingState2 != OnboardingState.State.ONBOARDED) {
            return false;
        }
        StudioBotAppSettings $this$isCompletionEnabled_KNTSmik_u24lambda_u240 = StudioBotAppSettings.Companion.getInstance();
        boolean bl = false;
        boolean requiredSettings = StudioBotAppSettingsKt.isContextSharingEnabled$default($this$isCompletionEnabled_KNTSmik_u24lambda_u240, project2, null, null, null, false, 30, null) && ((Boolean)$this$isCompletionEnabled_KNTSmik_u24lambda_u240.isCodeCompletionEnabled().getValue()).booleanValue();
        if (!requiredSettings) {
            return false;
        }
        CompletionModel completionModel = (CompletionModel)modelManager.getModel(FeatureCategory.CodeCompletion.INSTANCE).getValue();
        if (completionModel == null) {
            return false;
        }
        CompletionModel completionModel2 = completionModel;
        return completionModel2.isSupportedLanguage-qru2Y28(mimeType2);
    }

    private static final String getRelatedFileContext$lambda$2$0(VirtualFile $file) {
        Document document = FileDocumentManager.getInstance().getDocument($file);
        return document != null ? document.getText() : null;
    }

    public static final /* synthetic */ SmlCodeCompletionRequest access$createSmlCompletionRequest(InlineCompletionRequest $receiver, boolean includeRelatedFiles, CompletionEvent.Trigger trigger, Object completionRequestMetadata) {
        return SmlInlineCompletionProviderKt.createSmlCompletionRequest($receiver, includeRelatedFiles, trigger, completionRequestMetadata);
    }

    public static final /* synthetic */ long access$getDEFERRED_SUGGESTION_EXPIRATION$p() {
        return DEFERRED_SUGGESTION_EXPIRATION;
    }
}

