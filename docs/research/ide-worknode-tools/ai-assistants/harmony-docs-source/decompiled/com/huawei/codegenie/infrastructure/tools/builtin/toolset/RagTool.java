/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.exception.AICheckedException
 *  com.huawei.codegenie.common.util.JsonUtil
 *  dev.langchain4j.data.message.ChatMessage
 *  dev.langchain4j.data.message.UserMessage
 *  dev.langchain4j.model.chat.request.json.JsonObjectSchema
 *  dev.langchain4j.model.chat.request.json.JsonSchemaElement
 *  dev.langchain4j.model.chat.request.json.JsonStringSchema
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.codegenie.infrastructure.tools.builtin.toolset;

import com.huawei.codegenie.common.exception.AICheckedException;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.infrastructure.agent.chat.response.NoPrintStreamingChatResponseHandler;
import com.huawei.codegenie.infrastructure.enums.BuiltInTool;
import com.huawei.codegenie.infrastructure.enums.ModelProtocol;
import com.huawei.codegenie.infrastructure.llm.LLMService;
import com.huawei.codegenie.infrastructure.llm.model.bo.ChatResponseWrapper;
import com.huawei.codegenie.infrastructure.llm.model.bo.LLMResponse;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageContext;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEvent;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteRequest;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltInToolInfo;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltinToolResponse;
import com.huawei.codegenie.infrastructure.tools.builtin.model.Reference;
import com.huawei.codegenie.infrastructure.tools.builtin.parameter.RagParameter;
import com.huawei.codegenie.infrastructure.tools.builtin.toolset.BaseBuiltinTool;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import dev.langchain4j.data.message.ChatMessage;
import dev.langchain4j.data.message.UserMessage;
import dev.langchain4j.model.chat.request.json.JsonObjectSchema;
import dev.langchain4j.model.chat.request.json.JsonSchemaElement;
import dev.langchain4j.model.chat.request.json.JsonStringSchema;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.apache.commons.lang3.StringUtils;

public class RagTool
extends BaseBuiltinTool {
    private static final LLMService RAG_CLIENT = new LLMService(ModelParameter.builder().model("builtIn-deepseek-r1").apiKey("inner_api_key").baseUrl("inner_address").protocol(ModelProtocol.RAG.getValue()).build());
    private static final Pattern REFERENCE_PATTERN = Pattern.compile("\\[references]\\[(.*?)]\\[/references]", 32);
    private static final Pattern REFERENCE_OBJECT_PATTERN = Pattern.compile("\\{\"index\":\\d+,\"name\":\"([^\"]*)\",\"href\":\"([^\"]*)\"}");

    @Override
    public BuiltinToolResponse execute(ToolExecuteRequest request) {
        RagParameter ragParameter = (RagParameter)JsonUtil.parseObject((String)request.getParameters(), RagParameter.class);
        return this.getWebRagKnowledge(ragParameter.getMessage());
    }

    @Override
    public BuiltInToolInfo getDescription() {
        return BuiltInToolInfo.builder().toolName(BuiltInTool.BUILTIN_WEB_RAG.getName()).description("A tool for querying HarmonyOS-related knowledge. Use this tool when you need information about HarmonyOS development knowledge, ArkTs syntax features,\nAPI usage methods, development best practices, common problem solutions, etc. The tool provides accurate HarmonyOS official documentation information and development guidelines.\n").parameters(JsonObjectSchema.builder().addProperty("message", (JsonSchemaElement)JsonStringSchema.builder().description("The question about HarmonyOS-related knowledge").build()).required(List.of("message")).build()).build();
    }

    @Override
    public boolean needAuthorize(ToolCallBackEvent event) {
        return !event.isInnerModel();
    }

    @Override
    public void validate(String param) throws AICheckedException {
        RagParameter ragParameter = (RagParameter)JsonUtil.parseObject((String)param, RagParameter.class);
        String message = ragParameter.getMessage();
        if (StringUtils.isEmpty((CharSequence)message)) {
            throw new AICheckedException("The question about HarmonyOS-related knowledge cannot be empty");
        }
    }

    @Override
    public String getResultType() {
        return "webRag";
    }

    public BuiltinToolResponse getWebRagKnowledge(String message) {
        ArrayList<ChatMessage> messages = new ArrayList<ChatMessage>();
        messages.add((ChatMessage)UserMessage.userMessage((String)message));
        MessageContext messageContext = MessageContext.builder().project(this.project).chatId(UUID.randomUUID().toString()).reuseHistory(false).messageId(UUID.randomUUID().toString()).messages(messages).snapshotTool(false).snapshotQuestion(message).enableThinking(false).build();
        LLMResponse response = RAG_CLIENT.chatStreaming(messageContext, new NoPrintStreamingChatResponseHandler(messageContext, new CompletableFuture<ChatResponseWrapper>()));
        AssertUtil.ensureNotNull(response.getAiMessage(), "Failed to get web rag result", new Object[0]);
        return new BuiltinToolResponse(JsonUtil.toJSONString(RagTool.parseReferences(response.getAiMessage().text())), response.getAiMessage().text());
    }

    private static List<Reference> parseReferences(String referencesText) {
        List<Reference> references = new ArrayList<Reference>();
        if (referencesText == null || referencesText.trim().isEmpty()) {
            return references;
        }
        Matcher matcher = REFERENCE_PATTERN.matcher(referencesText);
        if (matcher.find()) {
            String jsonArray = matcher.group(1);
            references = RagTool.parseJsonArray(jsonArray);
        }
        return references;
    }

    private static List<Reference> parseJsonArray(String jsonArray) {
        ArrayList<Reference> references = new ArrayList<Reference>();
        Matcher objectMatcher = REFERENCE_OBJECT_PATTERN.matcher(jsonArray);
        while (objectMatcher.find()) {
            String name = objectMatcher.group(1);
            String href = objectMatcher.group(2);
            references.add(new Reference(name, href));
        }
        return references;
    }
}

