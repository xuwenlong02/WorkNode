/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.intellij.application.options.CodeStyle
 *  com.intellij.diff.DiffContentFactory
 *  com.intellij.diff.DiffDialogHints
 *  com.intellij.diff.DiffManager
 *  com.intellij.diff.chains.DiffRequestChain
 *  com.intellij.diff.chains.SimpleDiffRequestChain
 *  com.intellij.diff.comparison.ComparisonManager
 *  com.intellij.diff.comparison.ComparisonPolicy
 *  com.intellij.diff.contents.DiffContent
 *  com.intellij.diff.contents.DocumentContent
 *  com.intellij.diff.contents.DocumentContentImpl
 *  com.intellij.diff.fragments.LineFragment
 *  com.intellij.diff.requests.DiffRequest
 *  com.intellij.diff.requests.SimpleDiffRequest
 *  com.intellij.diff.util.DiffUserDataKeysEx
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.command.WriteCommandAction
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.fileEditor.FileEditor
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.progress.DumbProgressIndicator
 *  com.intellij.openapi.progress.ProgressIndicator
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFile
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.tools.builtin.diff;

import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.intellij.application.options.CodeStyle;
import com.intellij.diff.DiffContentFactory;
import com.intellij.diff.DiffDialogHints;
import com.intellij.diff.DiffManager;
import com.intellij.diff.chains.DiffRequestChain;
import com.intellij.diff.chains.SimpleDiffRequestChain;
import com.intellij.diff.comparison.ComparisonManager;
import com.intellij.diff.comparison.ComparisonPolicy;
import com.intellij.diff.contents.DiffContent;
import com.intellij.diff.contents.DocumentContent;
import com.intellij.diff.contents.DocumentContentImpl;
import com.intellij.diff.fragments.LineFragment;
import com.intellij.diff.requests.DiffRequest;
import com.intellij.diff.requests.SimpleDiffRequest;
import com.intellij.diff.util.DiffUserDataKeysEx;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.command.WriteCommandAction;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.fileEditor.FileEditor;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.progress.DumbProgressIndicator;
import com.intellij.openapi.progress.ProgressIndicator;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFile;
import java.io.IOException;
import java.nio.file.Path;
import java.util.List;
import java.util.UUID;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class BuiltinDiffService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(BuiltinDiffService.class);
    public static final String LEFT_TITLE_ORIGINAL = "Original version";
    public static final String RIGHT_TITLE_CURRENT = "Current version";
    private boolean deleteFlag;
    private boolean modifyFlag;
    private final Project project;
    private final Path filePath;
    private String relativePath;
    private String newText;
    private VirtualFile virtualFile;
    private final boolean isWritableDiff;
    private final String oldText;
    private final String lineSeparator;
    private int addedLines;
    private int removedLines;
    private String id;
    private boolean finishFlag;
    private VirtualFile diffVirtualFile;
    private final boolean isNewFile;
    private boolean listenerAdd;

    public BuiltinDiffService(Project project, VirtualFile virtualFile, String newText, boolean isWritableDiff, String oldContent) {
        this.isNewFile = oldContent == null || oldContent.isEmpty();
        this.project = project;
        this.filePath = virtualFile.toNioPath();
        this.id = UUID.randomUUID().toString();
        this.virtualFile = virtualFile;
        try {
            this.relativePath = Path.of(project.getBasePath(), new String[0]).relativize(this.filePath).normalize().toString();
        }
        catch (IllegalArgumentException e) {
            this.relativePath = null;
        }
        String codeStyleSeparator = CodeStyle.getSettings((Project)project).LINE_SEPARATOR;
        if (StringUtil.isEmpty((String)codeStyleSeparator)) {
            codeStyleSeparator = "\n";
        }
        this.lineSeparator = codeStyleSeparator;
        this.newText = StringUtil.convertLineSeparators((String)newText);
        this.oldText = StringUtil.convertLineSeparators((String)(null == oldContent ? "" : oldContent));
        this.isWritableDiff = isWritableDiff;
        this.finishFlag = false;
        this.listenerAdd = false;
        this.freshDiffLines(this.newText);
    }

    public void freshDiffLines(String currentText) {
        int add = 0;
        int del = 0;
        List lineFragments = ComparisonManager.getInstance().compareLines((CharSequence)this.oldText, (CharSequence)(StringUtil.isEmpty((String)this.oldText) && !StringUtil.isEmpty((String)this.newText) ? currentText + this.lineSeparator : currentText), ComparisonPolicy.DEFAULT, (ProgressIndicator)DumbProgressIndicator.INSTANCE);
        for (LineFragment lineFragment : lineFragments) {
            del += Math.abs(lineFragment.getEndLine1() - lineFragment.getStartLine1());
            add += Math.abs(lineFragment.getEndLine2() - lineFragment.getStartLine2());
        }
        this.addedLines = Math.max(0, add);
        this.removedLines = Math.max(0, del);
    }

    public void clearCheck() {
        if (this.addedLines == 0 && this.removedLines == 0) {
            this.destroy();
        }
    }

    public void show() {
        DiffContentFactory factory = DiffContentFactory.getInstance();
        Object rightContent = this.isWritableDiff ? new DocumentContentImpl(this.project, FileDocumentManager.getInstance().getDocument(this.virtualFile), this.virtualFile.getFileType()) : factory.create(this.project, this.newText, this.virtualFile.getFileType());
        DocumentContent leftContent = factory.create(this.project, this.oldText, this.virtualFile.getFileType());
        ApplicationManager.getApplication().invokeLater(() -> this.lambda$show$0(leftContent, (DocumentContent)rightContent));
    }

    public void revert() {
        ApplicationManager.getApplication().invokeLater(() -> {
            if (this.isNewFile) {
                WriteCommandAction.runWriteCommandAction((Project)this.project, () -> {
                    try {
                        this.virtualFile.delete((Object)this);
                    }
                    catch (IOException e) {
                        throw new AIRuntimeException(String.format("Failed to delete file: %s, cause: %s", this.relativePath, e.getMessage()));
                    }
                });
            } else {
                WriteCommandAction.runWriteCommandAction((Project)this.project, () -> {
                    Document document = FileDocumentManager.getInstance().getDocument(this.virtualFile);
                    if (document == null) {
                        throw new AIRuntimeException(String.format("Failed to get document: %s", this.relativePath));
                    }
                    document.setText((CharSequence)this.oldText);
                    FileDocumentManager.getInstance().saveDocument(document);
                    LocalFileSystem.getInstance().refreshAndFindFileByPath(this.filePath.toString());
                });
            }
            this.destroy();
        });
    }

    public void destroy() {
        this.virtualFile = null;
        this.finishFlag = true;
        if (this.diffVirtualFile != null && this.diffVirtualFile.isValid()) {
            ApplicationManager.getApplication().invokeLater(() -> FileEditorManager.getInstance((Project)this.project).closeFile(this.diffVirtualFile));
        }
    }

    @Generated
    public boolean isDeleteFlag() {
        return this.deleteFlag;
    }

    @Generated
    public boolean isModifyFlag() {
        return this.modifyFlag;
    }

    @Generated
    public Path getFilePath() {
        return this.filePath;
    }

    @Generated
    public String getRelativePath() {
        return this.relativePath;
    }

    @Generated
    public void setNewText(String newText) {
        this.newText = newText;
    }

    @Generated
    public int getAddedLines() {
        return this.addedLines;
    }

    @Generated
    public int getRemovedLines() {
        return this.removedLines;
    }

    @Generated
    public String getId() {
        return this.id;
    }

    @Generated
    public boolean isFinishFlag() {
        return this.finishFlag;
    }

    @Generated
    public void setListenerAdd(boolean listenerAdd) {
        this.listenerAdd = listenerAdd;
    }

    @Generated
    public boolean isListenerAdd() {
        return this.listenerAdd;
    }

    private /* synthetic */ void lambda$show$0(DocumentContent leftContent, DocumentContent rightContent) {
        if (this.diffVirtualFile != null && this.diffVirtualFile.isValid()) {
            FileEditorManager.getInstance((Project)this.project).closeFile(this.diffVirtualFile);
        }
        SimpleDiffRequest diffRequest = new SimpleDiffRequest(this.virtualFile.getName(), (DiffContent)leftContent, (DiffContent)rightContent, LEFT_TITLE_ORIGINAL, RIGHT_TITLE_CURRENT);
        SimpleDiffRequestChain chain = new SimpleDiffRequestChain((DiffRequest)diffRequest);
        chain.putUserData(DiffUserDataKeysEx.LAST_REVISION_WITH_LOCAL, (Object)true);
        DiffManager.getInstance().showDiff(this.project, (DiffRequestChain)chain, DiffDialogHints.DEFAULT);
        FileEditor selectedEditor = FileEditorManager.getInstance((Project)this.project).getSelectedEditor();
        this.diffVirtualFile = selectedEditor.getFile();
    }
}

