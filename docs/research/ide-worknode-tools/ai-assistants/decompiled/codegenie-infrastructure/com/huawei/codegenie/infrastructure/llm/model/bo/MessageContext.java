/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  com.intellij.openapi.project.Project
 *  dev.langchain4j.agent.tool.ToolSpecification
 *  dev.langchain4j.data.message.ChatMessage
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.llm.model.bo;

import com.alibaba.fastjson2.annotation.JSONField;
import com.huawei.codegenie.infrastructure.agent.chat.model.ImageInfo;
import com.huawei.codegenie.infrastructure.enums.AgentType;
import com.intellij.openapi.project.Project;
import dev.langchain4j.agent.tool.ToolSpecification;
import dev.langchain4j.data.message.ChatMessage;
import java.util.List;
import lombok.Generated;

public class MessageContext {
    private final Project project;
    private final String model;
    private final String chatId;
    private final String sessionId;
    private final String snapshotQuestion;
    private final boolean snapshotTool;
    private final String messageId;
    @JSONField(name="sub_agent_id")
    private final String subAgentId;
    private final List<ToolSpecification> toolList;
    private final boolean reuseHistory;
    private List<ChatMessage> messages;
    private Boolean enableThinking;
    private ImageInfo imageInput;
    private AgentType agentType;
    private Integer finalAnswerMinLength;
    private boolean askEnhancement;
    private boolean enableCodeCheck;

    @Generated
    MessageContext(Project project, String model, String chatId, String sessionId, String snapshotQuestion, boolean snapshotTool, String messageId, String subAgentId, List<ToolSpecification> toolList, boolean reuseHistory, List<ChatMessage> messages, Boolean enableThinking, ImageInfo imageInput, AgentType agentType, Integer finalAnswerMinLength, boolean askEnhancement, boolean enableCodeCheck) {
        this.project = project;
        this.model = model;
        this.chatId = chatId;
        this.sessionId = sessionId;
        this.snapshotQuestion = snapshotQuestion;
        this.snapshotTool = snapshotTool;
        this.messageId = messageId;
        this.subAgentId = subAgentId;
        this.toolList = toolList;
        this.reuseHistory = reuseHistory;
        this.messages = messages;
        this.enableThinking = enableThinking;
        this.imageInput = imageInput;
        this.agentType = agentType;
        this.finalAnswerMinLength = finalAnswerMinLength;
        this.askEnhancement = askEnhancement;
        this.enableCodeCheck = enableCodeCheck;
    }

    @Generated
    public static MessageContextBuilder builder() {
        return new MessageContextBuilder();
    }

    @Generated
    public Project getProject() {
        return this.project;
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
    public String getSessionId() {
        return this.sessionId;
    }

    @Generated
    public String getSnapshotQuestion() {
        return this.snapshotQuestion;
    }

    @Generated
    public boolean isSnapshotTool() {
        return this.snapshotTool;
    }

    @Generated
    public String getMessageId() {
        return this.messageId;
    }

    @Generated
    public String getSubAgentId() {
        return this.subAgentId;
    }

    @Generated
    public List<ToolSpecification> getToolList() {
        return this.toolList;
    }

    @Generated
    public boolean isReuseHistory() {
        return this.reuseHistory;
    }

    @Generated
    public List<ChatMessage> getMessages() {
        return this.messages;
    }

    @Generated
    public Boolean getEnableThinking() {
        return this.enableThinking;
    }

    @Generated
    public ImageInfo getImageInput() {
        return this.imageInput;
    }

    @Generated
    public AgentType getAgentType() {
        return this.agentType;
    }

    @Generated
    public Integer getFinalAnswerMinLength() {
        return this.finalAnswerMinLength;
    }

    @Generated
    public boolean isAskEnhancement() {
        return this.askEnhancement;
    }

    @Generated
    public boolean isEnableCodeCheck() {
        return this.enableCodeCheck;
    }

    @Generated
    public void setMessages(List<ChatMessage> messages) {
        this.messages = messages;
    }

    @Generated
    public void setEnableThinking(Boolean enableThinking) {
        this.enableThinking = enableThinking;
    }

    @Generated
    public void setImageInput(ImageInfo imageInput) {
        this.imageInput = imageInput;
    }

    @Generated
    public void setAgentType(AgentType agentType) {
        this.agentType = agentType;
    }

    @Generated
    public void setFinalAnswerMinLength(Integer finalAnswerMinLength) {
        this.finalAnswerMinLength = finalAnswerMinLength;
    }

    @Generated
    public void setAskEnhancement(boolean askEnhancement) {
        this.askEnhancement = askEnhancement;
    }

    @Generated
    public void setEnableCodeCheck(boolean enableCodeCheck) {
        this.enableCodeCheck = enableCodeCheck;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof MessageContext)) {
            return false;
        }
        MessageContext other = (MessageContext)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.isSnapshotTool() != other.isSnapshotTool()) {
            return false;
        }
        if (this.isReuseHistory() != other.isReuseHistory()) {
            return false;
        }
        if (this.isAskEnhancement() != other.isAskEnhancement()) {
            return false;
        }
        if (this.isEnableCodeCheck() != other.isEnableCodeCheck()) {
            return false;
        }
        Boolean this$enableThinking = this.getEnableThinking();
        Boolean other$enableThinking = other.getEnableThinking();
        if (this$enableThinking == null ? other$enableThinking != null : !((Object)this$enableThinking).equals(other$enableThinking)) {
            return false;
        }
        Integer this$finalAnswerMinLength = this.getFinalAnswerMinLength();
        Integer other$finalAnswerMinLength = other.getFinalAnswerMinLength();
        if (this$finalAnswerMinLength == null ? other$finalAnswerMinLength != null : !((Object)this$finalAnswerMinLength).equals(other$finalAnswerMinLength)) {
            return false;
        }
        Project this$project = this.getProject();
        Project other$project = other.getProject();
        if (this$project == null ? other$project != null : !this$project.equals(other$project)) {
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
        String this$sessionId = this.getSessionId();
        String other$sessionId = other.getSessionId();
        if (this$sessionId == null ? other$sessionId != null : !this$sessionId.equals(other$sessionId)) {
            return false;
        }
        String this$snapshotQuestion = this.getSnapshotQuestion();
        String other$snapshotQuestion = other.getSnapshotQuestion();
        if (this$snapshotQuestion == null ? other$snapshotQuestion != null : !this$snapshotQuestion.equals(other$snapshotQuestion)) {
            return false;
        }
        String this$messageId = this.getMessageId();
        String other$messageId = other.getMessageId();
        if (this$messageId == null ? other$messageId != null : !this$messageId.equals(other$messageId)) {
            return false;
        }
        String this$subAgentId = this.getSubAgentId();
        String other$subAgentId = other.getSubAgentId();
        if (this$subAgentId == null ? other$subAgentId != null : !this$subAgentId.equals(other$subAgentId)) {
            return false;
        }
        List<ToolSpecification> this$toolList = this.getToolList();
        List<ToolSpecification> other$toolList = other.getToolList();
        if (this$toolList == null ? other$toolList != null : !((Object)this$toolList).equals(other$toolList)) {
            return false;
        }
        List<ChatMessage> this$messages = this.getMessages();
        List<ChatMessage> other$messages = other.getMessages();
        if (this$messages == null ? other$messages != null : !((Object)this$messages).equals(other$messages)) {
            return false;
        }
        ImageInfo this$imageInput = this.getImageInput();
        ImageInfo other$imageInput = other.getImageInput();
        if (this$imageInput == null ? other$imageInput != null : !((Object)this$imageInput).equals(other$imageInput)) {
            return false;
        }
        AgentType this$agentType = this.getAgentType();
        AgentType other$agentType = other.getAgentType();
        return !(this$agentType == null ? other$agentType != null : !((Object)((Object)this$agentType)).equals((Object)other$agentType));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof MessageContext;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        result = result * 59 + (this.isSnapshotTool() ? 79 : 97);
        result = result * 59 + (this.isReuseHistory() ? 79 : 97);
        result = result * 59 + (this.isAskEnhancement() ? 79 : 97);
        result = result * 59 + (this.isEnableCodeCheck() ? 79 : 97);
        Boolean $enableThinking = this.getEnableThinking();
        result = result * 59 + ($enableThinking == null ? 43 : ((Object)$enableThinking).hashCode());
        Integer $finalAnswerMinLength = this.getFinalAnswerMinLength();
        result = result * 59 + ($finalAnswerMinLength == null ? 43 : ((Object)$finalAnswerMinLength).hashCode());
        Project $project = this.getProject();
        result = result * 59 + ($project == null ? 43 : $project.hashCode());
        String $model = this.getModel();
        result = result * 59 + ($model == null ? 43 : $model.hashCode());
        String $chatId = this.getChatId();
        result = result * 59 + ($chatId == null ? 43 : $chatId.hashCode());
        String $sessionId = this.getSessionId();
        result = result * 59 + ($sessionId == null ? 43 : $sessionId.hashCode());
        String $snapshotQuestion = this.getSnapshotQuestion();
        result = result * 59 + ($snapshotQuestion == null ? 43 : $snapshotQuestion.hashCode());
        String $messageId = this.getMessageId();
        result = result * 59 + ($messageId == null ? 43 : $messageId.hashCode());
        String $subAgentId = this.getSubAgentId();
        result = result * 59 + ($subAgentId == null ? 43 : $subAgentId.hashCode());
        List<ToolSpecification> $toolList = this.getToolList();
        result = result * 59 + ($toolList == null ? 43 : ((Object)$toolList).hashCode());
        List<ChatMessage> $messages = this.getMessages();
        result = result * 59 + ($messages == null ? 43 : ((Object)$messages).hashCode());
        ImageInfo $imageInput = this.getImageInput();
        result = result * 59 + ($imageInput == null ? 43 : ((Object)$imageInput).hashCode());
        AgentType $agentType = this.getAgentType();
        result = result * 59 + ($agentType == null ? 43 : ((Object)((Object)$agentType)).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "MessageContext(project=" + String.valueOf(this.getProject()) + ", model=" + this.getModel() + ", chatId=" + this.getChatId() + ", sessionId=" + this.getSessionId() + ", snapshotQuestion=" + this.getSnapshotQuestion() + ", snapshotTool=" + this.isSnapshotTool() + ", messageId=" + this.getMessageId() + ", subAgentId=" + this.getSubAgentId() + ", toolList=" + String.valueOf(this.getToolList()) + ", reuseHistory=" + this.isReuseHistory() + ", messages=" + String.valueOf(this.getMessages()) + ", enableThinking=" + this.getEnableThinking() + ", imageInput=" + String.valueOf(this.getImageInput()) + ", agentType=" + String.valueOf((Object)this.getAgentType()) + ", finalAnswerMinLength=" + this.getFinalAnswerMinLength() + ", askEnhancement=" + this.isAskEnhancement() + ", enableCodeCheck=" + this.isEnableCodeCheck() + ")";
    }

    @Generated
    public static class MessageContextBuilder {
        @Generated
        private Project project;
        @Generated
        private String model;
        @Generated
        private String chatId;
        @Generated
        private String sessionId;
        @Generated
        private String snapshotQuestion;
        @Generated
        private boolean snapshotTool;
        @Generated
        private String messageId;
        @Generated
        private String subAgentId;
        @Generated
        private List<ToolSpecification> toolList;
        @Generated
        private boolean reuseHistory;
        @Generated
        private List<ChatMessage> messages;
        @Generated
        private Boolean enableThinking;
        @Generated
        private ImageInfo imageInput;
        @Generated
        private AgentType agentType;
        @Generated
        private Integer finalAnswerMinLength;
        @Generated
        private boolean askEnhancement;
        @Generated
        private boolean enableCodeCheck;

        @Generated
        MessageContextBuilder() {
        }

        @Generated
        public MessageContextBuilder project(Project project) {
            this.project = project;
            return this;
        }

        @Generated
        public MessageContextBuilder model(String model) {
            this.model = model;
            return this;
        }

        @Generated
        public MessageContextBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public MessageContextBuilder sessionId(String sessionId) {
            this.sessionId = sessionId;
            return this;
        }

        @Generated
        public MessageContextBuilder snapshotQuestion(String snapshotQuestion) {
            this.snapshotQuestion = snapshotQuestion;
            return this;
        }

        @Generated
        public MessageContextBuilder snapshotTool(boolean snapshotTool) {
            this.snapshotTool = snapshotTool;
            return this;
        }

        @Generated
        public MessageContextBuilder messageId(String messageId) {
            this.messageId = messageId;
            return this;
        }

        @Generated
        public MessageContextBuilder subAgentId(String subAgentId) {
            this.subAgentId = subAgentId;
            return this;
        }

        @Generated
        public MessageContextBuilder toolList(List<ToolSpecification> toolList) {
            this.toolList = toolList;
            return this;
        }

        @Generated
        public MessageContextBuilder reuseHistory(boolean reuseHistory) {
            this.reuseHistory = reuseHistory;
            return this;
        }

        @Generated
        public MessageContextBuilder messages(List<ChatMessage> messages) {
            this.messages = messages;
            return this;
        }

        @Generated
        public MessageContextBuilder enableThinking(Boolean enableThinking) {
            this.enableThinking = enableThinking;
            return this;
        }

        @Generated
        public MessageContextBuilder imageInput(ImageInfo imageInput) {
            this.imageInput = imageInput;
            return this;
        }

        @Generated
        public MessageContextBuilder agentType(AgentType agentType) {
            this.agentType = agentType;
            return this;
        }

        @Generated
        public MessageContextBuilder finalAnswerMinLength(Integer finalAnswerMinLength) {
            this.finalAnswerMinLength = finalAnswerMinLength;
            return this;
        }

        @Generated
        public MessageContextBuilder askEnhancement(boolean askEnhancement) {
            this.askEnhancement = askEnhancement;
            return this;
        }

        @Generated
        public MessageContextBuilder enableCodeCheck(boolean enableCodeCheck) {
            this.enableCodeCheck = enableCodeCheck;
            return this;
        }

        @Generated
        public MessageContext build() {
            return new MessageContext(this.project, this.model, this.chatId, this.sessionId, this.snapshotQuestion, this.snapshotTool, this.messageId, this.subAgentId, this.toolList, this.reuseHistory, this.messages, this.enableThinking, this.imageInput, this.agentType, this.finalAnswerMinLength, this.askEnhancement, this.enableCodeCheck);
        }

        @Generated
        public String toString() {
            return "MessageContext.MessageContextBuilder(project=" + String.valueOf(this.project) + ", model=" + this.model + ", chatId=" + this.chatId + ", sessionId=" + this.sessionId + ", snapshotQuestion=" + this.snapshotQuestion + ", snapshotTool=" + this.snapshotTool + ", messageId=" + this.messageId + ", subAgentId=" + this.subAgentId + ", toolList=" + String.valueOf(this.toolList) + ", reuseHistory=" + this.reuseHistory + ", messages=" + String.valueOf(this.messages) + ", enableThinking=" + this.enableThinking + ", imageInput=" + String.valueOf(this.imageInput) + ", agentType=" + String.valueOf((Object)this.agentType) + ", finalAnswerMinLength=" + this.finalAnswerMinLength + ", askEnhancement=" + this.askEnhancement + ", enableCodeCheck=" + this.enableCodeCheck + ")";
        }
    }
}

