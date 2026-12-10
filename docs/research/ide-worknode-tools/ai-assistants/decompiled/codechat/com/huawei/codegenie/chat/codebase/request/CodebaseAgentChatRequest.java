/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.codegenie.chat.codebase.request;

import com.huawei.codegenie.chat.codebase.agent.CodebaseAgentType;
import java.util.List;
import lombok.Generated;

public class CodebaseAgentChatRequest {
    private CodebaseAgentType agentType;
    private String chatId;
    private String userInput;
    private List<String> filePaths;
    private String model;
    private boolean isReAnswer;
    private boolean enableThinking;

    @Generated
    CodebaseAgentChatRequest(CodebaseAgentType agentType, String chatId, String userInput, List<String> filePaths, String model, boolean isReAnswer, boolean enableThinking) {
        this.agentType = agentType;
        this.chatId = chatId;
        this.userInput = userInput;
        this.filePaths = filePaths;
        this.model = model;
        this.isReAnswer = isReAnswer;
        this.enableThinking = enableThinking;
    }

    @Generated
    public static CodebaseAgentChatRequestBuilder builder() {
        return new CodebaseAgentChatRequestBuilder();
    }

    @Generated
    public CodebaseAgentType getAgentType() {
        return this.agentType;
    }

    @Generated
    public String getChatId() {
        return this.chatId;
    }

    @Generated
    public String getUserInput() {
        return this.userInput;
    }

    @Generated
    public List<String> getFilePaths() {
        return this.filePaths;
    }

    @Generated
    public String getModel() {
        return this.model;
    }

    @Generated
    public boolean isReAnswer() {
        return this.isReAnswer;
    }

    @Generated
    public boolean isEnableThinking() {
        return this.enableThinking;
    }

    @Generated
    public void setAgentType(CodebaseAgentType agentType) {
        this.agentType = agentType;
    }

    @Generated
    public void setChatId(String chatId) {
        this.chatId = chatId;
    }

    @Generated
    public void setUserInput(String userInput) {
        this.userInput = userInput;
    }

    @Generated
    public void setFilePaths(List<String> filePaths) {
        this.filePaths = filePaths;
    }

    @Generated
    public void setModel(String model) {
        this.model = model;
    }

    @Generated
    public void setReAnswer(boolean isReAnswer) {
        this.isReAnswer = isReAnswer;
    }

    @Generated
    public void setEnableThinking(boolean enableThinking) {
        this.enableThinking = enableThinking;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof CodebaseAgentChatRequest)) {
            return false;
        }
        CodebaseAgentChatRequest other = (CodebaseAgentChatRequest)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.isReAnswer() != other.isReAnswer()) {
            return false;
        }
        if (this.isEnableThinking() != other.isEnableThinking()) {
            return false;
        }
        CodebaseAgentType this$agentType = this.getAgentType();
        CodebaseAgentType other$agentType = other.getAgentType();
        if (this$agentType == null ? other$agentType != null : !((Object)((Object)this$agentType)).equals((Object)other$agentType)) {
            return false;
        }
        String this$chatId = this.getChatId();
        String other$chatId = other.getChatId();
        if (this$chatId == null ? other$chatId != null : !this$chatId.equals(other$chatId)) {
            return false;
        }
        String this$userInput = this.getUserInput();
        String other$userInput = other.getUserInput();
        if (this$userInput == null ? other$userInput != null : !this$userInput.equals(other$userInput)) {
            return false;
        }
        List<String> this$filePaths = this.getFilePaths();
        List<String> other$filePaths = other.getFilePaths();
        if (this$filePaths == null ? other$filePaths != null : !((Object)this$filePaths).equals(other$filePaths)) {
            return false;
        }
        String this$model = this.getModel();
        String other$model = other.getModel();
        return !(this$model == null ? other$model != null : !this$model.equals(other$model));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof CodebaseAgentChatRequest;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        result = result * 59 + (this.isReAnswer() ? 79 : 97);
        result = result * 59 + (this.isEnableThinking() ? 79 : 97);
        CodebaseAgentType $agentType = this.getAgentType();
        result = result * 59 + ($agentType == null ? 43 : ((Object)((Object)$agentType)).hashCode());
        String $chatId = this.getChatId();
        result = result * 59 + ($chatId == null ? 43 : $chatId.hashCode());
        String $userInput = this.getUserInput();
        result = result * 59 + ($userInput == null ? 43 : $userInput.hashCode());
        List<String> $filePaths = this.getFilePaths();
        result = result * 59 + ($filePaths == null ? 43 : ((Object)$filePaths).hashCode());
        String $model = this.getModel();
        result = result * 59 + ($model == null ? 43 : $model.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "CodebaseAgentChatRequest(agentType=" + String.valueOf((Object)this.getAgentType()) + ", chatId=" + this.getChatId() + ", userInput=" + this.getUserInput() + ", filePaths=" + String.valueOf(this.getFilePaths()) + ", model=" + this.getModel() + ", isReAnswer=" + this.isReAnswer() + ", enableThinking=" + this.isEnableThinking() + ")";
    }

    @Generated
    public static class CodebaseAgentChatRequestBuilder {
        @Generated
        private CodebaseAgentType agentType;
        @Generated
        private String chatId;
        @Generated
        private String userInput;
        @Generated
        private List<String> filePaths;
        @Generated
        private String model;
        @Generated
        private boolean isReAnswer;
        @Generated
        private boolean enableThinking;

        @Generated
        CodebaseAgentChatRequestBuilder() {
        }

        @Generated
        public CodebaseAgentChatRequestBuilder agentType(CodebaseAgentType agentType) {
            this.agentType = agentType;
            return this;
        }

        @Generated
        public CodebaseAgentChatRequestBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public CodebaseAgentChatRequestBuilder userInput(String userInput) {
            this.userInput = userInput;
            return this;
        }

        @Generated
        public CodebaseAgentChatRequestBuilder filePaths(List<String> filePaths) {
            this.filePaths = filePaths;
            return this;
        }

        @Generated
        public CodebaseAgentChatRequestBuilder model(String model) {
            this.model = model;
            return this;
        }

        @Generated
        public CodebaseAgentChatRequestBuilder isReAnswer(boolean isReAnswer) {
            this.isReAnswer = isReAnswer;
            return this;
        }

        @Generated
        public CodebaseAgentChatRequestBuilder enableThinking(boolean enableThinking) {
            this.enableThinking = enableThinking;
            return this;
        }

        @Generated
        public CodebaseAgentChatRequest build() {
            return new CodebaseAgentChatRequest(this.agentType, this.chatId, this.userInput, this.filePaths, this.model, this.isReAnswer, this.enableThinking);
        }

        @Generated
        public String toString() {
            return "CodebaseAgentChatRequest.CodebaseAgentChatRequestBuilder(agentType=" + String.valueOf((Object)this.agentType) + ", chatId=" + this.chatId + ", userInput=" + this.userInput + ", filePaths=" + String.valueOf(this.filePaths) + ", model=" + this.model + ", isReAnswer=" + this.isReAnswer + ", enableThinking=" + this.enableThinking + ")";
        }
    }
}

