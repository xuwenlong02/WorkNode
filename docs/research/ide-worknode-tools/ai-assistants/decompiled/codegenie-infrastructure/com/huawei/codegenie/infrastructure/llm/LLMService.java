/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.util.SingletonUtil
 *  dev.langchain4j.data.message.ChatMessage
 *  dev.langchain4j.memory.ChatMemory
 *  dev.langchain4j.model.chat.response.ChatResponse
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.llm;

import com.huawei.codegenie.common.util.SingletonUtil;
import com.huawei.codegenie.infrastructure.agent.chat.response.DefaultStreamingChatResponseHandler;
import com.huawei.codegenie.infrastructure.context.GitSnapshotManager;
import com.huawei.codegenie.infrastructure.enums.ModelProtocol;
import com.huawei.codegenie.infrastructure.enums.TaskName;
import com.huawei.codegenie.infrastructure.enums.ToolCallMode;
import com.huawei.codegenie.infrastructure.llm.ModelConfigService;
import com.huawei.codegenie.infrastructure.llm.clients.base.AnthropicClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.BaseLLMClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.GoogleAiGeminiClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.InnerClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.OllamaClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.OpenAIClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.RagLLMClient;
import com.huawei.codegenie.infrastructure.llm.model.bo.ChatResponseWrapper;
import com.huawei.codegenie.infrastructure.llm.model.bo.LLMResponse;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageContext;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.llm.model.po.CloudModelConfigPo;
import com.huawei.codegenie.infrastructure.llm.model.vo.ErrorDetail;
import com.huawei.codegenie.infrastructure.llm.store.ModelConfigStore;
import com.huawei.codegenie.infrastructure.websocket.manager.ClientManager;
import com.huawei.codegenie.infrastructure.websocket.manager.WebSocketClientAdapter;
import dev.langchain4j.data.message.ChatMessage;
import dev.langchain4j.memory.ChatMemory;
import dev.langchain4j.model.chat.response.ChatResponse;
import java.util.ArrayList;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class LLMService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(LLMService.class);
    private static final ClientManager CLIENT_MANAGER = (ClientManager)SingletonUtil.getInstance(ClientManager.class, (Object[])new Object[0]);
    private final BaseLLMClient client;
    private final ConcurrentHashMap<String, ChatMemory> conversationMemories = new ConcurrentHashMap();
    private final ConcurrentHashMap<String, DefaultStreamingChatResponseHandler> streamingResponseMap = new ConcurrentHashMap();
    private final Set<String> nonStreamingChatSet = ConcurrentHashMap.newKeySet();

    public LLMService(ModelParameter modelParameter) {
        this.client = this.createLLMClient(modelParameter);
    }

    public LLMService(String modelName) {
        ModelParameter modelParameter = ModelConfigService.getInstance().getModelParameter(modelName);
        this.client = this.createLLMClient(modelParameter);
    }

    public LLMResponse chatStreaming(MessageContext messageContext, DefaultStreamingChatResponseHandler responseHandler) {
        ChatResponseWrapper chatResponseWrapper;
        if (messageContext.isReuseHistory()) {
            this.client.setChatHistory(messageContext.getMessages());
        } else {
            this.client.setChatHistory(new ArrayList<ChatMessage>());
        }
        this.client.chatStreaming(messageContext, responseHandler);
        this.streamingResponseMap.put(messageContext.getChatId(), responseHandler);
        CompletionStage completableFuture = responseHandler.getFuture().handle((result, e) -> e == null ? result : null);
        if (messageContext.isAskEnhancement()) {
            completableFuture = ((CompletableFuture)completableFuture).orTimeout(310L, TimeUnit.SECONDS).exceptionally(throwable -> {
                log.info("[{}] Chat streaming failed.", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType(), throwable);
                responseHandler.cancel();
                return null;
            });
        }
        if (null == (chatResponseWrapper = (ChatResponseWrapper)((CompletableFuture)completableFuture).join())) {
            return this.generateLLMResponse(messageContext.getChatId(), null, null, messageContext.getMessageId());
        }
        GitSnapshotManager gitSnapshotManager = new GitSnapshotManager(messageContext.getProject());
        gitSnapshotManager.snapshot(chatResponseWrapper.getMessageId());
        return this.generateLLMResponse(messageContext.getChatId(), chatResponseWrapper.getChatResponse(), chatResponseWrapper.getError(), chatResponseWrapper.getMessageId());
    }

    public LLMResponse chat(MessageContext messageContext) throws ExecutionException, InterruptedException, TimeoutException {
        if (messageContext.isReuseHistory()) {
            this.client.setChatHistory(messageContext.getMessages());
        } else {
            this.client.setChatHistory(new ArrayList<ChatMessage>());
        }
        CompletableFuture<ChatResponseWrapper> responseCompletableFuture = this.client.chat(messageContext);
        this.nonStreamingChatSet.add(messageContext.getChatId());
        ChatResponseWrapper chatResponseWrapper = responseCompletableFuture.get(60000L, TimeUnit.MILLISECONDS);
        if (null == chatResponseWrapper) {
            log.error("Chat response is null");
            return null;
        }
        return this.generateLLMResponse(messageContext.getChatId(), chatResponseWrapper.getChatResponse(), chatResponseWrapper.getError(), chatResponseWrapper.getMessageId());
    }

    public void cancelChatStreaming(String chatId) {
        WebSocketClientAdapter websocket;
        DefaultStreamingChatResponseHandler handler = this.streamingResponseMap.remove(chatId);
        if (null != handler) {
            handler.cancel();
        }
        if (null != (websocket = CLIENT_MANAGER.removeClient(chatId))) {
            websocket.close();
        }
    }

    public void cancelChatNoStreaming(String chatId) {
        this.nonStreamingChatSet.remove(chatId);
    }

    private LLMResponse generateLLMResponse(String chatId, ChatResponse chatResponse, ErrorDetail errorMessage, String messageId) {
        if (null == chatResponse) {
            return LLMResponse.builder().chatId(chatId).messageId(messageId).errorMessage(errorMessage).build();
        }
        return new LLMResponse(chatId, chatResponse.tokenUsage(), chatResponse.aiMessage(), errorMessage, chatResponse.finishReason(), messageId);
    }

    private BaseLLMClient createLLMClient(ModelParameter modelParameter) {
        ModelProtocol modelProtocol = ModelProtocol.fromProtocol(modelParameter.getProtocol());
        this.updateModelParameter(modelParameter);
        switch (modelProtocol) {
            case OPENAI: {
                return new OpenAIClient(modelParameter);
            }
            case INNER: {
                return new InnerClient(modelParameter);
            }
            case GOOGLE_AI_GEMINI: {
                return new GoogleAiGeminiClient(modelParameter);
            }
            case ANTHROPIC: {
                return new AnthropicClient(modelParameter);
            }
            case OLLAMA: {
                return new OllamaClient(modelParameter);
            }
            case RAG: {
                return new RagLLMClient(modelParameter);
            }
        }
        log.error("Create llm client error, model provider is null");
        return null;
    }

    private void updateModelParameter(ModelParameter modelParameter) {
        CloudModelConfigPo modelConfigPo = ModelConfigStore.getInstance().getCloudModelConfigByProviderId(modelParameter.getProvider(), modelParameter.getModel());
        if (null == modelConfigPo) {
            return;
        }
        modelParameter.setTemperature(null == modelParameter.getTemperature() ? modelConfigPo.getTemperature() : modelParameter.getTemperature());
        modelParameter.setTopP(null == modelParameter.getTopP() ? modelConfigPo.getTopP() : modelParameter.getTopP());
        modelParameter.setTopK(null == modelParameter.getTopK() ? modelConfigPo.getTopK() : modelParameter.getTopK());
        modelParameter.setParallelToolCalls(ToolCallMode.supportParallelToolCall(modelConfigPo.getToolCallMode()));
    }

    @Generated
    public BaseLLMClient getClient() {
        return this.client;
    }

    @Generated
    public ConcurrentHashMap<String, ChatMemory> getConversationMemories() {
        return this.conversationMemories;
    }

    @Generated
    public ConcurrentHashMap<String, DefaultStreamingChatResponseHandler> getStreamingResponseMap() {
        return this.streamingResponseMap;
    }

    @Generated
    public Set<String> getNonStreamingChatSet() {
        return this.nonStreamingChatSet;
    }
}

