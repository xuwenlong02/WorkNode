/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.codegenie.common.deveco.trace.TraceUtils
 *  com.intellij.openapi.project.Project
 *  dev.langchain4j.agent.tool.ToolExecutionRequest
 *  dev.langchain4j.service.tool.ToolExecutionResult
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.llm.processor;

import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.codegenie.common.deveco.trace.TraceUtils;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEvent;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteRequest;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteResponse;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteStatus;
import com.huawei.codegenie.infrastructure.mcp.McpServerManager;
import com.huawei.codegenie.infrastructure.tools.BuiltinToolManager;
import com.huawei.codegenie.infrastructure.utils.ToolParameterAdaptUtil;
import com.intellij.openapi.project.Project;
import dev.langchain4j.agent.tool.ToolExecutionRequest;
import dev.langchain4j.service.tool.ToolExecutionResult;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CancellationException;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class ToolExecuteProcessor {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ToolExecuteProcessor.class);
    private static final String NO_DATA_RETURNED_NULL = "No data returned (null)";
    private static final String MCP_TOOL_TYPE = "MCP";
    private static final Set<String> BUILTIN_TOOL_SET = BuiltinToolManager.getBuiltinToolNameSet();
    private final ToolExecuteRequest request;
    private CompletableFuture<ToolExecutionResult> task;

    public ToolExecuteProcessor(ToolExecuteRequest request) {
        this.request = request;
    }

    public ToolCallBackEvent executeTool() {
        ToolExecuteResponse response = this.invokeTool();
        return this.processToolResponse(response);
    }

    private ToolExecuteResponse invokeTool() {
        Project project = this.request.getProject();
        String toolName = this.request.getName();
        String chatId = this.request.getChatId();
        String toolCallId = this.request.getToolCallId();
        Map<String, String> toolParameterInfo = McpServerManager.getInstance().getToolParameterInfo(toolName);
        String parameters = ToolParameterAdaptUtil.convertJsonFields(this.request.getParameters(), toolParameterInfo);
        this.request.setParameters(parameters);
        if (BUILTIN_TOOL_SET.contains(toolName)) {
            return this.buildInToolResponse(chatId, toolName);
        }
        try {
            long startTime = System.currentTimeMillis();
            this.task = McpServerManager.getInstance().callTool(toolName, ToolExecutionRequest.builder().id(toolCallId).arguments(parameters).name(toolName).build());
            ToolExecutionResult toolResult = this.task.get(300L, TimeUnit.SECONDS);
            TraceUtils.trace((String)"INVOKE_MCP_TOOL", (String)new JSONObject().fluentPut("SUCCESS", (Object)true).toJSONString(new JSONWriter.Feature[0]));
            return ToolExecuteResponse.success(project, chatId, toolName, toolCallId, null == toolResult ? NO_DATA_RETURNED_NULL : toolResult.resultText(), startTime, System.currentTimeMillis() - startTime);
        }
        catch (CancellationException e) {
            TraceUtils.trace((String)"INVOKE_MCP_TOOL", (String)new JSONObject().fluentPut("SUCCESS", (Object)false).toJSONString(new JSONWriter.Feature[0]));
            return ToolExecuteResponse.failed(project, chatId, toolName, toolCallId, "Tool execution was cancelled by user");
        }
        catch (TimeoutException e) {
            TraceUtils.trace((String)"INVOKE_MCP_TOOL", (String)new JSONObject().fluentPut("SUCCESS", (Object)false).toJSONString(new JSONWriter.Feature[0]));
            return ToolExecuteResponse.failed(project, chatId, toolName, toolCallId, "Tool execution timed out");
        }
        catch (Exception e) {
            TraceUtils.trace((String)"INVOKE_MCP_TOOL", (String)new JSONObject().fluentPut("SUCCESS", (Object)false).toJSONString(new JSONWriter.Feature[0]));
            ToolExecuteResponse response = ToolExecuteResponse.failed(project, chatId, toolName, toolCallId, e.getMessage());
            response.setFrontMessage("Tool execution failed");
            return response;
        }
    }

    private ToolExecuteResponse buildInToolResponse(String chatId, String toolName) {
        long startTime = System.currentTimeMillis();
        ToolExecuteResponse builtinToolCallRes = BuiltinToolManager.callTool(this.request);
        long totalTime = System.currentTimeMillis() - startTime;
        TraceUtils.trace((String)"BuiltinToolTimeKeeping", (String)new JSONObject().fluentPut("BUILTIN_TOOL_NAME", (Object)toolName).fluentPut("EXECUTE_TIME", (Object)totalTime).toJSONString(new JSONWriter.Feature[0]));
        builtinToolCallRes.setChatId(chatId);
        builtinToolCallRes.setElapsedTime(totalTime);
        TraceUtils.trace((String)"INVOKE_BUILTIN_TOOL", (String)new JSONObject().fluentPut("SUCCESS", (Object)builtinToolCallRes.getSuccess()).fluentPut("CHAT_ID", (Object)chatId).fluentPut("BUILTIN_TOOL_NAME", (Object)toolName).toJSONString(new JSONWriter.Feature[0]));
        return builtinToolCallRes;
    }

    private ToolCallBackEvent processToolResponse(ToolExecuteResponse response) {
        ToolCallBackEvent.ToolCallBackEventBuilder builder = ToolCallBackEvent.builder();
        builder.project(this.request.getProject());
        builder.agent(this.request.getAgent());
        builder.model(this.request.getModel());
        builder.chatId(response.getChatId());
        builder.name(response.getName());
        builder.toolCallId(response.getToolCallId());
        builder.resultType(response.getResultType());
        builder.elapsed(response.getElapsedTime());
        builder.toolType(StringUtils.isEmpty((CharSequence)response.getToolType()) ? MCP_TOOL_TYPE : response.getToolType());
        if (Boolean.TRUE.equals(response.getSuccess())) {
            builder.status(ToolExecuteStatus.SUCCESS);
            builder.toolResult(response.getResult());
            builder.frontMessage(response.getFrontMessage());
        } else {
            builder.status(ToolExecuteStatus.ERROR);
            builder.frontMessage(response.getFrontMessage());
            builder.errorMessage(response.getErrorMessage());
        }
        return builder.build();
    }

    public void cancelToolCall() {
        if (null == this.task) {
            return;
        }
        this.task.cancel(true);
    }
}

