/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.agent.model;

import com.huawei.codegenie.infrastructure.enums.AgentType;
import com.huawei.codegenie.infrastructure.llm.LLMService;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.intellij.openapi.project.Project;
import lombok.Generated;

public class AgentContextParam {
    private String chatId;
    private Boolean needPersistStore;
    private AgentType agentType;
    private Project project;
    private LLMService llmService;
    private ModelParameter modelParameter;

    @Generated
    AgentContextParam(String chatId, Boolean needPersistStore, AgentType agentType, Project project, LLMService llmService, ModelParameter modelParameter) {
        this.chatId = chatId;
        this.needPersistStore = needPersistStore;
        this.agentType = agentType;
        this.project = project;
        this.llmService = llmService;
        this.modelParameter = modelParameter;
    }

    @Generated
    public static AgentContextParamBuilder builder() {
        return new AgentContextParamBuilder();
    }

    @Generated
    public void setChatId(String chatId) {
        this.chatId = chatId;
    }

    @Generated
    public void setNeedPersistStore(Boolean needPersistStore) {
        this.needPersistStore = needPersistStore;
    }

    @Generated
    public void setAgentType(AgentType agentType) {
        this.agentType = agentType;
    }

    @Generated
    public void setProject(Project project) {
        this.project = project;
    }

    @Generated
    public void setLlmService(LLMService llmService) {
        this.llmService = llmService;
    }

    @Generated
    public void setModelParameter(ModelParameter modelParameter) {
        this.modelParameter = modelParameter;
    }

    @Generated
    public String getChatId() {
        return this.chatId;
    }

    @Generated
    public Boolean getNeedPersistStore() {
        return this.needPersistStore;
    }

    @Generated
    public AgentType getAgentType() {
        return this.agentType;
    }

    @Generated
    public Project getProject() {
        return this.project;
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
    public static class AgentContextParamBuilder {
        @Generated
        private String chatId;
        @Generated
        private Boolean needPersistStore;
        @Generated
        private AgentType agentType;
        @Generated
        private Project project;
        @Generated
        private LLMService llmService;
        @Generated
        private ModelParameter modelParameter;

        @Generated
        AgentContextParamBuilder() {
        }

        @Generated
        public AgentContextParamBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public AgentContextParamBuilder needPersistStore(Boolean needPersistStore) {
            this.needPersistStore = needPersistStore;
            return this;
        }

        @Generated
        public AgentContextParamBuilder agentType(AgentType agentType) {
            this.agentType = agentType;
            return this;
        }

        @Generated
        public AgentContextParamBuilder project(Project project) {
            this.project = project;
            return this;
        }

        @Generated
        public AgentContextParamBuilder llmService(LLMService llmService) {
            this.llmService = llmService;
            return this;
        }

        @Generated
        public AgentContextParamBuilder modelParameter(ModelParameter modelParameter) {
            this.modelParameter = modelParameter;
            return this;
        }

        @Generated
        public AgentContextParam build() {
            return new AgentContextParam(this.chatId, this.needPersistStore, this.agentType, this.project, this.llmService, this.modelParameter);
        }

        @Generated
        public String toString() {
            return "AgentContextParam.AgentContextParamBuilder(chatId=" + this.chatId + ", needPersistStore=" + this.needPersistStore + ", agentType=" + String.valueOf((Object)this.agentType) + ", project=" + String.valueOf(this.project) + ", llmService=" + String.valueOf(this.llmService) + ", modelParameter=" + String.valueOf(this.modelParameter) + ")";
        }
    }
}

