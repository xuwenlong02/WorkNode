/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.llm.model.tools;

import com.alibaba.fastjson2.annotation.JSONField;
import com.intellij.openapi.project.Project;
import lombok.Generated;

public class ToolInvokeRequest {
    @JSONField(name="project", serialize=false)
    private Project project;
    @JSONField(name="agent")
    private String agent;
    @JSONField(name="model")
    private String model;
    @JSONField(name="chat_id")
    private String chatId;
    @JSONField(name="name")
    private String name;
    @JSONField(name="tool_call_id")
    private String toolCallId;
    @JSONField(name="parameters")
    private String parameters;
    @JSONField(name="confirm_execute")
    private Boolean confirmExecute;
    @JSONField(name="result_type")
    private String resultType;

    @Generated
    ToolInvokeRequest(Project project, String agent, String model, String chatId, String name, String toolCallId, String parameters, Boolean confirmExecute, String resultType) {
        this.project = project;
        this.agent = agent;
        this.model = model;
        this.chatId = chatId;
        this.name = name;
        this.toolCallId = toolCallId;
        this.parameters = parameters;
        this.confirmExecute = confirmExecute;
        this.resultType = resultType;
    }

    @Generated
    public static ToolInvokeRequestBuilder builder() {
        return new ToolInvokeRequestBuilder();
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
    public Boolean getConfirmExecute() {
        return this.confirmExecute;
    }

    @Generated
    public String getResultType() {
        return this.resultType;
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
    public void setConfirmExecute(Boolean confirmExecute) {
        this.confirmExecute = confirmExecute;
    }

    @Generated
    public void setResultType(String resultType) {
        this.resultType = resultType;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ToolInvokeRequest)) {
            return false;
        }
        ToolInvokeRequest other = (ToolInvokeRequest)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Boolean this$confirmExecute = this.getConfirmExecute();
        Boolean other$confirmExecute = other.getConfirmExecute();
        if (this$confirmExecute == null ? other$confirmExecute != null : !((Object)this$confirmExecute).equals(other$confirmExecute)) {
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
        String this$resultType = this.getResultType();
        String other$resultType = other.getResultType();
        return !(this$resultType == null ? other$resultType != null : !this$resultType.equals(other$resultType));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ToolInvokeRequest;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Boolean $confirmExecute = this.getConfirmExecute();
        result = result * 59 + ($confirmExecute == null ? 43 : ((Object)$confirmExecute).hashCode());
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
        String $resultType = this.getResultType();
        result = result * 59 + ($resultType == null ? 43 : $resultType.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "ToolInvokeRequest(project=" + String.valueOf(this.getProject()) + ", agent=" + this.getAgent() + ", model=" + this.getModel() + ", chatId=" + this.getChatId() + ", name=" + this.getName() + ", toolCallId=" + this.getToolCallId() + ", parameters=" + this.getParameters() + ", confirmExecute=" + this.getConfirmExecute() + ", resultType=" + this.getResultType() + ")";
    }

    @Generated
    public static class ToolInvokeRequestBuilder {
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
        private Boolean confirmExecute;
        @Generated
        private String resultType;

        @Generated
        ToolInvokeRequestBuilder() {
        }

        @Generated
        public ToolInvokeRequestBuilder project(Project project) {
            this.project = project;
            return this;
        }

        @Generated
        public ToolInvokeRequestBuilder agent(String agent) {
            this.agent = agent;
            return this;
        }

        @Generated
        public ToolInvokeRequestBuilder model(String model) {
            this.model = model;
            return this;
        }

        @Generated
        public ToolInvokeRequestBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public ToolInvokeRequestBuilder name(String name) {
            this.name = name;
            return this;
        }

        @Generated
        public ToolInvokeRequestBuilder toolCallId(String toolCallId) {
            this.toolCallId = toolCallId;
            return this;
        }

        @Generated
        public ToolInvokeRequestBuilder parameters(String parameters) {
            this.parameters = parameters;
            return this;
        }

        @Generated
        public ToolInvokeRequestBuilder confirmExecute(Boolean confirmExecute) {
            this.confirmExecute = confirmExecute;
            return this;
        }

        @Generated
        public ToolInvokeRequestBuilder resultType(String resultType) {
            this.resultType = resultType;
            return this;
        }

        @Generated
        public ToolInvokeRequest build() {
            return new ToolInvokeRequest(this.project, this.agent, this.model, this.chatId, this.name, this.toolCallId, this.parameters, this.confirmExecute, this.resultType);
        }

        @Generated
        public String toString() {
            return "ToolInvokeRequest.ToolInvokeRequestBuilder(project=" + String.valueOf(this.project) + ", agent=" + this.agent + ", model=" + this.model + ", chatId=" + this.chatId + ", name=" + this.name + ", toolCallId=" + this.toolCallId + ", parameters=" + this.parameters + ", confirmExecute=" + this.confirmExecute + ", resultType=" + this.resultType + ")";
        }
    }
}

