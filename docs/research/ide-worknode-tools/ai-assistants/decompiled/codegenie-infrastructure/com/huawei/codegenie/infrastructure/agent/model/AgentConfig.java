/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.agent.model;

import com.alibaba.fastjson2.annotation.JSONField;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.intellij.openapi.project.Project;
import java.util.List;
import lombok.Generated;

public class AgentConfig {
    @JSONField(serialize=false)
    private Project project;
    private String agent;
    private String model;
    private String type;
    @JSONField(name="token_upper_limit")
    private String tokenUpperLimit;
    private ModelParameter modelParameter;
    private List<String> tools;
    @JSONField(name="mcp_servers")
    private List<String> mcpServers;
    private String prompt;
    @JSONField(name="chat_id")
    private String chatId;
    private String description;
    private List<AgentConfig> subAgentConfigs;
    private Boolean needPersistStore;

    @Generated
    AgentConfig(Project project, String agent, String model, String type, String tokenUpperLimit, ModelParameter modelParameter, List<String> tools, List<String> mcpServers, String prompt, String chatId, String description, List<AgentConfig> subAgentConfigs, Boolean needPersistStore) {
        this.project = project;
        this.agent = agent;
        this.model = model;
        this.type = type;
        this.tokenUpperLimit = tokenUpperLimit;
        this.modelParameter = modelParameter;
        this.tools = tools;
        this.mcpServers = mcpServers;
        this.prompt = prompt;
        this.chatId = chatId;
        this.description = description;
        this.subAgentConfigs = subAgentConfigs;
        this.needPersistStore = needPersistStore;
    }

    @Generated
    public static AgentConfigBuilder builder() {
        return new AgentConfigBuilder();
    }

    @Generated
    public Project getProject() {
        return this.project;
    }

    @Generated
    public String getAgent() {
        return this.agent;
    }

    @Generated
    public String getModel() {
        return this.model;
    }

    @Generated
    public String getType() {
        return this.type;
    }

    @Generated
    public String getTokenUpperLimit() {
        return this.tokenUpperLimit;
    }

    @Generated
    public ModelParameter getModelParameter() {
        return this.modelParameter;
    }

    @Generated
    public List<String> getTools() {
        return this.tools;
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
    public String getChatId() {
        return this.chatId;
    }

    @Generated
    public String getDescription() {
        return this.description;
    }

    @Generated
    public List<AgentConfig> getSubAgentConfigs() {
        return this.subAgentConfigs;
    }

    @Generated
    public Boolean getNeedPersistStore() {
        return this.needPersistStore;
    }

    @Generated
    public void setProject(Project project) {
        this.project = project;
    }

    @Generated
    public void setAgent(String agent) {
        this.agent = agent;
    }

    @Generated
    public void setModel(String model) {
        this.model = model;
    }

    @Generated
    public void setType(String type) {
        this.type = type;
    }

    @Generated
    public void setTokenUpperLimit(String tokenUpperLimit) {
        this.tokenUpperLimit = tokenUpperLimit;
    }

    @Generated
    public void setModelParameter(ModelParameter modelParameter) {
        this.modelParameter = modelParameter;
    }

    @Generated
    public void setTools(List<String> tools) {
        this.tools = tools;
    }

    @Generated
    public void setMcpServers(List<String> mcpServers) {
        this.mcpServers = mcpServers;
    }

    @Generated
    public void setPrompt(String prompt) {
        this.prompt = prompt;
    }

    @Generated
    public void setChatId(String chatId) {
        this.chatId = chatId;
    }

    @Generated
    public void setDescription(String description) {
        this.description = description;
    }

    @Generated
    public void setSubAgentConfigs(List<AgentConfig> subAgentConfigs) {
        this.subAgentConfigs = subAgentConfigs;
    }

    @Generated
    public void setNeedPersistStore(Boolean needPersistStore) {
        this.needPersistStore = needPersistStore;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof AgentConfig)) {
            return false;
        }
        AgentConfig other = (AgentConfig)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Boolean this$needPersistStore = this.getNeedPersistStore();
        Boolean other$needPersistStore = other.getNeedPersistStore();
        if (this$needPersistStore == null ? other$needPersistStore != null : !((Object)this$needPersistStore).equals(other$needPersistStore)) {
            return false;
        }
        Project this$project = this.getProject();
        Project other$project = other.getProject();
        if (this$project == null ? other$project != null : !this$project.equals(other$project)) {
            return false;
        }
        String this$agent = this.getAgent();
        String other$agent = other.getAgent();
        if (this$agent == null ? other$agent != null : !this$agent.equals(other$agent)) {
            return false;
        }
        String this$model = this.getModel();
        String other$model = other.getModel();
        if (this$model == null ? other$model != null : !this$model.equals(other$model)) {
            return false;
        }
        String this$type = this.getType();
        String other$type = other.getType();
        if (this$type == null ? other$type != null : !this$type.equals(other$type)) {
            return false;
        }
        String this$tokenUpperLimit = this.getTokenUpperLimit();
        String other$tokenUpperLimit = other.getTokenUpperLimit();
        if (this$tokenUpperLimit == null ? other$tokenUpperLimit != null : !this$tokenUpperLimit.equals(other$tokenUpperLimit)) {
            return false;
        }
        ModelParameter this$modelParameter = this.getModelParameter();
        ModelParameter other$modelParameter = other.getModelParameter();
        if (this$modelParameter == null ? other$modelParameter != null : !((Object)this$modelParameter).equals(other$modelParameter)) {
            return false;
        }
        List<String> this$tools = this.getTools();
        List<String> other$tools = other.getTools();
        if (this$tools == null ? other$tools != null : !((Object)this$tools).equals(other$tools)) {
            return false;
        }
        List<String> this$mcpServers = this.getMcpServers();
        List<String> other$mcpServers = other.getMcpServers();
        if (this$mcpServers == null ? other$mcpServers != null : !((Object)this$mcpServers).equals(other$mcpServers)) {
            return false;
        }
        String this$prompt = this.getPrompt();
        String other$prompt = other.getPrompt();
        if (this$prompt == null ? other$prompt != null : !this$prompt.equals(other$prompt)) {
            return false;
        }
        String this$chatId = this.getChatId();
        String other$chatId = other.getChatId();
        if (this$chatId == null ? other$chatId != null : !this$chatId.equals(other$chatId)) {
            return false;
        }
        String this$description = this.getDescription();
        String other$description = other.getDescription();
        if (this$description == null ? other$description != null : !this$description.equals(other$description)) {
            return false;
        }
        List<AgentConfig> this$subAgentConfigs = this.getSubAgentConfigs();
        List<AgentConfig> other$subAgentConfigs = other.getSubAgentConfigs();
        return !(this$subAgentConfigs == null ? other$subAgentConfigs != null : !((Object)this$subAgentConfigs).equals(other$subAgentConfigs));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof AgentConfig;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Boolean $needPersistStore = this.getNeedPersistStore();
        result = result * 59 + ($needPersistStore == null ? 43 : ((Object)$needPersistStore).hashCode());
        Project $project = this.getProject();
        result = result * 59 + ($project == null ? 43 : $project.hashCode());
        String $agent = this.getAgent();
        result = result * 59 + ($agent == null ? 43 : $agent.hashCode());
        String $model = this.getModel();
        result = result * 59 + ($model == null ? 43 : $model.hashCode());
        String $type = this.getType();
        result = result * 59 + ($type == null ? 43 : $type.hashCode());
        String $tokenUpperLimit = this.getTokenUpperLimit();
        result = result * 59 + ($tokenUpperLimit == null ? 43 : $tokenUpperLimit.hashCode());
        ModelParameter $modelParameter = this.getModelParameter();
        result = result * 59 + ($modelParameter == null ? 43 : ((Object)$modelParameter).hashCode());
        List<String> $tools = this.getTools();
        result = result * 59 + ($tools == null ? 43 : ((Object)$tools).hashCode());
        List<String> $mcpServers = this.getMcpServers();
        result = result * 59 + ($mcpServers == null ? 43 : ((Object)$mcpServers).hashCode());
        String $prompt = this.getPrompt();
        result = result * 59 + ($prompt == null ? 43 : $prompt.hashCode());
        String $chatId = this.getChatId();
        result = result * 59 + ($chatId == null ? 43 : $chatId.hashCode());
        String $description = this.getDescription();
        result = result * 59 + ($description == null ? 43 : $description.hashCode());
        List<AgentConfig> $subAgentConfigs = this.getSubAgentConfigs();
        result = result * 59 + ($subAgentConfigs == null ? 43 : ((Object)$subAgentConfigs).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "AgentConfig(project=" + String.valueOf(this.getProject()) + ", agent=" + this.getAgent() + ", model=" + this.getModel() + ", type=" + this.getType() + ", tokenUpperLimit=" + this.getTokenUpperLimit() + ", modelParameter=" + String.valueOf(this.getModelParameter()) + ", tools=" + String.valueOf(this.getTools()) + ", mcpServers=" + String.valueOf(this.getMcpServers()) + ", prompt=" + this.getPrompt() + ", chatId=" + this.getChatId() + ", description=" + this.getDescription() + ", subAgentConfigs=" + String.valueOf(this.getSubAgentConfigs()) + ", needPersistStore=" + this.getNeedPersistStore() + ")";
    }

    @Generated
    public static class AgentConfigBuilder {
        @Generated
        private Project project;
        @Generated
        private String agent;
        @Generated
        private String model;
        @Generated
        private String type;
        @Generated
        private String tokenUpperLimit;
        @Generated
        private ModelParameter modelParameter;
        @Generated
        private List<String> tools;
        @Generated
        private List<String> mcpServers;
        @Generated
        private String prompt;
        @Generated
        private String chatId;
        @Generated
        private String description;
        @Generated
        private List<AgentConfig> subAgentConfigs;
        @Generated
        private Boolean needPersistStore;

        @Generated
        AgentConfigBuilder() {
        }

        @Generated
        public AgentConfigBuilder project(Project project) {
            this.project = project;
            return this;
        }

        @Generated
        public AgentConfigBuilder agent(String agent) {
            this.agent = agent;
            return this;
        }

        @Generated
        public AgentConfigBuilder model(String model) {
            this.model = model;
            return this;
        }

        @Generated
        public AgentConfigBuilder type(String type) {
            this.type = type;
            return this;
        }

        @Generated
        public AgentConfigBuilder tokenUpperLimit(String tokenUpperLimit) {
            this.tokenUpperLimit = tokenUpperLimit;
            return this;
        }

        @Generated
        public AgentConfigBuilder modelParameter(ModelParameter modelParameter) {
            this.modelParameter = modelParameter;
            return this;
        }

        @Generated
        public AgentConfigBuilder tools(List<String> tools) {
            this.tools = tools;
            return this;
        }

        @Generated
        public AgentConfigBuilder mcpServers(List<String> mcpServers) {
            this.mcpServers = mcpServers;
            return this;
        }

        @Generated
        public AgentConfigBuilder prompt(String prompt) {
            this.prompt = prompt;
            return this;
        }

        @Generated
        public AgentConfigBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public AgentConfigBuilder description(String description) {
            this.description = description;
            return this;
        }

        @Generated
        public AgentConfigBuilder subAgentConfigs(List<AgentConfig> subAgentConfigs) {
            this.subAgentConfigs = subAgentConfigs;
            return this;
        }

        @Generated
        public AgentConfigBuilder needPersistStore(Boolean needPersistStore) {
            this.needPersistStore = needPersistStore;
            return this;
        }

        @Generated
        public AgentConfig build() {
            return new AgentConfig(this.project, this.agent, this.model, this.type, this.tokenUpperLimit, this.modelParameter, this.tools, this.mcpServers, this.prompt, this.chatId, this.description, this.subAgentConfigs, this.needPersistStore);
        }

        @Generated
        public String toString() {
            return "AgentConfig.AgentConfigBuilder(project=" + String.valueOf(this.project) + ", agent=" + this.agent + ", model=" + this.model + ", type=" + this.type + ", tokenUpperLimit=" + this.tokenUpperLimit + ", modelParameter=" + String.valueOf(this.modelParameter) + ", tools=" + String.valueOf(this.tools) + ", mcpServers=" + String.valueOf(this.mcpServers) + ", prompt=" + this.prompt + ", chatId=" + this.chatId + ", description=" + this.description + ", subAgentConfigs=" + String.valueOf(this.subAgentConfigs) + ", needPersistStore=" + this.needPersistStore + ")";
        }
    }
}

