/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.exception.AICheckedException
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.intellij.openapi.command.WriteCommandAction
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.VirtualFileManager
 *  dev.langchain4j.model.chat.request.json.JsonBooleanSchema
 *  dev.langchain4j.model.chat.request.json.JsonObjectSchema
 *  dev.langchain4j.model.chat.request.json.JsonStringSchema
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.tools.builtin.toolset;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.common.exception.AICheckedException;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.infrastructure.enums.BuiltInTool;
import com.huawei.codegenie.infrastructure.enums.BuiltInToolType;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEvent;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteRequest;
import com.huawei.codegenie.infrastructure.tools.builtin.ToolType;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltInToolInfo;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltinToolResponse;
import com.huawei.codegenie.infrastructure.tools.builtin.parameter.EditFileParameter;
import com.huawei.codegenie.infrastructure.tools.builtin.toolset.BaseModifyFileSystemTool;
import com.huawei.codegenie.infrastructure.utils.LocalFileUtil;
import com.intellij.openapi.command.WriteCommandAction;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.VirtualFileManager;
import dev.langchain4j.model.chat.request.json.JsonBooleanSchema;
import dev.langchain4j.model.chat.request.json.JsonObjectSchema;
import dev.langchain4j.model.chat.request.json.JsonStringSchema;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@ToolType(value=BuiltInToolType.FILE_SYSTEM)
public class EditFileTool
extends BaseModifyFileSystemTool {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(EditFileTool.class);

    @Override
    public BuiltinToolResponse execute(ToolExecuteRequest request) {
        EditFileParameter editFileParameter = (EditFileParameter)JsonUtil.parseObject((String)request.getParameters(), EditFileParameter.class);
        return this.editFile(editFileParameter.getFilePath(), editFileParameter.getOldString(), editFileParameter.getNewString(), editFileParameter.getReplaceAll());
    }

    @Override
    public String getResultType() {
        return "hisDiffList";
    }

    @Override
    public BuiltInToolInfo getDescription() {
        return BuiltInToolInfo.builder().toolName(BuiltInTool.BUILTIN_EDIT_FILE.getName()).description("Replaces text within a file. By default, replaces a single occurrence, but can replace multiple occurrences when 'expected_replacements' is specified. This tool requires providing significant context around the change to ensure precise targeting.Always use the 'builtin_read_file' tool to examine the file's current content before attempting a text replacement.").parameters(JsonObjectSchema.builder().addProperties(Map.of("file_path", JsonStringSchema.builder().description("The absolute path to the file to modify").build(), "old_string", JsonStringSchema.builder().description("The text to replace").build(), "new_string", JsonStringSchema.builder().description("The text to replace it with (must be different from oldString)").build(), "replace_all", JsonBooleanSchema.builder().description("Replace all occurrences of oldString (default false)").build())).required(List.of("file_path", "old_string", "new_string")).build()).build();
    }

    @Override
    public boolean needAuthorize(ToolCallBackEvent event) {
        return false;
    }

    @Override
    public void validate(String param) throws AICheckedException {
        EditFileParameter editFileParameter = (EditFileParameter)JSONObject.parseObject((String)param, EditFileParameter.class);
        String filePath = editFileParameter.getFilePath();
        if (StringUtils.isEmpty((CharSequence)filePath)) {
            throw new AICheckedException("Missing or empty 'file_path'");
        }
        Path path = LocalFileUtil.resolveAbsolutePath(this.project, filePath);
        this.modifyFileCheck(path);
        String oldString = editFileParameter.getOldString();
        if (oldString == null || oldString.trim().isEmpty()) {
            throw new AICheckedException("old_string cannot be empty");
        }
        if (oldString.equals(editFileParameter.getNewString())) {
            throw new AICheckedException("old_string and new_string cannot be the same");
        }
    }

    public BuiltinToolResponse editFile(String filePath, String oldString, String newString, Boolean replaceAll) {
        String content;
        String standardPath = LocalFileUtil.resolveAbsolutePath(this.project, filePath).toString();
        Document document = this.getDocument(standardPath);
        String oldContent = document.getText();
        int actualReplacements = this.countOccurrences(oldContent, oldString);
        if (actualReplacements == 0) {
            throw new AIRuntimeException("Failed to edit, could not find the string to replace. The exact text in old_string was not found. Ensure you're not escaping content incorrectly and check whitespace, indentation, and context. Use 'builtin_read_file' tool to verify.");
        }
        if (Boolean.TRUE.equals(replaceAll)) {
            content = oldContent.replace(oldString, newString);
        } else {
            content = oldContent.replaceFirst(Pattern.quote(oldString), Matcher.quoteReplacement(newString));
            actualReplacements = 1;
        }
        BuiltinToolResponse response = new BuiltinToolResponse();
        this.dealNonAutoModel(standardPath, content, oldContent, response);
        WriteCommandAction.runWriteCommandAction((Project)this.project, () -> {
            document.setText((CharSequence)StringUtil.convertLineSeparators((String)content));
            FileDocumentManager.getInstance().saveDocument(document);
            VirtualFileManager.getInstance().syncRefresh();
        });
        response.setModelMessage(String.format(Locale.ROOT, "Successfully modified file: %s (%d replacements).", filePath, actualReplacements));
        return response;
    }

    private int countOccurrences(String text, String substring) {
        int count = 0;
        int index = 0;
        while ((index = text.indexOf(substring, index)) != -1) {
            ++count;
            index += substring.length();
        }
        return count;
    }
}

