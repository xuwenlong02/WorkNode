/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  com.huawei.codegenie.infrastructure.agent.chat.model.ImageInfo
 *  lombok.Generated
 */
package com.huawei.codegenie.harmony.page.communication.model;

import com.alibaba.fastjson2.annotation.JSONField;
import com.huawei.codegenie.infrastructure.agent.chat.model.ImageInfo;
import java.util.List;
import lombok.Generated;

public class ThirdMessageContext {
    private String chatId;
    private String snapshotQuestion;
    private boolean snapshotTool;
    private String messageId;
    @JSONField(name="sub_agent_id")
    private String subAgentId;
    private List<String> toolList;
    private boolean reuseHistory;
    private String messages;
    private Boolean enableThinking;
    private ImageInfo imageInput;

    @Generated
    ThirdMessageContext(String chatId, String snapshotQuestion, boolean snapshotTool, String messageId, String subAgentId, List<String> toolList, boolean reuseHistory, String messages, Boolean enableThinking, ImageInfo imageInput) {
        this.chatId = chatId;
        this.snapshotQuestion = snapshotQuestion;
        this.snapshotTool = snapshotTool;
        this.messageId = messageId;
        this.subAgentId = subAgentId;
        this.toolList = toolList;
        this.reuseHistory = reuseHistory;
        this.messages = messages;
        this.enableThinking = enableThinking;
        this.imageInput = imageInput;
    }

    @Generated
    public static ThirdMessageContextBuilder builder() {
        return new ThirdMessageContextBuilder();
    }

    @Generated
    public String getChatId() {
        return this.chatId;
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
    public List<String> getToolList() {
        return this.toolList;
    }

    @Generated
    public boolean isReuseHistory() {
        return this.reuseHistory;
    }

    @Generated
    public String getMessages() {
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
    public void setChatId(String chatId) {
        this.chatId = chatId;
    }

    @Generated
    public void setSnapshotQuestion(String snapshotQuestion) {
        this.snapshotQuestion = snapshotQuestion;
    }

    @Generated
    public void setSnapshotTool(boolean snapshotTool) {
        this.snapshotTool = snapshotTool;
    }

    @Generated
    public void setMessageId(String messageId) {
        this.messageId = messageId;
    }

    @Generated
    public void setSubAgentId(String subAgentId) {
        this.subAgentId = subAgentId;
    }

    @Generated
    public void setToolList(List<String> toolList) {
        this.toolList = toolList;
    }

    @Generated
    public void setReuseHistory(boolean reuseHistory) {
        this.reuseHistory = reuseHistory;
    }

    @Generated
    public void setMessages(String messages) {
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
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ThirdMessageContext)) {
            return false;
        }
        ThirdMessageContext other = (ThirdMessageContext)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.isSnapshotTool() != other.isSnapshotTool()) {
            return false;
        }
        if (this.isReuseHistory() != other.isReuseHistory()) {
            return false;
        }
        Boolean this$enableThinking = this.getEnableThinking();
        Boolean other$enableThinking = other.getEnableThinking();
        if (this$enableThinking == null ? other$enableThinking != null : !((Object)this$enableThinking).equals(other$enableThinking)) {
            return false;
        }
        String this$chatId = this.getChatId();
        String other$chatId = other.getChatId();
        if (this$chatId == null ? other$chatId != null : !this$chatId.equals(other$chatId)) {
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
        List<String> this$toolList = this.getToolList();
        List<String> other$toolList = other.getToolList();
        if (this$toolList == null ? other$toolList != null : !((Object)this$toolList).equals(other$toolList)) {
            return false;
        }
        String this$messages = this.getMessages();
        String other$messages = other.getMessages();
        if (this$messages == null ? other$messages != null : !this$messages.equals(other$messages)) {
            return false;
        }
        ImageInfo this$imageInput = this.getImageInput();
        ImageInfo other$imageInput = other.getImageInput();
        return !(this$imageInput == null ? other$imageInput != null : !this$imageInput.equals(other$imageInput));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ThirdMessageContext;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        result = result * 59 + (this.isSnapshotTool() ? 79 : 97);
        result = result * 59 + (this.isReuseHistory() ? 79 : 97);
        Boolean $enableThinking = this.getEnableThinking();
        result = result * 59 + ($enableThinking == null ? 43 : ((Object)$enableThinking).hashCode());
        String $chatId = this.getChatId();
        result = result * 59 + ($chatId == null ? 43 : $chatId.hashCode());
        String $snapshotQuestion = this.getSnapshotQuestion();
        result = result * 59 + ($snapshotQuestion == null ? 43 : $snapshotQuestion.hashCode());
        String $messageId = this.getMessageId();
        result = result * 59 + ($messageId == null ? 43 : $messageId.hashCode());
        String $subAgentId = this.getSubAgentId();
        result = result * 59 + ($subAgentId == null ? 43 : $subAgentId.hashCode());
        List<String> $toolList = this.getToolList();
        result = result * 59 + ($toolList == null ? 43 : ((Object)$toolList).hashCode());
        String $messages = this.getMessages();
        result = result * 59 + ($messages == null ? 43 : $messages.hashCode());
        ImageInfo $imageInput = this.getImageInput();
        result = result * 59 + ($imageInput == null ? 43 : $imageInput.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "ThirdMessageContext(chatId=" + this.getChatId() + ", snapshotQuestion=" + this.getSnapshotQuestion() + ", snapshotTool=" + this.isSnapshotTool() + ", messageId=" + this.getMessageId() + ", subAgentId=" + this.getSubAgentId() + ", toolList=" + String.valueOf(this.getToolList()) + ", reuseHistory=" + this.isReuseHistory() + ", messages=" + this.getMessages() + ", enableThinking=" + this.getEnableThinking() + ", imageInput=" + String.valueOf(this.getImageInput()) + ")";
    }

    @Generated
    public static class ThirdMessageContextBuilder {
        @Generated
        private String chatId;
        @Generated
        private String snapshotQuestion;
        @Generated
        private boolean snapshotTool;
        @Generated
        private String messageId;
        @Generated
        private String subAgentId;
        @Generated
        private List<String> toolList;
        @Generated
        private boolean reuseHistory;
        @Generated
        private String messages;
        @Generated
        private Boolean enableThinking;
        @Generated
        private ImageInfo imageInput;

        @Generated
        ThirdMessageContextBuilder() {
        }

        @Generated
        public ThirdMessageContextBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public ThirdMessageContextBuilder snapshotQuestion(String snapshotQuestion) {
            this.snapshotQuestion = snapshotQuestion;
            return this;
        }

        @Generated
        public ThirdMessageContextBuilder snapshotTool(boolean snapshotTool) {
            this.snapshotTool = snapshotTool;
            return this;
        }

        @Generated
        public ThirdMessageContextBuilder messageId(String messageId) {
            this.messageId = messageId;
            return this;
        }

        @Generated
        public ThirdMessageContextBuilder subAgentId(String subAgentId) {
            this.subAgentId = subAgentId;
            return this;
        }

        @Generated
        public ThirdMessageContextBuilder toolList(List<String> toolList) {
            this.toolList = toolList;
            return this;
        }

        @Generated
        public ThirdMessageContextBuilder reuseHistory(boolean reuseHistory) {
            this.reuseHistory = reuseHistory;
            return this;
        }

        @Generated
        public ThirdMessageContextBuilder messages(String messages) {
            this.messages = messages;
            return this;
        }

        @Generated
        public ThirdMessageContextBuilder enableThinking(Boolean enableThinking) {
            this.enableThinking = enableThinking;
            return this;
        }

        @Generated
        public ThirdMessageContextBuilder imageInput(ImageInfo imageInput) {
            this.imageInput = imageInput;
            return this;
        }

        @Generated
        public ThirdMessageContext build() {
            return new ThirdMessageContext(this.chatId, this.snapshotQuestion, this.snapshotTool, this.messageId, this.subAgentId, this.toolList, this.reuseHistory, this.messages, this.enableThinking, this.imageInput);
        }

        @Generated
        public String toString() {
            return "ThirdMessageContext.ThirdMessageContextBuilder(chatId=" + this.chatId + ", snapshotQuestion=" + this.snapshotQuestion + ", snapshotTool=" + this.snapshotTool + ", messageId=" + this.messageId + ", subAgentId=" + this.subAgentId + ", toolList=" + String.valueOf(this.toolList) + ", reuseHistory=" + this.reuseHistory + ", messages=" + this.messages + ", enableThinking=" + this.enableThinking + ", imageInput=" + String.valueOf(this.imageInput) + ")";
        }
    }
}

