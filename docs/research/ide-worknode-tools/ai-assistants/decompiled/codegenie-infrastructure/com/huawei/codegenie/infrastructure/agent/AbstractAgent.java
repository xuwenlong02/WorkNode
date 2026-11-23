/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  dev.langchain4j.memory.ChatMemory
 *  dev.langchain4j.model.input.PromptTemplate
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.agent;

import com.huawei.codegenie.infrastructure.agent.BaseAgent;
import com.huawei.codegenie.infrastructure.agent.model.AgentConfig;
import com.huawei.codegenie.infrastructure.agent.model.AgentContext;
import com.huawei.codegenie.infrastructure.agent.model.AgentContextParam;
import com.huawei.codegenie.infrastructure.agent.model.AgentExecutionState;
import com.huawei.codegenie.infrastructure.agentic.executor.AgentExecutor;
import com.huawei.codegenie.infrastructure.enums.AgentType;
import com.huawei.codegenie.infrastructure.llm.LLMService;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.memorysystem.core.langchain4j.LongTermChatMemory;
import com.intellij.openapi.project.Project;
import dev.langchain4j.memory.ChatMemory;
import dev.langchain4j.model.input.PromptTemplate;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public abstract class AbstractAgent
implements BaseAgent {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(AbstractAgent.class);
    protected final Project project;
    protected final String name;
    protected final LLMService llmService;
    protected final ModelParameter modelParameter;
    protected List<String> agentTools;
    protected final List<String> mcpServers;
    protected String prompt;
    protected AgentType type;
    protected AgentExecutor agentExecutor;
    protected String description;

    protected AbstractAgent(AgentConfig agentConfig) {
        this.project = agentConfig.getProject();
        this.name = agentConfig.getAgent();
        this.llmService = new LLMService(agentConfig.getModelParameter());
        this.modelParameter = agentConfig.getModelParameter();
        this.mcpServers = agentConfig.getMcpServers();
        this.agentTools = agentConfig.getTools();
        this.prompt = agentConfig.getPrompt();
        this.description = agentConfig.getDescription();
        this.type = AgentType.fromType(agentConfig.getType());
    }

    @Override
    public AgentContext executeTask(AgentContext context) {
        if (null == this.agentExecutor) {
            this.initializeAgentExecutor();
        }
        AgentContext executedContext = this.agentExecutor.executeTask(context);
        ChatMemory chatMemory = context.getChatMemory();
        if (chatMemory instanceof LongTermChatMemory) {
            LongTermChatMemory longTermChatMemory = (LongTermChatMemory)chatMemory;
            longTermChatMemory.asyncGenerate();
        }
        return executedContext;
    }

    @Override
    public AgentContext createTask(String chatId, Boolean needPersistStore) {
        AgentContext context;
        AgentContextParam agentContextParam = AgentContextParam.builder().needPersistStore(needPersistStore).agentType(this.type).project(this.project).llmService(this.llmService).modelParameter(this.modelParameter).build();
        if (null == chatId) {
            agentContextParam.setChatId(UUID.randomUUID().toString().replace("-", ""));
            context = AgentContext.initAgentContext(agentContextParam);
        } else {
            agentContextParam.setChatId(chatId);
            context = AgentContext.initAgentContext(agentContextParam);
            context.setAgentExecutionState(AgentExecutionState.CHAT);
        }
        context.writeState("systemPromptTemplate", StringUtils.isNotEmpty((CharSequence)this.prompt) ? PromptTemplate.from((String)this.prompt) : null);
        return context;
    }

    @Override
    public void cancelStreamingChat(AgentContext context) {
        ChatMemory chatMemory;
        if (null == this.agentExecutor) {
            this.initializeAgentExecutor();
        }
        if ((chatMemory = context.getChatMemory()) instanceof LongTermChatMemory) {
            LongTermChatMemory longTermChatMemory = (LongTermChatMemory)chatMemory;
            longTermChatMemory.stopMemory();
        }
        context.setAgentExecutionState(AgentExecutionState.USER_CANCELED);
        this.agentExecutor.cancelStreamingChat(context.getChatId());
    }

    @Override
    public String name() {
        return this.name;
    }

    @Override
    public String description() {
        return this.description;
    }

    protected void checkNeedRetrieve(AgentContext context) {
        boolean needRetrieve = CollectionUtils.isNotEmpty(context.getRetrievedFiles()) || CollectionUtils.isNotEmpty(context.getRetrievedKnowledgeBases());
        context.setNeedRetrieve(needRetrieve);
    }

    protected void addToolIfAbsent(String toolName) {
        if (StringUtils.isEmpty((CharSequence)toolName)) {
            return;
        }
        if (this.agentTools == null) {
            this.agentTools = new ArrayList<String>();
        }
        if (!this.agentTools.contains(toolName)) {
            this.agentTools.add(toolName);
        }
    }

    private void initializeAgentExecutor() {
        this.agentExecutor = new AgentExecutor(this);
    }

    @Generated
    public Project getProject() {
        return this.project;
    }

    @Generated
    public String getName() {
        return this.name;
    }

    @Generated
    public LLMService getLlmService() {
        return this.llmService;
    }

    @Generated
    public ModelParameter getModelParameter() {
        return this.modelParameter;
    }

    @Generated
    public List<String> getAgentTools() {
        return this.agentTools;
    }

    @Generated
    public List<String> getMcpServers() {
        return this.mcpServers;
    }

    @Generated
    public String getPrompt() {
        return this.prompt;
    }

    @Generated
    public AgentType getType() {
        return this.type;
    }

    @Generated
    public AgentExecutor getAgentExecutor() {
        return this.agentExecutor;
    }

    @Generated
    public String getDescription() {
        return this.description;
    }
}

