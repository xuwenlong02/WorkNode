/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.deveco.trace.TaskTypeEnum
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.llm.model.bo;

import com.huawei.codegenie.common.deveco.trace.TaskTypeEnum;
import lombok.Generated;

public class MessageResponse {
    private String menuTask;
    private String chatId;
    private String messageType;
    private String type;
    private String id;
    private String status;
    private String subAgentId;
    private String value;
    private boolean isCompleted;
    private Boolean finalAnswer;

    public static MessageResponse stop(String chatId, String messageId, String menuTask) {
        String task = menuTask.equals(TaskTypeEnum.COMPILE_FIX.getValue()) ? menuTask : "agentChat";
        return MessageResponse.builder().menuTask(task).chatId(chatId).type("responseDone").id(messageId).status("stop").isCompleted(true).build();
    }

    public static MessageResponse addTextResponse(String chatId, String id, String value) {
        return MessageResponse.builder().menuTask("agentChat").chatId(chatId).messageType("text").type("addResponse").id(id).value(value).build();
    }

    public static MessageResponse addSubAgentTextResponse(String chatId, String id, String value, String subAgentId) {
        return MessageResponse.builder().menuTask("agentChat").chatId(chatId).messageType("text").type("addResponse").id(id).value(value).subAgentId(subAgentId).build();
    }

    public static MessageResponse addThinkingResponse(String chatId, String id, String value) {
        return MessageResponse.builder().menuTask("agentChat").chatId(chatId).messageType("thinking").type("addResponse").id(id).value(value).build();
    }

    public static MessageResponse generateErrorResponse(String chatId, String id, String errorMessage) {
        return MessageResponse.builder().menuTask("agentChat").chatId(chatId).type("addResponse").messageType("text").id(id).value(errorMessage).isCompleted(false).build();
    }

    @Generated
    public static MessageResponseBuilder builder() {
        return new MessageResponseBuilder();
    }

    @Generated
    public String getMenuTask() {
        return this.menuTask;
    }

    @Generated
    public String getChatId() {
        return this.chatId;
    }

    @Generated
    public String getMessageType() {
        return this.messageType;
    }

    @Generated
    public String getType() {
        return this.type;
    }

    @Generated
    public String getId() {
        return this.id;
    }

    @Generated
    public String getStatus() {
        return this.status;
    }

    @Generated
    public String getSubAgentId() {
        return this.subAgentId;
    }

    @Generated
    public String getValue() {
        return this.value;
    }

    @Generated
    public boolean isCompleted() {
        return this.isCompleted;
    }

    @Generated
    public Boolean getFinalAnswer() {
        return this.finalAnswer;
    }

    @Generated
    public void setMenuTask(String menuTask) {
        this.menuTask = menuTask;
    }

    @Generated
    public void setChatId(String chatId) {
        this.chatId = chatId;
    }

    @Generated
    public void setMessageType(String messageType) {
        this.messageType = messageType;
    }

    @Generated
    public void setType(String type) {
        this.type = type;
    }

    @Generated
    public void setId(String id) {
        this.id = id;
    }

    @Generated
    public void setStatus(String status) {
        this.status = status;
    }

    @Generated
    public void setSubAgentId(String subAgentId) {
        this.subAgentId = subAgentId;
    }

    @Generated
    public void setValue(String value) {
        this.value = value;
    }

    @Generated
    public void setCompleted(boolean isCompleted) {
        this.isCompleted = isCompleted;
    }

    @Generated
    public void setFinalAnswer(Boolean finalAnswer) {
        this.finalAnswer = finalAnswer;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof MessageResponse)) {
            return false;
        }
        MessageResponse other = (MessageResponse)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.isCompleted() != other.isCompleted()) {
            return false;
        }
        Boolean this$finalAnswer = this.getFinalAnswer();
        Boolean other$finalAnswer = other.getFinalAnswer();
        if (this$finalAnswer == null ? other$finalAnswer != null : !((Object)this$finalAnswer).equals(other$finalAnswer)) {
            return false;
        }
        String this$menuTask = this.getMenuTask();
        String other$menuTask = other.getMenuTask();
        if (this$menuTask == null ? other$menuTask != null : !this$menuTask.equals(other$menuTask)) {
            return false;
        }
        String this$chatId = this.getChatId();
        String other$chatId = other.getChatId();
        if (this$chatId == null ? other$chatId != null : !this$chatId.equals(other$chatId)) {
            return false;
        }
        String this$messageType = this.getMessageType();
        String other$messageType = other.getMessageType();
        if (this$messageType == null ? other$messageType != null : !this$messageType.equals(other$messageType)) {
            return false;
        }
        String this$type = this.getType();
        String other$type = other.getType();
        if (this$type == null ? other$type != null : !this$type.equals(other$type)) {
            return false;
        }
        String this$id = this.getId();
        String other$id = other.getId();
        if (this$id == null ? other$id != null : !this$id.equals(other$id)) {
            return false;
        }
        String this$status = this.getStatus();
        String other$status = other.getStatus();
        if (this$status == null ? other$status != null : !this$status.equals(other$status)) {
            return false;
        }
        String this$subAgentId = this.getSubAgentId();
        String other$subAgentId = other.getSubAgentId();
        if (this$subAgentId == null ? other$subAgentId != null : !this$subAgentId.equals(other$subAgentId)) {
            return false;
        }
        String this$value = this.getValue();
        String other$value = other.getValue();
        return !(this$value == null ? other$value != null : !this$value.equals(other$value));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof MessageResponse;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        result = result * 59 + (this.isCompleted() ? 79 : 97);
        Boolean $finalAnswer = this.getFinalAnswer();
        result = result * 59 + ($finalAnswer == null ? 43 : ((Object)$finalAnswer).hashCode());
        String $menuTask = this.getMenuTask();
        result = result * 59 + ($menuTask == null ? 43 : $menuTask.hashCode());
        String $chatId = this.getChatId();
        result = result * 59 + ($chatId == null ? 43 : $chatId.hashCode());
        String $messageType = this.getMessageType();
        result = result * 59 + ($messageType == null ? 43 : $messageType.hashCode());
        String $type = this.getType();
        result = result * 59 + ($type == null ? 43 : $type.hashCode());
        String $id = this.getId();
        result = result * 59 + ($id == null ? 43 : $id.hashCode());
        String $status = this.getStatus();
        result = result * 59 + ($status == null ? 43 : $status.hashCode());
        String $subAgentId = this.getSubAgentId();
        result = result * 59 + ($subAgentId == null ? 43 : $subAgentId.hashCode());
        String $value = this.getValue();
        result = result * 59 + ($value == null ? 43 : $value.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "MessageResponse(menuTask=" + this.getMenuTask() + ", chatId=" + this.getChatId() + ", messageType=" + this.getMessageType() + ", type=" + this.getType() + ", id=" + this.getId() + ", status=" + this.getStatus() + ", subAgentId=" + this.getSubAgentId() + ", value=" + this.getValue() + ", isCompleted=" + this.isCompleted() + ", finalAnswer=" + this.getFinalAnswer() + ")";
    }

    @Generated
    public MessageResponse(String menuTask, String chatId, String messageType, String type, String id, String status, String subAgentId, String value, boolean isCompleted, Boolean finalAnswer) {
        this.menuTask = menuTask;
        this.chatId = chatId;
        this.messageType = messageType;
        this.type = type;
        this.id = id;
        this.status = status;
        this.subAgentId = subAgentId;
        this.value = value;
        this.isCompleted = isCompleted;
        this.finalAnswer = finalAnswer;
    }

    @Generated
    public static class MessageResponseBuilder {
        @Generated
        private String menuTask;
        @Generated
        private String chatId;
        @Generated
        private String messageType;
        @Generated
        private String type;
        @Generated
        private String id;
        @Generated
        private String status;
        @Generated
        private String subAgentId;
        @Generated
        private String value;
        @Generated
        private boolean isCompleted;
        @Generated
        private Boolean finalAnswer;

        @Generated
        MessageResponseBuilder() {
        }

        @Generated
        public MessageResponseBuilder menuTask(String menuTask) {
            this.menuTask = menuTask;
            return this;
        }

        @Generated
        public MessageResponseBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public MessageResponseBuilder messageType(String messageType) {
            this.messageType = messageType;
            return this;
        }

        @Generated
        public MessageResponseBuilder type(String type) {
            this.type = type;
            return this;
        }

        @Generated
        public MessageResponseBuilder id(String id) {
            this.id = id;
            return this;
        }

        @Generated
        public MessageResponseBuilder status(String status) {
            this.status = status;
            return this;
        }

        @Generated
        public MessageResponseBuilder subAgentId(String subAgentId) {
            this.subAgentId = subAgentId;
            return this;
        }

        @Generated
        public MessageResponseBuilder value(String value) {
            this.value = value;
            return this;
        }

        @Generated
        public MessageResponseBuilder isCompleted(boolean isCompleted) {
            this.isCompleted = isCompleted;
            return this;
        }

        @Generated
        public MessageResponseBuilder finalAnswer(Boolean finalAnswer) {
            this.finalAnswer = finalAnswer;
            return this;
        }

        @Generated
        public MessageResponse build() {
            return new MessageResponse(this.menuTask, this.chatId, this.messageType, this.type, this.id, this.status, this.subAgentId, this.value, this.isCompleted, this.finalAnswer);
        }

        @Generated
        public String toString() {
            return "MessageResponse.MessageResponseBuilder(menuTask=" + this.menuTask + ", chatId=" + this.chatId + ", messageType=" + this.messageType + ", type=" + this.type + ", id=" + this.id + ", status=" + this.status + ", subAgentId=" + this.subAgentId + ", value=" + this.value + ", isCompleted=" + this.isCompleted + ", finalAnswer=" + this.finalAnswer + ")";
        }
    }
}

