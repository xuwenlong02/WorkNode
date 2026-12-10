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
import java.util.List;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@ToolType(value=BuiltInToolType.RAG)
public class XiaoYiBigSearchTool
extends BaseBuiltinTool {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(XiaoYiBigSearchTool.class);
    private static final int SUCCEED_CODE = 200;
    private static final int AUTH_FAILED_CODE = 4016;
    private static final int SERVICE_FAILED_CODE = 5099;
    private static final String EMPTY_CONTENT_ERROR_DESC = "service internal exception";
    private static final int MAX_RAG_CONTENT_LENGTH = 20000;

    @Override
    public boolean needAuthorize(ToolCallBackEvent event) {
        return false;
    }

    @Override
    public BuiltinToolResponse execute(ToolExecuteRequest request) {
        XiaoYiBigSearchParameter parameter = (XiaoYiBigSearchParameter)JsonUtil.parseObject((String)request.getParameters(), XiaoYiBigSearchParameter.class);
        BigSearchResponse bigSearchResponse = XiaoYiRagToolService.getInstance(request.getProject()).getBigSearchResponse(request.getChatId(), parameter.getQuestion());
        String fontMessage = XiaoYiBigSearchTool.buildFontMessage(bigSearchResponse);
        String modelMessage = XiaoYiBigSearchTool.buildModelMessage(bigSearchResponse);
        return new BuiltinToolResponse(fontMessage, modelMessage);
    }

    @Override
    public BuiltInToolInfo getDescription() {
        return BuiltInToolInfo.builder().toolName(BuiltInTool.BUILTIN_XIAOYI_BIGSEARCH.getName()).description("A tool for querying HarmonyOS-related knowledge. Use this tool when you need information about HarmonyOS development knowledge, ArkTs syntax features,\nAPI usage methods, development best practices, common problem solutions, etc. The tool provides accurate HarmonyOS official documentation information and development guidelines.\n").parameters(JsonObjectSchema.builder().addProperty("question", (JsonSchemaElement)JsonStringSchema.builder().description("the original string of user's question or query.").build()).required(List.of("question")).build()).build();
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
            return "";
        }
        if (StringUtils.isEmpty((CharSequence)body.getCode()) || EMPTY_CONTENT_ERROR_DESC.equals(body.getDesc())) {
            log.warn("response body is empty");
            return "";
        }
        String tag = "\u3010\u68c0\u7d22\u4fe1\u606f\u3011\uff1a";
        StringBuilder sb = new StringBuilder();
        sb.append("**\u4ee5\u4e0b\u3010\u68c0\u7d22\u4fe1\u606f\u3011\u662f\u901a\u8fc7RAG\u6280\u672f\u68c0\u7d22\u5230\u7684\u76f8\u5173\u5185\u5bb9\u4f9b\u53c2\u8003\uff0c\u8bf7\u7ed3\u5408\u3010\u7528\u6237\u95ee\u9898\u3011\u3001\u3010\u68c0\u7d22\u4fe1\u606f\u3011\u4ee5\u53ca\u81ea\u8eab\u77e5\u8bc6\uff0c\u7ed9\u51fa\u76f8\u5173\u3001\u5b8c\u6574\u4e14\u51c6\u786e\u7684\u7b54\u6848\uff0c\u5177\u4f53\u8981\u6c42\u5982\u4e0b\uff1a\n1. \u4f18\u5148\u5f15\u7528\u3010\u68c0\u7d22\u4fe1\u606f\u3011\u4e2d\u63d0\u4f9b\u7684\u4fe1\u606f\uff0c\u786e\u4fdd\u903b\u8f91\u548c\u8868\u8ff0\u7684\u51c6\u786e\u6027\u3002\n2. \u907f\u514d\u4f7f\u7528\u4efb\u4f55\u6697\u793a\u68c0\u7d22\u8fc7\u7a0b\u7684\u672f\u8bed\uff0c\u5982\u201c\u6839\u636e\u68c0\u7d22\u4fe1\u606f\u201d\u3002\n3. \u63d0\u4f9b\u6e05\u6670\u3001\u7ed3\u6784\u5316\u7684\u5185\u5bb9\uff0c\u5c3d\u91cf\u4f7f\u7528\u6362\u884c\u5206\u6bb5\u548cgithub\u98ce\u683c\u7684markdown\u683c\u5f0f\u7a81\u51fa\u91cd\u70b9\u4fe1\u606f\u3002\n4. \u7528\u6237\u95ee\u9898\u53ef\u80fd\u5b58\u5728\u8f93\u5165\u9519\u8bef\u6216\u8bef\u89e3\uff0c\u8bf7\u7ed3\u5408\u68c0\u7d22\u4fe1\u606f\u548c\u81ea\u8eab\u77e5\u8bc6\u7ea0\u6b63\u3002\n").append("\u3010\u68c0\u7d22\u4fe1\u606f\u3011\uff1a").append("\n");
        String retrievedContent = body.getAnswer().getPrompt().substring(0, Math.min(20000, body.getAnswer().getPrompt().length()));
        int index = retrievedContent.indexOf("\u3010\u68c0\u7d22\u4fe1\u606f\u3011\uff1a");
        if (index == -1) {
            sb.append(retrievedContent);
        } else {
            sb.append(retrievedContent.substring(index + "\u3010\u68c0\u7d22\u4fe1\u606f\u3011\uff1a".length()));
        }
        return sb.toString();
    }
}

