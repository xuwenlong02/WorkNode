/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  dev.langchain4j.memory.ChatMemory
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.llm.model.tools;

import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteStatus;
import com.intellij.openapi.project.Project;
import dev.langchain4j.memory.ChatMemory;
import lombok.Generated;

public class ToolCallBackEventRequest {
    private Project project;
    private String chatId;
    private String sessionId;
    private String name;
    private String toolCallId;
    private String parameters;
    private ChatMemory chatMemory;
    private ToolExecuteStatus status;
    private boolean innerModel;

    @Generated
    ToolCallBackEventRequest(Project project, String chatId, String sessionId, String name, String toolCallId, String parameters, ChatMemory chatMemory, ToolExecuteStatus status, boolean innerModel) {
        this.project = project;
        this.chatId = chatId;
        this.sessionId = sessionId;
        this.name = name;
        this.toolCallId = toolCallId;
        this.parameters = parameters;
        this.chatMemory = chatMemory;
        this.status = status;
        this.innerModel = innerModel;
    }

    @Generated
    public static ToolCallBackEventRequestBuilder builder() {
        return new ToolCallBackEventRequestBuilder();
    }

    @Generated
    public Project getProject() {
        return this.project;
    }

    @Generated
    public String getChatId() {
        return this.chatId;
    }

    @Generated
    public String getSessionId() {
        return this.sessionId;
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
    public ChatMemory getChatMemory() {
        return this.chatMemory;
    }

    @Generated
    public ToolExecuteStatus getStatus() {
        return this.status;
    }

    @Generated
    public boolean isInnerModel() {
        return this.innerModel;
    }

    @Generated
    public void setProject(Project project) {
        this.project = project;
    }

    @Generated
    public void setChatId(String chatId) {
        this.chatId = chatId;
    }

    @Generated
    public void setSessionId(String sessionId) {
        this.sessionId = sessionId;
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
    public void setChatMemory(ChatMemory chatMemory) {
        this.chatMemory = chatMemory;
    }

    @Generated
    public void setStatus(ToolExecuteStatus status) {
        this.status = status;
    }

    @Generated
    public void setInnerModel(boolean innerModel) {
        this.innerModel = innerModel;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ToolCallBackEventRequest)) {
            return false;
        }
        ToolCallBackEventRequest other = (ToolCallBackEventRequest)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.isInnerModel() != other.isInnerModel()) {
            return false;
        }
        Project this$project = this.getProject();
        Project other$project = other.getProject();
        if (this$project == null ? other$project != null : !this$project.equals(other$project)) {
            return false;
        }
        String this$chatId = this.getChatId();
        String other$chatId = other.getChatId();
        if (this$chatId == null ? other$chatId != null : !this$chatId.equals(other$chatId)) {
            return false;
        }
        String this$sessionId = this.getSessionId();
        String other$sessionId = other.getSessionId();
        if (this$sessionId == null ? other$sessionId != null : !this$sessionId.equals(other$sessionId)) {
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
        ChatMemory this$chatMemory = this.getChatMemory();
        ChatMemory other$chatMemory = other.getChatMemory();
        if (this$chatMemory == null ? other$chatMemory != null : !this$chatMemory.equals(other$chatMemory)) {
            return false;
        }
        ToolExecuteStatus this$status = this.getStatus();
        ToolExecuteStatus other$status = other.getStatus();
        return !(this$status == null ? other$status != null : !((Object)((Object)this$status)).equals((Object)other$status));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ToolCallBackEventRequest;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        result = result * 59 + (this.isInnerModel() ? 79 : 97);
        Project $project = this.getProject();
        result = result * 59 + ($project == null ? 43 : $project.hashCode());
        String $chatId = this.getChatId();
        result = result * 59 + ($chatId == null ? 43 : $chatId.hashCode());
        String $sessionId = this.getSessionId();
        result = result * 59 + ($sessionId == null ? 43 : $sessionId.hashCode());
        String $name = this.getName();
        result = result * 59 + ($name == null ? 43 : $name.hashCode());
        String $toolCallId = this.getToolCallId();
        result = result * 59 + ($toolCallId == null ? 43 : $toolCallId.hashCode());
        String $parameters = this.getParameters();
        result = result * 59 + ($parameters == null ? 43 : $parameters.hashCode());
        ChatMemory $chatMemory = this.getChatMemory();
        result = result * 59 + ($chatMemory == null ? 43 : $chatMemory.hashCode());
        ToolExecuteStatus $status = this.getStatus();
        result = result * 59 + ($status == null ? 43 : ((Object)((Object)$status)).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "ToolCallBackEventRequest(project=" + String.valueOf(this.getProject()) + ", chatId=" + this.getChatId() + ", sessionId=" + this.getSessionId() + ", name=" + this.getName() + ", toolCallId=" + this.getToolCallId() + ", parameters=" + this.getParameters() + ", chatMemory=" + String.valueOf(this.getChatMemory()) + ", status=" + String.valueOf((Object)this.getStatus()) + ", innerModel=" + this.isInnerModel() + ")";
    }

    @Generated
    public static class ToolCallBackEventRequestBuilder {
        @Generated
        private Project project;
        @Generated
        private String chatId;
        @Generated
        private String sessionId;
        @Generated
        private String name;
        @Generated
        private String toolCallId;
        @Generated
        private String parameters;
        @Generated
        private ChatMemory chatMemory;
        @Generated
        private ToolExecuteStatus status;
        @Generated
        private boolean innerModel;

        @Generated
        ToolCallBackEventRequestBuilder() {
        }

        @Generated
        public ToolCallBackEventRequestBuilder project(Project project) {
            this.project = project;
            return this;
        }

        @Generated
        public ToolCallBackEventRequestBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public ToolCallBackEventRequestBuilder sessionId(String sessionId) {
            this.sessionId = sessionId;
            return this;
        }

        @Generated
        public ToolCallBackEventRequestBuilder name(String name) {
            this.name = name;
            return this;
        }

        @Generated
        public ToolCallBackEventRequestBuilder toolCallId(String toolCallId) {
            this.toolCallId = toolCallId;
            return this;
        }

        @Generated
        public ToolCallBackEventRequestBuilder parameters(String parameters) {
            this.parameters = parameters;
            return this;
        }

        @Generated
        public ToolCallBackEventRequestBuilder chatMemory(ChatMemory chatMemory) {
            this.chatMemory = chatMemory;
            return this;
        }

        @Generated
        public ToolCallBackEventRequestBuilder status(ToolExecuteStatus status) {
            this.status = status;
            return this;
        }

        @Generated
        public ToolCallBackEventRequestBuilder innerModel(boolean innerModel) {
            this.innerModel = innerModel;
            return this;
        }

        @Generated
        public ToolCallBackEventRequest build() {
            return new ToolCallBackEventRequest(this.project, this.chatId, this.sessionId, this.name, this.toolCallId, this.parameters, this.chatMemory, this.status, this.innerModel);
        }

        @Generated
        public String toString() {
            return "ToolCallBackEventRequest.ToolCallBackEventRequestBuilder(project=" + String.valueOf(this.project) + ", chatId=" + this.chatId + ", sessionId=" + this.sessionId + ", name=" + this.name + ", toolCallId=" + this.toolCallId + ", parameters=" + this.parameters + ", chatMemory=" + String.valueOf(this.chatMemory) + ", status=" + String.valueOf((Object)this.status) + ", innerModel=" + this.innerModel + ")";
        }
    }
}

