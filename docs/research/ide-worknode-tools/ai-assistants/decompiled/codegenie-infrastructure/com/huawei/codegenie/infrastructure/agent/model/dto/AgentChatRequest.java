/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.agent.model.dto;

import com.alibaba.fastjson2.annotation.JSONField;
import com.huawei.codegenie.infrastructure.agent.chat.model.FileInfo;
import com.huawei.codegenie.infrastructure.agent.chat.model.ImageInfo;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.intellij.openapi.project.Project;
import java.util.List;
import java.util.Map;
import lombok.Generated;

public class AgentChatRequest {
    private Project project;
    private String agent;
    private String model;
    private String type;
    private ModelParameter modelParameter;
    @JSONField(name="chat_id")
    private String chatId;
    @JSONField(name="user_input")
    private String userInput;
    @JSONField(name="image_input")
    private ImageInfo imageInput;
    @JSONField(name="selected_file_list")
    private List<FileInfo> selectedFileList;
    @JSONField(name="knowledge_base_list")
    private List<String> knowledgeBaseList;
    @JSONField(name="re_answer")
    private Boolean reAnswer;
    @JSONField(name="enable_thinking")
    private Boolean enableThinking;
    @JSONField(name="cursor_context")
    private FileInfo cursorContext;
    @JSONField(name="is_compile_fix")
    private Boolean isCompileFix;
    @JSONField(name="is_api_change_fix")
    private Boolean isApiChangeFix;
    @JSONField(name="api_change_fix_context")
    private String apiChangeFixContext;
    @JSONField(name="menu_task")
    private String menuTask;
    @JSONField(name="prompt_reference_context")
    private String promptReferenceContext;
    private Map<String, Object> metaData;

    @Generated
    AgentChatRequest(Project project, String agent, String model, String type, ModelParameter modelParameter, String chatId, String userInput, ImageInfo imageInput, List<FileInfo> selectedFileList, List<String> knowledgeBaseList, Boolean reAnswer, Boolean enableThinking, FileInfo cursorContext, Boolean isCompileFix, Boolean isApiChangeFix, String apiChangeFixContext, String menuTask, String promptReferenceContext, Map<String, Object> metaData) {
        this.project = project;
        this.agent = agent;
        this.model = model;
        this.type = type;
        this.modelParameter = modelParameter;
        this.chatId = chatId;
        this.userInput = userInput;
        this.imageInput = imageInput;
        this.selectedFileList = selectedFileList;
        this.knowledgeBaseList = knowledgeBaseList;
        this.reAnswer = reAnswer;
        this.enableThinking = enableThinking;
        this.cursorContext = cursorContext;
        this.isCompileFix = isCompileFix;
        this.isApiChangeFix = isApiChangeFix;
        this.apiChangeFixContext = apiChangeFixContext;
        this.menuTask = menuTask;
        this.promptReferenceContext = promptReferenceContext;
        this.metaData = metaData;
    }

    @Generated
    public static AgentChatRequestBuilder builder() {
        return new AgentChatRequestBuilder();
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
    public ModelParameter getModelParameter() {
        return this.modelParameter;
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
    public ImageInfo getImageInput() {
        return this.imageInput;
    }

    @Generated
    public List<FileInfo> getSelectedFileList() {
        return this.selectedFileList;
    }

    @Generated
    public List<String> getKnowledgeBaseList() {
        return this.knowledgeBaseList;
    }

    @Generated
    public Boolean getReAnswer() {
        return this.reAnswer;
    }

    @Generated
    public Boolean getEnableThinking() {
        return this.enableThinking;
    }

    @Generated
    public FileInfo getCursorContext() {
        return this.cursorContext;
    }

    @Generated
    public Boolean getIsCompileFix() {
        return this.isCompileFix;
    }

    @Generated
    public Boolean getIsApiChangeFix() {
        return this.isApiChangeFix;
    }

    @Generated
    public String getApiChangeFixContext() {
        return this.apiChangeFixContext;
    }

    @Generated
    public String getMenuTask() {
        return this.menuTask;
    }

    @Generated
    public String getPromptReferenceContext() {
        return this.promptReferenceContext;
    }

    @Generated
    public Map<String, Object> getMetaData() {
        return this.metaData;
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
    public void setModelParameter(ModelParameter modelParameter) {
        this.modelParameter = modelParameter;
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
    public void setImageInput(ImageInfo imageInput) {
        this.imageInput = imageInput;
    }

    @Generated
    public void setSelectedFileList(List<FileInfo> selectedFileList) {
        this.selectedFileList = selectedFileList;
    }

    @Generated
    public void setKnowledgeBaseList(List<String> knowledgeBaseList) {
        this.knowledgeBaseList = knowledgeBaseList;
    }

    @Generated
    public void setReAnswer(Boolean reAnswer) {
        this.reAnswer = reAnswer;
    }

    @Generated
    public void setEnableThinking(Boolean enableThinking) {
        this.enableThinking = enableThinking;
    }

    @Generated
    public void setCursorContext(FileInfo cursorContext) {
        this.cursorContext = cursorContext;
    }

    @Generated
    public void setIsCompileFix(Boolean isCompileFix) {
        this.isCompileFix = isCompileFix;
    }

    @Generated
    public void setIsApiChangeFix(Boolean isApiChangeFix) {
        this.isApiChangeFix = isApiChangeFix;
    }

    @Generated
    public void setApiChangeFixContext(String apiChangeFixContext) {
        this.apiChangeFixContext = apiChangeFixContext;
    }

    @Generated
    public void setMenuTask(String menuTask) {
        this.menuTask = menuTask;
    }

    @Generated
    public void setPromptReferenceContext(String promptReferenceContext) {
        this.promptReferenceContext = promptReferenceContext;
    }

    @Generated
    public void setMetaData(Map<String, Object> metaData) {
        this.metaData = metaData;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof AgentChatRequest)) {
            return false;
        }
        AgentChatRequest other = (AgentChatRequest)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Boolean this$reAnswer = this.getReAnswer();
        Boolean other$reAnswer = other.getReAnswer();
        if (this$reAnswer == null ? other$reAnswer != null : !((Object)this$reAnswer).equals(other$reAnswer)) {
            return false;
        }
        Boolean this$enableThinking = this.getEnableThinking();
        Boolean other$enableThinking = other.getEnableThinking();
        if (this$enableThinking == null ? other$enableThinking != null : !((Object)this$enableThinking).equals(other$enableThinking)) {
            return false;
        }
        Boolean this$isCompileFix = this.getIsCompileFix();
        Boolean other$isCompileFix = other.getIsCompileFix();
        if (this$isCompileFix == null ? other$isCompileFix != null : !((Object)this$isCompileFix).equals(other$isCompileFix)) {
            return false;
        }
        Boolean this$isApiChangeFix = this.getIsApiChangeFix();
        Boolean other$isApiChangeFix = other.getIsApiChangeFix();
        if (this$isApiChangeFix == null ? other$isApiChangeFix != null : !((Object)this$isApiChangeFix).equals(other$isApiChangeFix)) {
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
        ModelParameter this$modelParameter = this.getModelParameter();
        ModelParameter other$modelParameter = other.getModelParameter();
        if (this$modelParameter == null ? other$modelParameter != null : !((Object)this$modelParameter).equals(other$modelParameter)) {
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
        ImageInfo this$imageInput = this.getImageInput();
        ImageInfo other$imageInput = other.getImageInput();
        if (this$imageInput == null ? other$imageInput != null : !((Object)this$imageInput).equals(other$imageInput)) {
            return false;
        }
        List<FileInfo> this$selectedFileList = this.getSelectedFileList();
        List<FileInfo> other$selectedFileList = other.getSelectedFileList();
        if (this$selectedFileList == null ? other$selectedFileList != null : !((Object)this$selectedFileList).equals(other$selectedFileList)) {
            return false;
        }
        List<String> this$knowledgeBaseList = this.getKnowledgeBaseList();
        List<String> other$knowledgeBaseList = other.getKnowledgeBaseList();
        if (this$knowledgeBaseList == null ? other$knowledgeBaseList != null : !((Object)this$knowledgeBaseList).equals(other$knowledgeBaseList)) {
            return false;
        }
        FileInfo this$cursorContext = this.getCursorContext();
        FileInfo other$cursorContext = other.getCursorContext();
        if (this$cursorContext == null ? other$cursorContext != null : !((Object)this$cursorContext).equals(other$cursorContext)) {
            return false;
        }
        String this$apiChangeFixContext = this.getApiChangeFixContext();
        String other$apiChangeFixContext = other.getApiChangeFixContext();
        if (this$apiChangeFixContext == null ? other$apiChangeFixContext != null : !this$apiChangeFixContext.equals(other$apiChangeFixContext)) {
            return false;
        }
        String this$menuTask = this.getMenuTask();
        String other$menuTask = other.getMenuTask();
        if (this$menuTask == null ? other$menuTask != null : !this$menuTask.equals(other$menuTask)) {
            return false;
        }
        String this$promptReferenceContext = this.getPromptReferenceContext();
        String other$promptReferenceContext = other.getPromptReferenceContext();
        if (this$promptReferenceContext == null ? other$promptReferenceContext != null : !this$promptReferenceContext.equals(other$promptReferenceContext)) {
            return false;
        }
        Map<String, Object> this$metaData = this.getMetaData();
        Map<String, Object> other$metaData = other.getMetaData();
        return !(this$metaData == null ? other$metaData != null : !((Object)this$metaData).equals(other$metaData));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof AgentChatRequest;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Boolean $reAnswer = this.getReAnswer();
        result = result * 59 + ($reAnswer == null ? 43 : ((Object)$reAnswer).hashCode());
        Boolean $enableThinking = this.getEnableThinking();
        result = result * 59 + ($enableThinking == null ? 43 : ((Object)$enableThinking).hashCode());
        Boolean $isCompileFix = this.getIsCompileFix();
        result = result * 59 + ($isCompileFix == null ? 43 : ((Object)$isCompileFix).hashCode());
        Boolean $isApiChangeFix = this.getIsApiChangeFix();
        result = result * 59 + ($isApiChangeFix == null ? 43 : ((Object)$isApiChangeFix).hashCode());
        Project $project = this.getProject();
        result = result * 59 + ($project == null ? 43 : $project.hashCode());
        String $agent = this.getAgent();
        result = result * 59 + ($agent == null ? 43 : $agent.hashCode());
        String $model = this.getModel();
        result = result * 59 + ($model == null ? 43 : $model.hashCode());
        String $type = this.getType();
        result = result * 59 + ($type == null ? 43 : $type.hashCode());
        ModelParameter $modelParameter = this.getModelParameter();
        result = result * 59 + ($modelParameter == null ? 43 : ((Object)$modelParameter).hashCode());
        String $chatId = this.getChatId();
        result = result * 59 + ($chatId == null ? 43 : $chatId.hashCode());
        String $userInput = this.getUserInput();
        result = result * 59 + ($userInput == null ? 43 : $userInput.hashCode());
        ImageInfo $imageInput = this.getImageInput();
        result = result * 59 + ($imageInput == null ? 43 : ((Object)$imageInput).hashCode());
        List<FileInfo> $selectedFileList = this.getSelectedFileList();
        result = result * 59 + ($selectedFileList == null ? 43 : ((Object)$selectedFileList).hashCode());
        List<String> $knowledgeBaseList = this.getKnowledgeBaseList();
        result = result * 59 + ($knowledgeBaseList == null ? 43 : ((Object)$knowledgeBaseList).hashCode());
        FileInfo $cursorContext = this.getCursorContext();
        result = result * 59 + ($cursorContext == null ? 43 : ((Object)$cursorContext).hashCode());
        String $apiChangeFixContext = this.getApiChangeFixContext();
        result = result * 59 + ($apiChangeFixContext == null ? 43 : $apiChangeFixContext.hashCode());
        String $menuTask = this.getMenuTask();
        result = result * 59 + ($menuTask == null ? 43 : $menuTask.hashCode());
        String $promptReferenceContext = this.getPromptReferenceContext();
        result = result * 59 + ($promptReferenceContext == null ? 43 : $promptReferenceContext.hashCode());
        Map<String, Object> $metaData = this.getMetaData();
        result = result * 59 + ($metaData == null ? 43 : ((Object)$metaData).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "AgentChatRequest(project=" + String.valueOf(this.getProject()) + ", agent=" + this.getAgent() + ", model=" + this.getModel() + ", type=" + this.getType() + ", modelParameter=" + String.valueOf(this.getModelParameter()) + ", chatId=" + this.getChatId() + ", userInput=" + this.getUserInput() + ", imageInput=" + String.valueOf(this.getImageInput()) + ", selectedFileList=" + String.valueOf(this.getSelectedFileList()) + ", knowledgeBaseList=" + String.valueOf(this.getKnowledgeBaseList()) + ", reAnswer=" + this.getReAnswer() + ", enableThinking=" + this.getEnableThinking() + ", cursorContext=" + String.valueOf(this.getCursorContext()) + ", isCompileFix=" + this.getIsCompileFix() + ", isApiChangeFix=" + this.getIsApiChangeFix() + ", apiChangeFixContext=" + this.getApiChangeFixContext() + ", menuTask=" + this.getMenuTask() + ", promptReferenceContext=" + this.getPromptReferenceContext() + ", metaData=" + String.valueOf(this.getMetaData()) + ")";
    }

    @Generated
    public static class AgentChatRequestBuilder {
        @Generated
        private Project project;
        @Generated
        private String agent;
        @Generated
        private String model;
        @Generated
        private String type;
        @Generated
        private ModelParameter modelParameter;
        @Generated
        private String chatId;
        @Generated
        private String userInput;
        @Generated
        private ImageInfo imageInput;
        @Generated
        private List<FileInfo> selectedFileList;
        @Generated
        private List<String> knowledgeBaseList;
        @Generated
        private Boolean reAnswer;
        @Generated
        private Boolean enableThinking;
        @Generated
        private FileInfo cursorContext;
        @Generated
        private Boolean isCompileFix;
        @Generated
        private Boolean isApiChangeFix;
        @Generated
        private String apiChangeFixContext;
        @Generated
        private String menuTask;
        @Generated
        private String promptReferenceContext;
        @Generated
        private Map<String, Object> metaData;

        @Generated
        AgentChatRequestBuilder() {
        }

        @Generated
        public AgentChatRequestBuilder project(Project project) {
            this.project = project;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder agent(String agent) {
            this.agent = agent;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder model(String model) {
            this.model = model;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder type(String type) {
            this.type = type;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder modelParameter(ModelParameter modelParameter) {
            this.modelParameter = modelParameter;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder userInput(String userInput) {
            this.userInput = userInput;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder imageInput(ImageInfo imageInput) {
            this.imageInput = imageInput;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder selectedFileList(List<FileInfo> selectedFileList) {
            this.selectedFileList = selectedFileList;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder knowledgeBaseList(List<String> knowledgeBaseList) {
            this.knowledgeBaseList = knowledgeBaseList;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder reAnswer(Boolean reAnswer) {
            this.reAnswer = reAnswer;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder enableThinking(Boolean enableThinking) {
            this.enableThinking = enableThinking;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder cursorContext(FileInfo cursorContext) {
            this.cursorContext = cursorContext;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder isCompileFix(Boolean isCompileFix) {
            this.isCompileFix = isCompileFix;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder isApiChangeFix(Boolean isApiChangeFix) {
            this.isApiChangeFix = isApiChangeFix;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder apiChangeFixContext(String apiChangeFixContext) {
            this.apiChangeFixContext = apiChangeFixContext;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder menuTask(String menuTask) {
            this.menuTask = menuTask;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder promptReferenceContext(String promptReferenceContext) {
            this.promptReferenceContext = promptReferenceContext;
            return this;
        }

        @Generated
        public AgentChatRequestBuilder metaData(Map<String, Object> metaData) {
            this.metaData = metaData;
            return this;
        }

        @Generated
        public AgentChatRequest build() {
            return new AgentChatRequest(this.project, this.agent, this.model, this.type, this.modelParameter, this.chatId, this.userInput, this.imageInput, this.selectedFileList, this.knowledgeBaseList, this.reAnswer, this.enableThinking, this.cursorContext, this.isCompileFix, this.isApiChangeFix, this.apiChangeFixContext, this.menuTask, this.promptReferenceContext, this.metaData);
        }

        @Generated
        public String toString() {
            return "AgentChatRequest.AgentChatRequestBuilder(project=" + String.valueOf(this.project) + ", agent=" + this.agent + ", model=" + this.model + ", type=" + this.type + ", modelParameter=" + String.valueOf(this.modelParameter) + ", chatId=" + this.chatId + ", userInput=" + this.userInput + ", imageInput=" + String.valueOf(this.imageInput) + ", selectedFileList=" + String.valueOf(this.selectedFileList) + ", knowledgeBaseList=" + String.valueOf(this.knowledgeBaseList) + ", reAnswer=" + this.reAnswer + ", enableThinking=" + this.enableThinking + ", cursorContext=" + String.valueOf(this.cursorContext) + ", isCompileFix=" + this.isCompileFix + ", isApiChangeFix=" + this.isApiChangeFix + ", apiChangeFixContext=" + this.apiChangeFixContext + ", menuTask=" + this.menuTask + ", promptReferenceContext=" + this.promptReferenceContext + ", metaData=" + String.valueOf(this.metaData) + ")";
        }
    }
}

