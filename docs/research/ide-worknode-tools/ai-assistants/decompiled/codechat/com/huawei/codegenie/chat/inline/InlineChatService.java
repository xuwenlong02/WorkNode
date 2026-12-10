/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.deveco.trace.InlineChatApplyRateDetail
 *  com.huawei.codegenie.common.deveco.trace.InlineChatRequestDetail
 *  com.huawei.codegenie.common.deveco.trace.LanguageType
 *  com.huawei.codegenie.common.deveco.trace.ModifiedFile
 *  com.huawei.codegenie.common.deveco.trace.TraceUtils
 *  com.huawei.codegenie.common.model.TextDetail
 *  com.intellij.openapi.actionSystem.ActionManager
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.fileEditor.FileEditorManagerListener
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.TextRange
 *  com.intellij.openapi.vfs.VirtualFile
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NonNls
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.inline;

import com.huawei.codegenie.chat.inline.InlineChatHtml;
import com.huawei.codegenie.chat.inline.InlineChatUtil;
import com.huawei.codegenie.chat.inline.InlineEditCrossHandler;
import com.huawei.codegenie.chat.inline.diff.DiffInfo;
import com.huawei.codegenie.chat.util.ActionUtil;
import com.huawei.codegenie.common.deveco.trace.InlineChatApplyRateDetail;
import com.huawei.codegenie.common.deveco.trace.InlineChatRequestDetail;
import com.huawei.codegenie.common.deveco.trace.LanguageType;
import com.huawei.codegenie.common.deveco.trace.ModifiedFile;
import com.huawei.codegenie.common.deveco.trace.TraceUtils;
import com.huawei.codegenie.common.model.TextDetail;
import com.intellij.openapi.actionSystem.ActionManager;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.fileEditor.FileEditorManagerListener;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.TextRange;
import com.intellij.openapi.vfs.VirtualFile;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicReference;
import java.util.function.Supplier;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NonNls;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class InlineChatService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(InlineChatService.class);
    private String lastInput;
    private String lastAnswerId;
    private InlineChatRequestDetail lastTraceDetail;
    private VirtualFile lastChatOwnerFile;
    private String lastTextToInsert;
    private TextDetail initialText = null;
    private ArrayList<DiffInfo> initialDiffs = new ArrayList();
    private ArrayList<DiffInfo> currentDiffs = new ArrayList();
    private Project project;
    private ArrayList<DiffInfo> lastAcceptedDiffs = new ArrayList();
    private ArrayList<DiffInfo> lastDeclinedDiffs = new ArrayList();
    private boolean isInitialDiff = true;
    private boolean isReplacing = false;
    private String lastWebStatus = "input";
    private int originalOffset;
    private Map<String, Integer> lineNumberToWidth = new HashMap<String, Integer>();
    private AtomicReference<Supplier<Boolean>> shownRef = new AtomicReference();
    private AtomicReference<Supplier<Boolean>> isFocusRef = new AtomicReference();
    private AtomicReference<Supplier<Boolean>> hasPanelRef = new AtomicReference();

    /*
     * Issues handling annotations - annotations may be inaccurate
     */
    public InlineChatService(Project project) {
        this.project = project;
        project.getMessageBus().connect().subscribe(FileEditorManagerListener.FILE_EDITOR_MANAGER, (Object)new FileEditorManagerListener(){

            public void fileOpened(@NotNull FileEditorManager source, @NotNull VirtualFile file) {
                if (source == null) {
                    1.$$$reportNull$$$0(0);
                }
                if (file == null) {
                    1.$$$reportNull$$$0(1);
                }
                if (InlineChatService.this.getLastChatOwnerFile() != null && file.equals(InlineChatService.this.getLastChatOwnerFile())) {
                    ActionUtil.executeInlineChatAction("codegenie.chat.inline.edit");
                }
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                Object[] objectArray;
                Object[] objectArray2 = new Object[3];
                switch (n) {
                    default: {
                        objectArray = objectArray2;
                        objectArray2[0] = "source";
                        break;
                    }
                    case 1: {
                        objectArray = objectArray2;
                        objectArray2[0] = "file";
                        break;
                    }
                }
                objectArray[1] = "com/huawei/codegenie/chat/inline/InlineChatService$1";
                objectArray[2] = "fileOpened";
                throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
            }
        });
        if (!InlineChatUtil.isEnabled(project)) {
            @NonNls List actionIdList = ActionManager.getInstance().getActionIdList("code.chat.inline");
            actionIdList.forEach(id -> ActionManager.getInstance().unregisterAction(id));
        }
    }

    public boolean isInlineChatFocused() {
        return Optional.ofNullable(this.isFocusRef.get()).map(Supplier::get).orElse(false);
    }

    public static InlineChatService getInstance(Project project) {
        return (InlineChatService)project.getService(InlineChatService.class);
    }

    public boolean isInlineChatShown() {
        return Optional.ofNullable(this.shownRef.get()).map(Supplier::get).orElse(false);
    }

    public void setShownRef(Supplier<Boolean> supplier) {
        this.shownRef.set(supplier);
    }

    public void setInlineChatFocusedRef(Supplier<Boolean> supplier) {
        this.isFocusRef.set(supplier);
    }

    public void setInlineChatExistRef(Supplier<Boolean> supplier) {
        this.hasPanelRef.set(supplier);
    }

    public boolean isInlineChatExist() {
        return Optional.ofNullable(this.hasPanelRef.get()).map(Supplier::get).orElse(false);
    }

    public void setInlineChatFocus() {
        this.setInlineChatFocus(true);
    }

    public void setInlineChatFocus(boolean inlineChatFocus) {
        InlineEditCrossHandler.setInlineChatFocus(this.project, inlineChatFocus);
    }

    public void recordUserBehavior(boolean insertInitialText, String language, Project project) {
        if (this.lastTextToInsert == null) {
            return;
        }
        int totalLines = DiffInfo.calcDiffLines(this.initialDiffs).size();
        int acceptLines = insertInitialText ? DiffInfo.calcDiffLines(this.lastAcceptedDiffs).size() : DiffInfo.calcDiffLines(this.lastAcceptedDiffs).size() + DiffInfo.calcDiffLines(this.currentDiffs).size();
        String interactionId = this.lastAnswerId;
        if (StringUtils.isEmpty((CharSequence)this.lastAnswerId)) {
            interactionId = UUID.randomUUID().toString().replaceAll("-", "");
        }
        InlineChatApplyRateDetail traceDetail = InlineChatApplyRateDetail.builder().interactionId(interactionId).languageType(LanguageType.getValueByKey((String)language)).outputLines((long)totalLines).acceptLines((long)acceptLines).acceptAnswer(this.getAcceptAnswer()).build();
        if (this.lastChatOwnerFile != null) {
            ArrayList<ModifiedFile> modifiedFileList = new ArrayList<ModifiedFile>();
            ModifiedFile modifiedFile = ModifiedFile.builder().fileName(TraceUtils.getHashPath((String)this.lastChatOwnerFile.getPath())).changeLines(acceptLines).build();
            modifiedFileList.add(modifiedFile);
            traceDetail.setModifiedFileList(modifiedFileList);
        }
        TraceUtils.traceAiInlineChatApplyRate((Project)project, (InlineChatApplyRateDetail)traceDetail);
    }

    private String getAcceptAnswer() {
        StringBuilder answer = new StringBuilder();
        for (DiffInfo acceptDiff : this.lastAcceptedDiffs) {
            answer.append(acceptDiff.getLine());
        }
        return answer.toString();
    }

    public void clearDiffCache() {
        this.setInitialDiff(true);
        this.getInitialDiffs().clear();
        this.getCurrentDiffs().clear();
        this.getLastAcceptedDiffs().clear();
        this.getLastDeclinedDiffs().clear();
    }

    public void setCurrentDiffs(List<DiffInfo> diffInfos) {
        this.currentDiffs.clear();
        this.currentDiffs.addAll(diffInfos);
    }

    public void setInitialDiffs(List<DiffInfo> diffInfos) {
        this.initialDiffs.clear();
        this.initialDiffs.addAll(diffInfos);
    }

    public void traceInlineChatRequest(Project myProject) {
        if (this.lastTraceDetail != null) {
            this.lastTraceDetail.setCodeLines((long)DiffInfo.calcDiffLines(this.initialDiffs).size());
            TraceUtils.traceAiInlineChatRequest((Project)myProject, (boolean)true, null, (InlineChatRequestDetail)this.lastTraceDetail);
            this.lastTraceDetail = null;
        }
    }

    public void recordInitialCodeBlockWidths(Editor editor) {
        this.lineNumberToWidth.clear();
        Document document = editor.getDocument();
        VirtualFile virtualFile = FileDocumentManager.getInstance().getFile(document);
        if (virtualFile == null) {
            log.error("record initial code block widths fail: virtualFile is null");
            return;
        }
        TextRange selection = InlineChatHtml.getInlineSelection(editor, null).orElse(TextRange.EMPTY_RANGE);
        int selectionStart = selection.getStartOffset();
        int selectionEnd = selection.getEndOffset();
        int startLine = document.getLineNumber(selectionStart);
        int endLine = document.getLineNumber(selectionEnd);
        for (int line = startLine; line <= endLine; ++line) {
            int startOffset = document.getLineStartOffset(line);
            int endOffset = document.getLineEndOffset(line);
            String lineText = document.getText(new TextRange(startOffset, endOffset));
            int lineWidth = InlineChatUtil.getLineWidth(null, editor, line);
            this.lineNumberToWidth.put(lineText, lineWidth);
        }
    }

    @Generated
    public String getLastInput() {
        return this.lastInput;
    }

    @Generated
    public String getLastAnswerId() {
        return this.lastAnswerId;
    }

    @Generated
    public InlineChatRequestDetail getLastTraceDetail() {
        return this.lastTraceDetail;
    }

    @Generated
    public VirtualFile getLastChatOwnerFile() {
        return this.lastChatOwnerFile;
    }

    @Generated
    public String getLastTextToInsert() {
        return this.lastTextToInsert;
    }

    @Generated
    public TextDetail getInitialText() {
        return this.initialText;
    }

    @Generated
    public ArrayList<DiffInfo> getInitialDiffs() {
        return this.initialDiffs;
    }

    @Generated
    public ArrayList<DiffInfo> getCurrentDiffs() {
        return this.currentDiffs;
    }

    @Generated
    public Project getProject() {
        return this.project;
    }

    @Generated
    public ArrayList<DiffInfo> getLastAcceptedDiffs() {
        return this.lastAcceptedDiffs;
    }

    @Generated
    public ArrayList<DiffInfo> getLastDeclinedDiffs() {
        return this.lastDeclinedDiffs;
    }

    @Generated
    public boolean isInitialDiff() {
        return this.isInitialDiff;
    }

    @Generated
    public boolean isReplacing() {
        return this.isReplacing;
    }

    @Generated
    public String getLastWebStatus() {
        return this.lastWebStatus;
    }

    @Generated
    public int getOriginalOffset() {
        return this.originalOffset;
    }

    @Generated
    public Map<String, Integer> getLineNumberToWidth() {
        return this.lineNumberToWidth;
    }

    @Generated
    public AtomicReference<Supplier<Boolean>> getShownRef() {
        return this.shownRef;
    }

    @Generated
    public AtomicReference<Supplier<Boolean>> getIsFocusRef() {
        return this.isFocusRef;
    }

    @Generated
    public AtomicReference<Supplier<Boolean>> getHasPanelRef() {
        return this.hasPanelRef;
    }

    @Generated
    public void setLastInput(String lastInput) {
        this.lastInput = lastInput;
    }

    @Generated
    public void setLastAnswerId(String lastAnswerId) {
        this.lastAnswerId = lastAnswerId;
    }

    @Generated
    public void setLastTraceDetail(InlineChatRequestDetail lastTraceDetail) {
        this.lastTraceDetail = lastTraceDetail;
    }

    @Generated
    public void setLastChatOwnerFile(VirtualFile lastChatOwnerFile) {
        this.lastChatOwnerFile = lastChatOwnerFile;
    }

    @Generated
    public void setLastTextToInsert(String lastTextToInsert) {
        this.lastTextToInsert = lastTextToInsert;
    }

    @Generated
    public void setInitialText(TextDetail initialText) {
        this.initialText = initialText;
    }

    @Generated
    public void setProject(Project project) {
        this.project = project;
    }

    @Generated
    public void setLastAcceptedDiffs(ArrayList<DiffInfo> lastAcceptedDiffs) {
        this.lastAcceptedDiffs = lastAcceptedDiffs;
    }

    @Generated
    public void setLastDeclinedDiffs(ArrayList<DiffInfo> lastDeclinedDiffs) {
        this.lastDeclinedDiffs = lastDeclinedDiffs;
    }

    @Generated
    public void setInitialDiff(boolean isInitialDiff) {
        this.isInitialDiff = isInitialDiff;
    }

    @Generated
    public void setReplacing(boolean isReplacing) {
        this.isReplacing = isReplacing;
    }

    @Generated
    public void setLastWebStatus(String lastWebStatus) {
        this.lastWebStatus = lastWebStatus;
    }

    @Generated
    public void setOriginalOffset(int originalOffset) {
        this.originalOffset = originalOffset;
    }

    @Generated
    public void setLineNumberToWidth(Map<String, Integer> lineNumberToWidth) {
        this.lineNumberToWidth = lineNumberToWidth;
    }

    @Generated
    public void setIsFocusRef(AtomicReference<Supplier<Boolean>> isFocusRef) {
        this.isFocusRef = isFocusRef;
    }

    @Generated
    public void setHasPanelRef(AtomicReference<Supplier<Boolean>> hasPanelRef) {
        this.hasPanelRef = hasPanelRef;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof InlineChatService)) {
            return false;
        }
        InlineChatService other = (InlineChatService)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.isInitialDiff() != other.isInitialDiff()) {
            return false;
        }
        if (this.isReplacing() != other.isReplacing()) {
            return false;
        }
        if (this.getOriginalOffset() != other.getOriginalOffset()) {
            return false;
        }
        String this$lastInput = this.getLastInput();
        String other$lastInput = other.getLastInput();
        if (this$lastInput == null ? other$lastInput != null : !this$lastInput.equals(other$lastInput)) {
            return false;
        }
        String this$lastAnswerId = this.getLastAnswerId();
        String other$lastAnswerId = other.getLastAnswerId();
        if (this$lastAnswerId == null ? other$lastAnswerId != null : !this$lastAnswerId.equals(other$lastAnswerId)) {
            return false;
        }
        InlineChatRequestDetail this$lastTraceDetail = this.getLastTraceDetail();
        InlineChatRequestDetail other$lastTraceDetail = other.getLastTraceDetail();
        if (this$lastTraceDetail == null ? other$lastTraceDetail != null : !this$lastTraceDetail.equals(other$lastTraceDetail)) {
            return false;
        }
        VirtualFile this$lastChatOwnerFile = this.getLastChatOwnerFile();
        VirtualFile other$lastChatOwnerFile = other.getLastChatOwnerFile();
        if (this$lastChatOwnerFile == null ? other$lastChatOwnerFile != null : !this$lastChatOwnerFile.equals(other$lastChatOwnerFile)) {
            return false;
        }
        String this$lastTextToInsert = this.getLastTextToInsert();
        String other$lastTextToInsert = other.getLastTextToInsert();
        if (this$lastTextToInsert == null ? other$lastTextToInsert != null : !this$lastTextToInsert.equals(other$lastTextToInsert)) {
            return false;
        }
        TextDetail this$initialText = this.getInitialText();
        TextDetail other$initialText = other.getInitialText();
        if (this$initialText == null ? other$initialText != null : !this$initialText.equals(other$initialText)) {
            return false;
        }
        ArrayList<DiffInfo> this$initialDiffs = this.getInitialDiffs();
        ArrayList<DiffInfo> other$initialDiffs = other.getInitialDiffs();
        if (this$initialDiffs == null ? other$initialDiffs != null : !((Object)this$initialDiffs).equals(other$initialDiffs)) {
            return false;
        }
        ArrayList<DiffInfo> this$currentDiffs = this.getCurrentDiffs();
        ArrayList<DiffInfo> other$currentDiffs = other.getCurrentDiffs();
        if (this$currentDiffs == null ? other$currentDiffs != null : !((Object)this$currentDiffs).equals(other$currentDiffs)) {
            return false;
        }
        Project this$project = this.getProject();
        Project other$project = other.getProject();
        if (this$project == null ? other$project != null : !this$project.equals(other$project)) {
            return false;
        }
        ArrayList<DiffInfo> this$lastAcceptedDiffs = this.getLastAcceptedDiffs();
        ArrayList<DiffInfo> other$lastAcceptedDiffs = other.getLastAcceptedDiffs();
        if (this$lastAcceptedDiffs == null ? other$lastAcceptedDiffs != null : !((Object)this$lastAcceptedDiffs).equals(other$lastAcceptedDiffs)) {
            return false;
        }
        ArrayList<DiffInfo> this$lastDeclinedDiffs = this.getLastDeclinedDiffs();
        ArrayList<DiffInfo> other$lastDeclinedDiffs = other.getLastDeclinedDiffs();
        if (this$lastDeclinedDiffs == null ? other$lastDeclinedDiffs != null : !((Object)this$lastDeclinedDiffs).equals(other$lastDeclinedDiffs)) {
            return false;
        }
        String this$lastWebStatus = this.getLastWebStatus();
        String other$lastWebStatus = other.getLastWebStatus();
        if (this$lastWebStatus == null ? other$lastWebStatus != null : !this$lastWebStatus.equals(other$lastWebStatus)) {
            return false;
        }
        Map<String, Integer> this$lineNumberToWidth = this.getLineNumberToWidth();
        Map<String, Integer> other$lineNumberToWidth = other.getLineNumberToWidth();
        if (this$lineNumberToWidth == null ? other$lineNumberToWidth != null : !((Object)this$lineNumberToWidth).equals(other$lineNumberToWidth)) {
            return false;
        }
        AtomicReference<Supplier<Boolean>> this$shownRef = this.getShownRef();
        AtomicReference<Supplier<Boolean>> other$shownRef = other.getShownRef();
        if (this$shownRef == null ? other$shownRef != null : !this$shownRef.equals(other$shownRef)) {
            return false;
        }
        AtomicReference<Supplier<Boolean>> this$isFocusRef = this.getIsFocusRef();
        AtomicReference<Supplier<Boolean>> other$isFocusRef = other.getIsFocusRef();
        if (this$isFocusRef == null ? other$isFocusRef != null : !this$isFocusRef.equals(other$isFocusRef)) {
            return false;
        }
        AtomicReference<Supplier<Boolean>> this$hasPanelRef = this.getHasPanelRef();
        AtomicReference<Supplier<Boolean>> other$hasPanelRef = other.getHasPanelRef();
        return !(this$hasPanelRef == null ? other$hasPanelRef != null : !this$hasPanelRef.equals(other$hasPanelRef));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof InlineChatService;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        result = result * 59 + (this.isInitialDiff() ? 79 : 97);
        result = result * 59 + (this.isReplacing() ? 79 : 97);
        result = result * 59 + this.getOriginalOffset();
        String $lastInput = this.getLastInput();
        result = result * 59 + ($lastInput == null ? 43 : $lastInput.hashCode());
        String $lastAnswerId = this.getLastAnswerId();
        result = result * 59 + ($lastAnswerId == null ? 43 : $lastAnswerId.hashCode());
        InlineChatRequestDetail $lastTraceDetail = this.getLastTraceDetail();
        result = result * 59 + ($lastTraceDetail == null ? 43 : $lastTraceDetail.hashCode());
        VirtualFile $lastChatOwnerFile = this.getLastChatOwnerFile();
        result = result * 59 + ($lastChatOwnerFile == null ? 43 : $lastChatOwnerFile.hashCode());
        String $lastTextToInsert = this.getLastTextToInsert();
        result = result * 59 + ($lastTextToInsert == null ? 43 : $lastTextToInsert.hashCode());
        TextDetail $initialText = this.getInitialText();
        result = result * 59 + ($initialText == null ? 43 : $initialText.hashCode());
        ArrayList<DiffInfo> $initialDiffs = this.getInitialDiffs();
        result = result * 59 + ($initialDiffs == null ? 43 : ((Object)$initialDiffs).hashCode());
        ArrayList<DiffInfo> $currentDiffs = this.getCurrentDiffs();
        result = result * 59 + ($currentDiffs == null ? 43 : ((Object)$currentDiffs).hashCode());
        Project $project = this.getProject();
        result = result * 59 + ($project == null ? 43 : $project.hashCode());
        ArrayList<DiffInfo> $lastAcceptedDiffs = this.getLastAcceptedDiffs();
        result = result * 59 + ($lastAcceptedDiffs == null ? 43 : ((Object)$lastAcceptedDiffs).hashCode());
        ArrayList<DiffInfo> $lastDeclinedDiffs = this.getLastDeclinedDiffs();
        result = result * 59 + ($lastDeclinedDiffs == null ? 43 : ((Object)$lastDeclinedDiffs).hashCode());
        String $lastWebStatus = this.getLastWebStatus();
        result = result * 59 + ($lastWebStatus == null ? 43 : $lastWebStatus.hashCode());
        Map<String, Integer> $lineNumberToWidth = this.getLineNumberToWidth();
        result = result * 59 + ($lineNumberToWidth == null ? 43 : ((Object)$lineNumberToWidth).hashCode());
        AtomicReference<Supplier<Boolean>> $shownRef = this.getShownRef();
        result = result * 59 + ($shownRef == null ? 43 : $shownRef.hashCode());
        AtomicReference<Supplier<Boolean>> $isFocusRef = this.getIsFocusRef();
        result = result * 59 + ($isFocusRef == null ? 43 : $isFocusRef.hashCode());
        AtomicReference<Supplier<Boolean>> $hasPanelRef = this.getHasPanelRef();
        result = result * 59 + ($hasPanelRef == null ? 43 : $hasPanelRef.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "InlineChatService(lastInput=" + this.getLastInput() + ", lastAnswerId=" + this.getLastAnswerId() + ", lastTraceDetail=" + String.valueOf(this.getLastTraceDetail()) + ", lastChatOwnerFile=" + String.valueOf(this.getLastChatOwnerFile()) + ", lastTextToInsert=" + this.getLastTextToInsert() + ", initialText=" + String.valueOf(this.getInitialText()) + ", initialDiffs=" + String.valueOf(this.getInitialDiffs()) + ", currentDiffs=" + String.valueOf(this.getCurrentDiffs()) + ", project=" + String.valueOf(this.getProject()) + ", lastAcceptedDiffs=" + String.valueOf(this.getLastAcceptedDiffs()) + ", lastDeclinedDiffs=" + String.valueOf(this.getLastDeclinedDiffs()) + ", isInitialDiff=" + this.isInitialDiff() + ", isReplacing=" + this.isReplacing() + ", lastWebStatus=" + this.getLastWebStatus() + ", originalOffset=" + this.getOriginalOffset() + ", lineNumberToWidth=" + String.valueOf(this.getLineNumberToWidth()) + ", shownRef=" + String.valueOf(this.getShownRef()) + ", isFocusRef=" + String.valueOf(this.getIsFocusRef()) + ", hasPanelRef=" + String.valueOf(this.getHasPanelRef()) + ")";
    }
}

