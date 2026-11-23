/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.exception.AICheckedException
 *  com.huawei.codegenie.common.util.JsonUtil
 *  dev.langchain4j.model.chat.request.json.JsonObjectSchema
 *  dev.langchain4j.model.chat.request.json.JsonSchemaElement
 *  dev.langchain4j.model.chat.request.json.JsonStringSchema
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.tools.builtin.toolset;

import com.huawei.codegenie.common.exception.AICheckedException;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.infrastructure.enums.BuiltInTool;
import com.huawei.codegenie.infrastructure.enums.BuiltInToolType;
import com.huawei.codegenie.infrastructure.enums.TaskName;
import com.huawei.codegenie.infrastructure.llm.model.dto.BigSearchResponse;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEvent;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteRequest;
import com.huawei.codegenie.infrastructure.service.XiaoYiRagToolService;
import com.huawei.codegenie.infrastructure.tools.builtin.ToolType;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltInToolInfo;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltinToolResponse;
import com.huawei.codegenie.infrastructure.tools.builtin.parameter.XiaoYiBigSearchParameter;
import com.huawei.codegenie.infrastructure.tools.builtin.toolset.BaseBuiltinTool;
import dev.langchain4j.model.chat.request.json.JsonObjectSchema;
import dev.langchain4j.model.chat.request.json.JsonSchemaElement;
import dev.langchain4j.model.chat.request.json.JsonStringSchema;
import java.util.ArrayList;
import java.util.List;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@ToolType(value=BuiltInToolType.PRE_RAG_TOOL)
public class PreXiaoYiBigSearchTool
extends BaseBuiltinTool {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(PreXiaoYiBigSearchTool.class);
    private static final int SUCCEED_CODE = 200;
    private static final int AUTH_FAILED_CODE = 4016;
    private static final int SERVICE_FAILED_CODE = 5099;
    private static final String EMPTY_CONTENT_ERROR_DESC = "service internal exception";
    private static final int MAX_CONTENT_LENGTH = 1500;
    private static final int MIN_CONTENT_LENGTH = 50;
    private static final int TOP_K = 50;

    @Override
    public boolean needAuthorize(ToolCallBackEvent event) {
        return false;
    }

    @Override
    public BuiltinToolResponse execute(ToolExecuteRequest request) {
        XiaoYiBigSearchParameter parameter = (XiaoYiBigSearchParameter)JsonUtil.parseObject((String)request.getParameters(), XiaoYiBigSearchParameter.class);
        BigSearchResponse bigSearchResponse = XiaoYiRagToolService.getInstance(request.getProject()).getBigSearchResponse(request.getChatId(), parameter.getQuestion());
        String fontMessage = PreXiaoYiBigSearchTool.buildFontMessage(bigSearchResponse);
        String modelMessage = PreXiaoYiBigSearchTool.buildModelMessage(bigSearchResponse);
        return new BuiltinToolResponse(fontMessage, modelMessage);
    }

    @Override
    public BuiltInToolInfo getDescription() {
        return BuiltInToolInfo.builder().toolName(BuiltInTool.BUILTIN_PRE_WEB_RAG.getName()).description("A tool for querying HarmonyOS-related knowledge. Use this tool when you need information about HarmonyOS development knowledge, ArkTs syntax features,\nAPI usage methods, development best practices, common problem solutions, etc. The tool provides accurate HarmonyOS official documentation information and development guidelines.\n").parameters(JsonObjectSchema.builder().addProperty("question", (JsonSchemaElement)JsonStringSchema.builder().description("the original string of user's question or query.").build()).required(List.of("question")).build()).build();
    }

    @Override
    public void validate(String param) throws AICheckedException {
        XiaoYiBigSearchParameter parameter = (XiaoYiBigSearchParameter)JsonUtil.parseObject((String)param, XiaoYiBigSearchParameter.class);
        String question = parameter.getQuestion();
        if (StringUtils.isEmpty((CharSequence)question)) {
            throw new AICheckedException("The question cannot be empty");
        }
        if (question.length() > 30000) {
            throw new AICheckedException("The length of the question cannot exceed 30000 characters");
        }
    }

    @Override
    public String getResultType() {
        return "webRag";
    }

    private static String buildFontMessage(BigSearchResponse response) {
        int code = response.getCode();
        if (code == 4016) {
            return "authorization failed.";
        }
        if (code == 5099) {
            return "service internal exception.";
        }
        if (code != 200) {
            return "unknown error.";
        }
        return "";
    }

    private static String buildModelMessage(BigSearchResponse response) {
        BigSearchResponse.BigSearchRespBody body = response.getBody();
        if (response.getCode() != 200 || body == null) {
            log.error("[{}] The first phase of pre RAG search failed: request has error", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType());
            return "";
        }
        if (StringUtils.isEmpty((CharSequence)body.getCode()) || EMPTY_CONTENT_ERROR_DESC.equals(body.getDesc())) {
            log.warn("response body is empty");
            log.error("[{}] The first phase of pre RAG search failed: {}", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType(), (Object)EMPTY_CONTENT_ERROR_DESC);
            return "";
        }
        List<BigSearchResponse.LlmRanking> llmRankingList = body.getRankingList();
        if (llmRankingList.isEmpty()) {
            log.error("[{}] The first phase of pre RAG search failed: content is empty", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType());
            return "";
        }
        List<BigSearchResponse.LlmRanking> selected = PreXiaoYiBigSearchTool.filterLlmRankings(llmRankingList);
        StringBuilder retrievalText = new StringBuilder();
        for (int i = 0; i < selected.size(); ++i) {
            BigSearchResponse.LlmRanking item = selected.get(i);
            retrievalText.append("[").append(i + 1).append("] ").append(item.getTitle()).append("\n");
            retrievalText.append(item.getContent());
            if (i >= selected.size() - 1) continue;
            retrievalText.append("\n\n");
        }
        return retrievalText.toString();
    }

    private static List<BigSearchResponse.LlmRanking> filterLlmRankings(List<BigSearchResponse.LlmRanking> llmRankingList) {
        ArrayList<BigSearchResponse.LlmRanking> filtered = new ArrayList<BigSearchResponse.LlmRanking>();
        for (BigSearchResponse.LlmRanking item : llmRankingList) {
            Object content = item.getContent();
            if (((String)content).length() < 50) continue;
            if (((String)content).length() > 1500) {
                content = ((String)content).substring(0, 1500) + "\n...(\u5185\u5bb9\u5df2\u622a\u65ad)";
            }
            item.setContent((String)content);
            filtered.add(item);
        }
        return filtered.subList(0, Math.min(50, filtered.size()));
    }
}

