/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.codebase.llm;

import com.huawei.codegenie.infrastructure.codebase.llm.clients.AbstractLLMClient;
import com.huawei.codegenie.infrastructure.codebase.llm.clients.LLMClient;
import com.huawei.codegenie.infrastructure.enums.ModelProtocol;
import com.huawei.codegenie.infrastructure.llm.clients.base.AnthropicClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.GoogleAiGeminiClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.InnerClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.OllamaClient;
import com.huawei.codegenie.infrastructure.llm.clients.base.OpenAIClient;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import dev.langchain4j.model.chat.StreamingChatModel;
import java.util.Map;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class LLMClientManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(LLMClientManager.class);
    private static volatile LLMClientManager instance = null;
    private static final Map<ModelProtocol, ModelFactory> MODEL_PROTOCOL_MODEL_MAP = Map.of(ModelProtocol.INNER, (modelParameter, chatId, sessionId, enableThinking) -> {
        log.info("[CodeBase] Create LLM client: Inner");
        return new InnerClient(modelParameter).generateStreamingChatModel(chatId, sessionId, enableThinking);
    }, ModelProtocol.OPENAI, (modelParameter, chatId, sessionId, enableThinking) -> {
        log.info("[CodeBase] Create LLM client: OpenAI");
        return new OpenAIClient(modelParameter).generateStreamingChatModel(chatId, sessionId, enableThinking);
    }, ModelProtocol.OLLAMA, (modelParameter, chatId, sessionId, enableThinking) -> {
        log.info("[CodeBase] Create LLM client: Ollama");
        return new OllamaClient(modelParameter).generateStreamingChatModel(chatId, sessionId, enableThinking);
    }, ModelProtocol.GOOGLE_AI_GEMINI, (modelParameter, chatId, sessionId, enableThinking) -> {
        log.info("[CodeBase] Create LLM client: Google AI Gemini");
        return new GoogleAiGeminiClient(modelParameter).generateStreamingChatModel(chatId, sessionId, enableThinking);
    }, ModelProtocol.ANTHROPIC, (modelParameter, chatId, sessionId, enableThinking) -> {
        log.info("[CodeBase] Create LLM client: Anthropic");
        return new AnthropicClient(modelParameter).generateStreamingChatModel(chatId, sessionId, enableThinking);
    });

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static LLMClientManager getInstance() {
        if (instance != null) return instance;
        Class<LLMClientManager> clazz = LLMClientManager.class;
        synchronized (LLMClientManager.class) {
            if (instance != null) return instance;
            instance = new LLMClientManager();
            // ** MonitorExit[var0] (shouldn't be in output)
            return instance;
        }
    }

    public LLMClient createLLMClient(ModelParameter modelParameter, String chatId, String sessionId, boolean enableThinking) {
        ModelProtocol modelProtocol = ModelProtocol.fromProtocol(modelParameter.getProtocol());
        ModelFactory modelFactory = MODEL_PROTOCOL_MODEL_MAP.get((Object)modelProtocol);
        if (modelFactory == null) {
            log.error("[CodeBase] Create LLM client error: Unsupported model protocol");
            return null;
        }
        modelParameter.setParallelToolCalls(false);
        StreamingChatModel model = modelFactory.createModel(modelParameter, chatId, sessionId, enableThinking);
        return this.createClient(model, modelParameter, chatId, sessionId, modelProtocol == ModelProtocol.INNER);
    }

    private LLMClient createClient(final StreamingChatModel model, ModelParameter modelParameter, String chatId, String sessionId, boolean isInner) {
        if (model == null) {
            log.error("[CodeBase] Create llm client error: Model is null");
            return null;
        }
        return new AbstractLLMClient(this, modelParameter, chatId, sessionId, isInner){

            @Override
            public StreamingChatModel generateStreamingChatModel(String chatId, String sessionId) {
                return model;
            }
        };
    }

    private static interface ModelFactory {
        public StreamingChatModel createModel(ModelParameter var1, String var2, String var3, boolean var4);
    }
}

