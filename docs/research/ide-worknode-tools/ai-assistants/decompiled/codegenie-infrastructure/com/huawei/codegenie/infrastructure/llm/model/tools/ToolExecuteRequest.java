/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.llm.model.tools;

import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteStatus;
import com.intellij.openapi.project.Project;
import lombok.Generated;

public class ToolExecuteRequest {
    private Project project;
    private String agent;
    private String model;
    private String chatId;
    private String name;
    private String toolCallId;
    private String parameters;
    private ToolExecuteStatus status;
    private Boolean enableAsync;

    @Generated
    public static ToolExecuteRequestBuilder builder() {
        return new ToolExecuteRequestBuilder();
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
    public String getChatId() {
        return this.chatId;
    }

    @Generated
    public String getName() {
        return this.name;
    }

    @Generated
    public String getToolCallId() {
        return this.toolCallId;
    }

    @Generated
    public String getParameters() {
        return this.parameters;
    }

    @Generated
    public ToolExecuteStatus getStatus() {
        return this.status;
    }

    @Generated
    public Boolean getEnableAsync() {
        return this.enableAsync;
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
    public void setChatId(String chatId) {
        this.chatId = chatId;
    }

    @Generated
    public void setName(String name) {
        this.name = name;
    }

    @Generated
    public void setToolCallId(String toolCallId) {
        this.toolCallId = toolCallId;
    }

    @Generated
    public void setParameters(String parameters) {
        this.parameters = parameters;
    }

    @Generated
    public void setStatus(ToolExecuteStatus status) {
        this.status = status;
    }

    @Generated
    public void setEnableAsync(Boolean enableAsync) {
        this.enableAsync = enableAsync;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ToolExecuteRequest)) {
            return false;
        }
        ToolExecuteRequest other = (ToolExecuteRequest)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Boolean this$enableAsync = this.getEnableAsync();
        Boolean other$enableAsync = other.getEnableAsync();
        if (this$enableAsync == null ? other$enableAsync != null : !((Object)this$enableAsync).equals(other$enableAsync)) {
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
        String this$chatId = this.getChatId();
        String other$chatId = other.getChatId();
        if (this$chatId == null ? other$chatId != null : !this$chatId.equals(other$chatId)) {
            return false;
        }
        String this$name = this.getName();
        String other$name = other.getName();
        if (this$name == null ? other$name != null : !this$name.equals(other$name)) {
            return false;
        }
        String this$toolCallId = this.getToolCallId();
        String other$toolCallId = other.getToolCallId();
        if (this$toolCallId == null ? other$toolCallId != null : !this$toolCallId.equals(other$toolCallId)) {
            return false;
        }
        String this$parameters = this.getParameters();
        String other$parameters = other.getParameters();
        if (this$parameters == null ? other$parameters != null : !this$parameters.equals(other$parameters)) {
            return false;
        }
        ToolExecuteStatus this$status = this.getStatus();
        ToolExecuteStatus other$status = other.getStatus();
        return !(this$status == null ? other$status != null : !((Object)((Object)this$status)).equals((Object)other$status));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ToolExecuteRequest;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Boolean $enableAsync = this.getEnableAsync();
        result = result * 59 + ($enableAsync == null ? 43 : ((Object)$enableAsync).hashCode());
        Project $project = this.getProject();
        result = result * 59 + ($project == null ? 43 : $project.hashCode());
        String $agent = this.getAgent();
        result = result * 59 + ($agent == null ? 43 : $agent.hashCode());
        String $model = this.getModel();
        result = result * 59 + ($model == null ? 43 : $model.hashCode());
        String $chatId = this.getChatId();
        result = result * 59 + ($chatId == null ? 43 : $chatId.hashCode());
        String $name = this.getName();
        result = result * 59 + ($name == null ? 43 : $name.hashCode());
        String $toolCallId = this.getToolCallId();
        result = result * 59 + ($toolCallId == null ? 43 : $toolCallId.hashCode());
        String $parameters = this.getParameters();
        result = result * 59 + ($parameters == null ? 43 : $parameters.hashCode());
        ToolExecuteStatus $status = this.getStatus();
        result = result * 59 + ($status == null ? 43 : ((Object)((Object)$status)).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "ToolExecuteRequest(project=" + String.valueOf(this.getProject()) + ", agent=" + this.getAgent() + ", model=" + this.getModel() + ", chatId=" + this.getChatId() + ", name=" + this.getName() + ", toolCallId=" + this.getToolCallId() + ", parameters=" + this.getParameters() + ", status=" + String.valueOf((Object)this.getStatus()) + ", enableAsync=" + this.getEnableAsync() + ")";
    }

    @Generated
    public ToolExecuteRequest(Project project, String agent, String model, String chatId, String name, String toolCallId, String parameters, ToolExecuteStatus status, Boolean enableAsync) {
        this.project = project;
        this.agent = agent;
        this.model = model;
        this.chatId = chatId;
        this.name = name;
        this.toolCallId = toolCallId;
        this.parameters = parameters;
        this.status = status;
        this.enableAsync = enableAsync;
    }

    @Generated
    public static class ToolExecuteRequestBuilder {
        @Generated
        private Project project;
        @Generated
        private String agent;
        @Generated
        private String model;
        @Generated
        private String chatId;
        @Generated
        private String name;
        @Generated
        private String toolCallId;
        @Generated
        private String parameters;
        @Generated
        private ToolExecuteStatus status;
        @Generated
        private Boolean enableAsync;

        @Generated
        ToolExecuteRequestBuilder() {
        }

        @Generated
        public ToolExecuteRequestBuilder project(Project project) {
            this.project = project;
            return this;
        }

        @Generated
        public ToolExecuteRequestBuilder agent(String agent) {
            this.agent = agent;
            return this;
        }

        @Generated
        public ToolExecuteRequestBuilder model(String model) {
            this.model = model;
            return this;
        }

        @Generated
        public ToolExecuteRequestBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public ToolExecuteRequestBuilder name(String name) {
            this.name = name;
            return this;
        }

        @Generated
        public ToolExecuteRequestBuilder toolCallId(String toolCallId) {
            this.toolCallId = toolCallId;
            return this;
        }

        @Generated
        public ToolExecuteRequestBuilder parameters(String parameters) {
            this.parameters = parameters;
            return this;
        }

        @Generated
        public ToolExecuteRequestBuilder status(ToolExecuteStatus status) {
            this.status = status;
            return this;
        }

        @Generated
        public ToolExecuteRequestBuilder enableAsync(Boolean enableAsync) {
            this.enableAsync = enableAsync;
            return this;
        }

        @Generated
        public ToolExecuteRequest build() {
            return new ToolExecuteRequest(this.project, this.agent, this.model, this.chatId, this.name, this.toolCallId, this.parameters, this.status, this.enableAsync);
        }

        @Generated
        public String toString() {
            return "ToolExecuteRequest.ToolExecuteRequestBuilder(project=" + String.valueOf(this.project) + ", agent=" + this.agent + ", model=" + this.model + ", chatId=" + this.chatId + ", name=" + this.name + ", toolCallId=" + this.toolCallId + ", parameters=" + this.parameters + ", status=" + String.valueOf((Object)this.status) + ", enableAsync=" + this.enableAsync + ")";
        }
    }
}

