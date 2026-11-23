/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.exception.AICheckedException
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.intellij.ide.trustedProjects.TrustedProjects
 *  com.intellij.openapi.application.Application
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.openapi.wm.ToolWindowManager
 *  com.intellij.terminal.JBTerminalWidget
 *  com.intellij.terminal.ui.TerminalWidget
 *  com.intellij.ui.content.Content
 *  com.intellij.ui.content.ContentManager
 *  com.jediterm.terminal.ProcessTtyConnector
 *  com.jediterm.terminal.TtyConnector
 *  dev.langchain4j.model.chat.request.json.JsonIntegerSchema
 *  dev.langchain4j.model.chat.request.json.JsonObjectSchema
 *  dev.langchain4j.model.chat.request.json.JsonStringSchema
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.plugins.terminal.ShellTerminalWidget
 *  org.jetbrains.plugins.terminal.TerminalToolWindowManager
 *  org.jetbrains.plugins.terminal.TerminalUtil
 *  org.jetbrains.plugins.terminal.arrangement.TerminalWorkingDirectoryManager
 *  org.jetbrains.plugins.terminal.block.BlockTerminalView
 *  org.jetbrains.plugins.terminal.block.OldPlainTerminalView
 *  org.jetbrains.plugins.terminal.block.PlainTerminalView
 *  org.jetbrains.plugins.terminal.block.SimpleTerminalView
 *  org.jetbrains.plugins.terminal.block.TerminalContentView
 *  org.jetbrains.plugins.terminal.block.TerminalWidgetImpl
 */
package com.huawei.codegenie.infrastructure.tools.builtin.toolset;

import com.huawei.codegenie.common.exception.AICheckedException;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.infrastructure.enums.BuiltInTool;
import com.huawei.codegenie.infrastructure.enums.BuiltInToolType;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteRequest;
import com.huawei.codegenie.infrastructure.tools.builtin.ToolType;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltInToolInfo;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltinToolResponse;
import com.huawei.codegenie.infrastructure.tools.builtin.parameter.TerminalParameter;
import com.huawei.codegenie.infrastructure.tools.builtin.toolset.BaseBuiltinTool;
import com.intellij.ide.trustedProjects.TrustedProjects;
import com.intellij.openapi.application.Application;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ToolWindowManager;
import com.intellij.terminal.JBTerminalWidget;
import com.intellij.terminal.ui.TerminalWidget;
import com.intellij.ui.content.Content;
import com.intellij.ui.content.ContentManager;
import com.jediterm.terminal.ProcessTtyConnector;
import com.jediterm.terminal.TtyConnector;
import dev.langchain4j.model.chat.request.json.JsonIntegerSchema;
import dev.langchain4j.model.chat.request.json.JsonObjectSchema;
import dev.langchain4j.model.chat.request.json.JsonStringSchema;
import java.lang.reflect.Field;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.Callable;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.FutureTask;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.plugins.terminal.ShellTerminalWidget;
import org.jetbrains.plugins.terminal.TerminalToolWindowManager;
import org.jetbrains.plugins.terminal.TerminalUtil;
import org.jetbrains.plugins.terminal.arrangement.TerminalWorkingDirectoryManager;
import org.jetbrains.plugins.terminal.block.BlockTerminalView;
import org.jetbrains.plugins.terminal.block.OldPlainTerminalView;
import org.jetbrains.plugins.terminal.block.PlainTerminalView;
import org.jetbrains.plugins.terminal.block.SimpleTerminalView;
import org.jetbrains.plugins.terminal.block.TerminalContentView;
import org.jetbrains.plugins.terminal.block.TerminalWidgetImpl;

@ToolType(value=BuiltInToolType.TERMINAL)
public class TerminalTool
extends BaseBuiltinTool {
    private static final String TOOL_WINDOW_ID = "Terminal";
    private static final int MAX_LINE_COUNT = 200;
    private static final Long CHECK_WAIT_TIME = 1000L;
    private static final Map<Class<?>, Field> FIELD_CACHE = new ConcurrentHashMap();
    private static final int MIN_TIMEOUT_MS = 1;
    private static final int MAX_TIMEOUT_MS = 300;

    @Override
    public BuiltInToolInfo getDescription() {
        return BuiltInToolInfo.builder().toolName(BuiltInTool.BUILTIN_EXECUTE_COMMAND.getName()).description(this.getOsSpecificDescription()).parameters(JsonObjectSchema.builder().addProperties(Map.of("command", JsonStringSchema.builder().description("Complete command to execute. This should be a full command compatible with the target operating system. Must follow OS syntax and contain no dangerous characters").build(), "timeout", JsonIntegerSchema.builder().description("The maximum allowed execution time in seconds, preventing long-running or hanging commands, must be a positive integer.").build())).required(List.of("command")).build()).build();
    }

    private String getOsSpecificDescription() {
        if (SystemInfo.isWindows) {
            return "Execute Windows commands (PowerShell or CMD). IMPORTANT: Use the syntax that matches the target shell. For PowerShell: use native PowerShell commands ONLY. Examples: 'Get-ChildItem' (list files), 'Get-Content file.txt' (read), 'Copy-Item src dest' (copy), 'New-Item -ItemType Directory -Path folder' (create dir), 'Remove-Item file' (delete), ';' for chaining, '/' or '\\' for paths. For CMD: use native CMD commands ONLY. Examples: 'dir' (list files), 'type file.txt' (read), 'copy src dest' (copy), 'mkdir folder' (create dir), 'del file' (delete), '&' for chaining, '\\' for paths. DO NOT use: ls, cat, cp, rm (these are Linux commands). Returns stdout, stderr, and exit code. Default timeout: 30s.";
        }
        if (SystemInfo.isMac) {
            return "Execute macOS zsh commands. IMPORTANT: You are on macOS. Use zsh syntax ONLY. Examples: 'ls' (list files), 'cat file.txt' (read file), 'cp src dest' (copy), 'mkdir folder' (create dir), 'rm file' (delete), '&&' or ';' for chaining, '/' for paths. DO NOT use 'dir', 'type', 'del' - these are Windows commands. Returns stdout, stderr, and exit code. Default timeout: 30s.";
        }
        return "Execute Linux Unix/Bash commands. IMPORTANT: You are on Linux. Use Unix/Bash syntax ONLY. Examples: 'ls' (list files), 'cat file.txt' (read file), 'cp src dest' (copy), 'mkdir folder' (create dir), 'rm file' (delete), '&&' or ';' for chaining, '/' for paths. DO NOT use 'dir', 'type', 'del' - these are Windows commands. Returns stdout, stderr, and exit code. Default timeout: 30s.";
    }

    @Override
    public void validate(String param) throws AICheckedException {
        if (!TrustedProjects.isProjectTrusted((Project)this.project)) {
            throw new AICheckedException("The project is not trusted");
        }
        TerminalParameter terminalParameter = (TerminalParameter)JsonUtil.parseObject((String)param, TerminalParameter.class);
        if (StringUtils.isEmpty((CharSequence)terminalParameter.getCommand())) {
            throw new AICheckedException("Command to be executed cannot be empty");
        }
        if (terminalParameter.getTimeout() < 1L || terminalParameter.getTimeout() > 300L) {
            throw new AICheckedException("Timeout must be between 1s and 300s");
        }
    }

    @Override
    public BuiltinToolResponse execute(ToolExecuteRequest request) {
        TerminalParameter terminalParameter = (TerminalParameter)JsonUtil.parseObject((String)request.getParameters(), TerminalParameter.class);
        return this.executeCommand(terminalParameter.getCommand(), terminalParameter.getTimeout());
    }

    @Override
    public String getResultType() {
        return "terminal";
    }

    public BuiltinToolResponse executeCommand(String command, long timeout) {
        TerminalWidget widget = this.acquireTerminal();
        Integer lineStart = this.getLineStart(widget);
        try {
            this.callOnEdt(() -> {
                widget.sendCommandToExecute(command);
                return null;
            });
            Thread.sleep(CHECK_WAIT_TIME);
        }
        catch (Exception e) {
            throw new AIRuntimeException("Failed to execute command: " + e.getMessage());
        }
        String output = this.runCommand(widget, timeout, lineStart);
        return BuiltinToolResponse.builder().frontMessage(output).modelMessage(output).build();
    }

    private Integer getLineStart(TerminalWidget widget) {
        try {
            return this.callOnEdt(() -> {
                TextWithOffset textWithOffset = this.getTextWithLineStartOffset(widget);
                return textWithOffset.text.lines().toList().size() + textWithOffset.lineStartOffset;
            });
        }
        catch (Exception e) {
            throw new AIRuntimeException("Failed to read terminal output: " + e.getMessage());
        }
    }

    private TerminalWidget acquireTerminal() {
        try {
            return this.callOnEdt(() -> {
                ToolWindow window = ToolWindowManager.getInstance((Project)this.project).getToolWindow(TOOL_WINDOW_ID);
                if (window == null) {
                    throw new AIRuntimeException("Cannot find IDE's integrated terminal");
                }
                Optional<TerminalWidget> terminalWidgetOptional = this.getTerminalWidget(window);
                if (terminalWidgetOptional.isEmpty()) {
                    throw new AIRuntimeException("No terminal available");
                }
                return terminalWidgetOptional.get();
            });
        }
        catch (Exception e) {
            throw new AIRuntimeException("Failed to get terminal session");
        }
    }

    private Optional<TerminalWidget> getTerminalWidget(ToolWindow toolWindow) {
        Content[] contents;
        String basePath = this.project.getBasePath();
        ContentManager contentManager = toolWindow.getContentManager();
        for (Content content : contents = contentManager.getContents()) {
            if (!this.suitableProcessCheck(content, basePath)) continue;
            contentManager.setSelectedContent(content);
            toolWindow.activate(null);
            return Optional.ofNullable(TerminalToolWindowManager.findWidgetByContent((Content)content));
        }
        return Optional.of(TerminalToolWindowManager.getInstance((Project)this.project).createShellWidget(basePath, TOOL_WINDOW_ID, true, true));
    }

    private boolean suitableProcessCheck(Content content, String workingDirectory) {
        ShellTerminalWidget shellTerminalWidget;
        if (!content.getDisplayName().equals(TOOL_WINDOW_ID)) {
            return false;
        }
        TerminalWidget widget = TerminalToolWindowManager.findWidgetByContent((Content)content);
        if (widget == null || widget instanceof JBTerminalWidget && !(widget instanceof ShellTerminalWidget)) {
            return false;
        }
        if (widget instanceof ShellTerminalWidget && !(shellTerminalWidget = (ShellTerminalWidget)widget).getTypedShellCommand().isEmpty()) {
            return false;
        }
        TtyConnector ttyConnector = widget.getTtyConnector();
        ProcessTtyConnector processTtyConnector = ShellTerminalWidget.getProcessTtyConnector((TtyConnector)ttyConnector);
        if (processTtyConnector == null || TerminalUtil.hasRunningCommands((TtyConnector)ttyConnector)) {
            return false;
        }
        String currentWorkingDirectory = TerminalWorkingDirectoryManager.getWorkingDirectory((TerminalWidget)widget);
        return FileUtil.pathsEqual((String)workingDirectory, (String)currentWorkingDirectory);
    }

    private String runCommand(TerminalWidget shellWidget, long timeout, int lineStart) {
        Object output = null;
        boolean isTimeout = false;
        long startTime = System.currentTimeMillis();
        while (output == null) {
            try {
                Thread.sleep(CHECK_WAIT_TIME);
            }
            catch (InterruptedException e) {
                throw new AIRuntimeException("Interrupted while waiting for command execution");
            }
            output = this.getTerminalOutput(shellWidget);
            if (System.currentTimeMillis() - startTime <= TimeUnit.SECONDS.toMillis(timeout)) continue;
        }
        if (output == null) {
            output = this.getText(shellWidget);
            isTimeout = true;
        }
        List<String> lines = ((String)output).lines().toList();
        int lineCount = lines.size();
        int skipLines = Math.max(lineStart - 1, 0);
        Stream stringStream = lines.stream().skip(skipLines);
        output = lineCount - lineStart > 200 ? stringStream.limit(200L).collect(Collectors.joining(System.lineSeparator())) + "\n... (output truncated at 200 lines)" : stringStream.collect(Collectors.joining(System.lineSeparator()));
        if (isTimeout) {
            output = (String)output + "\n...(Command execution timeout after " + timeout + " seconds)";
        }
        return output;
    }

    private String getTerminalOutput(TerminalWidget widget) {
        TtyConnector ttyConnector = widget.getTtyConnector();
        if (ttyConnector == null || TerminalUtil.hasRunningCommands((TtyConnector)ttyConnector)) {
            return null;
        }
        try {
            return this.callOnEdt(() -> this.getText(widget));
        }
        catch (AIRuntimeException e) {
            throw e;
        }
        catch (Exception e) {
            throw new AIRuntimeException("Failed to read terminal output: " + e.getMessage());
        }
    }

    private String getText(TerminalWidget widget) {
        return this.getTextWithLineStartOffset((TerminalWidget)widget).text;
    }

    private TextWithOffset getTextWithLineStartOffset(TerminalWidget widget) {
        ShellTerminalWidget shellJediTermWidget = ShellTerminalWidget.asShellJediTermWidget((TerminalWidget)widget);
        if (shellJediTermWidget != null) {
            return new TextWithOffset(shellJediTermWidget.getText().strip(), 0);
        }
        return this.getTextFromBlockTerminalView(widget);
    }

    private TextWithOffset getTextFromBlockTerminalView(TerminalWidget widget) {
        try {
            if (!(widget instanceof TerminalWidgetImpl)) {
                throw new AIRuntimeException("Cannot find IDE's integrated terminal");
            }
            TerminalWidgetImpl widgetImpl = (TerminalWidgetImpl)widget;
            Field viewField = this.getCachedField(TerminalWidgetImpl.class, "view");
            Object view = viewField.get(widgetImpl);
            if (view instanceof BlockTerminalView) {
                BlockTerminalView blockTerminalView = (BlockTerminalView)view;
                String text = blockTerminalView.getOutputView().getController().getOutputModel().getEditor().getDocument().getText().strip();
                return new TextWithOffset(text, 1);
            }
            if (view instanceof OldPlainTerminalView) {
                OldPlainTerminalView oldPlainTerminalView = (OldPlainTerminalView)view;
                Field widgetField = this.getCachedField(OldPlainTerminalView.class, "widget");
                Object widgetObj = widgetField.get(oldPlainTerminalView);
                if (widgetObj instanceof ShellTerminalWidget) {
                    ShellTerminalWidget shellTerminalWidget = (ShellTerminalWidget)widgetObj;
                    return new TextWithOffset(shellTerminalWidget.getText().strip(), 0);
                }
            } else if (view instanceof PlainTerminalView) {
                PlainTerminalView plainTerminalView = (PlainTerminalView)view;
                Field plainViewField = this.getCachedField(PlainTerminalView.class, "view");
                Object viewObj = plainViewField.get(plainTerminalView);
                if (viewObj instanceof SimpleTerminalView) {
                    SimpleTerminalView terminalContentView = (SimpleTerminalView)viewObj;
                    return new TextWithOffset(terminalContentView.getController().getDocument().getText().strip(), 0);
                }
            } else if (view instanceof TerminalContentView) {
                return new TextWithOffset("", 0);
            }
        }
        catch (ReflectiveOperationException e) {
            throw new AIRuntimeException("Failed to get terminal output, please use the classic terminal.");
        }
        throw new AIRuntimeException("Cannot find IDE's integrated terminal");
    }

    private Field getCachedField(Class<?> clazz, String fieldName) {
        return FIELD_CACHE.computeIfAbsent(clazz, c -> {
            try {
                Field field = c.getDeclaredField(fieldName);
                field.setAccessible(true);
                return field;
            }
            catch (NoSuchFieldException e) {
                throw new AIRuntimeException("Failed to get terminal output, please use the classic terminal.");
            }
        });
    }

    private <T> T callOnEdt(Callable<T> callable) throws Exception {
        Application application = ApplicationManager.getApplication();
        if (application.isDispatchThread()) {
            return callable.call();
        }
        FutureTask<T> futureTask = new FutureTask<T>(callable);
        application.invokeAndWait(futureTask);
        try {
            return futureTask.get();
        }
        catch (InterruptedException | ExecutionException e) {
            throw new AIRuntimeException("TerminalTool execute failed: " + e.getMessage());
        }
    }

    private record TextWithOffset(String text, int lineStartOffset) {
    }
}

