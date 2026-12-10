/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.data.message.AiMessage
 *  dev.langchain4j.data.message.ChatMessage
 *  dev.langchain4j.data.message.UserMessage
 *  dev.langchain4j.memory.ChatMemory
 *  dev.langchain4j.memory.chat.MessageWindowChatMemory
 *  dev.langchain4j.model.output.TokenUsage
 *  dev.langchain4j.store.memory.chat.ChatMemoryStore
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.agent.model;

import com.huawei.codegenie.infrastructure.agent.chat.model.FileInfo;
import com.huawei.codegenie.infrastructure.agent.model.AgentContextParam;
import com.huawei.codegenie.infrastructure.agent.model.AgentExecutionState;
import com.huawei.codegenie.infrastructure.agent.store.CacheChatMemoryStore;
import com.huawei.codegenie.infrastructure.agent.store.PersistentChatMemoryStore;
import com.huawei.codegenie.infrastructure.commands.model.Command;
import com.huawei.codegenie.infrastructure.llm.model.bo.LLMResponse;
import com.huawei.codegenie.infrastructure.memorysystem.core.langchain4j.LongTermChatMemory;
import dev.langchain4j.data.message.AiMessage;
import dev.langchain4j.data.message.ChatMessage;
import dev.langchain4j.data.message.UserMessage;
import dev.langchain4j.memory.ChatMemory;
import dev.langchain4j.memory.chat.MessageWindowChatMemory;
import dev.langchain4j.model.output.TokenUsage;
import dev.langchain4j.store.memory.chat.ChatMemoryStore;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.locks.ReadWriteLock;
import lombok.Generated;

public class AgentContext {
    private static final String CONTEXT = "@Context";
    private String chatId;
    private String sessionId;
    private List<ChatMessage> messages;
    private TokenUsage tokenUsage;
    private long executeTime;
    private long firstResponseTime;
    private long step;
    private AgentExecutionState agentExecutionState;
    private List<ChatMessage> snapshotMessages;
    private String snapshotQuestion;
    private String originQuestion;
    private String menuTask;
    private LLMResponse finalLLMResponse;
    private ChatMemory chatMemory;
    private final Map<String, AgentContext> subAgentContext = new ConcurrentHashMap<String, AgentContext>();
    private final ReadWriteLock lock;
    private final Map<String, Object> invocationState = new ConcurrentHashMap<String, Object>();
    private String finalResponse;
    private Boolean needRetrieve;
    private List<String> retrievedKnowledgeBases;
    private List<FileInfo> retrievedFiles;
    private String apiChangeFixContext;
    private boolean isApiChangeFix;
    private String promptReferenceContext;
    private Command command;
    private String model;

    public static AgentContext initAgentContext(AgentContextParam agentContextParam) {
        return AgentContext.builder().chatId(agentContextParam.getChatId()).agentExecutionState(AgentExecutionState.INIT).messages(new ArrayList<ChatMessage>()).snapshotMessages(new ArrayList<ChatMessage>()).step(0L).firstResponseTime(0L).executeTime(0L).chatMemory(AgentContext.getChatMemory(agentContextParam)).needRetrieve(false).build();
    }

    private static ChatMemory generateLongTermMemory(AgentContextParam agentContextParam) {
        return LongTermChatMemory.builder().chatId(agentContextParam.getChatId()).agentType(agentContextParam.getAgentType()).project(agentContextParam.getProject()).llmService(agentContextParam.getLlmService()).modelParameter(agentContextParam.getModelParameter()).store(PersistentChatMemoryStore.getInstance()).build();
    }

    private static ChatMemory getChatMemory(AgentContextParam agentContextParam) {
        if (!agentContextParam.getNeedPersistStore().booleanValue()) {
            return AgentContext.generateCacheMemory(agentContextParam.getChatId());
        }
        return AgentContext.generateLongTermMemory(agentContextParam);
    }

    private static ChatMemory generateCacheMemory(String chatId) {
        return MessageWindowChatMemory.builder().id((Object)chatId).maxMessages(Integer.valueOf(100)).chatMemoryStore((ChatMemoryStore)CacheChatMemoryStore.getInstance()).build();
    }

    public AgentContext writeRetrievedKnowledgeBases(List<String> knowledgeBases) {
        this.setRetrievedKnowledgeBases(knowledgeBases);
        for (AgentContext subContext : this.subAgentContext.values()) {
            subContext.setRetrievedKnowledgeBases(knowledgeBases);
        }
        return this;
    }

    public AgentContext writeRetrievedFiles(List<FileInfo> retrievedFiles) {
        this.setRetrievedFiles(retrievedFiles);
        for (AgentContext subContext : this.subAgentContext.values()) {
            subContext.setRetrievedFiles(retrievedFiles);
        }
        return this;
    }

    public AgentContext writeUserInput(String userInput, Boolean needReAnswer) {
        this.originQuestion = Boolean.TRUE.equals(needReAnswer) ? String.format(Locale.ROOT, "Please regenerate the response in a different way for: %s", userInput) : userInput;
        return this;
    }

    public AgentContext writePromptReferenceContext(String promptReferenceContext) {
        this.promptReferenceContext = promptReferenceContext;
        return this;
    }

    public AgentContext writeApiChangeFixContext(String apiChangeFixContext) {
        this.apiChangeFixContext = apiChangeFixContext;
        return this;
    }

    public AgentContext writeIsApiChangeFix(Boolean isApiChangeFix) {
        this.isApiChangeFix = isApiChangeFix;
        return this;
    }

    public AgentContext writeCommand(Command command) {
        this.command = command;
        return this;
    }

    public void writeContext(String agent, AgentContext context) {
        this.subAgentContext.put(agent + CONTEXT, context);
    }

    public AgentContext readContext(String agent) {
        return this.subAgentContext.get(agent + CONTEXT);
    }

    public Object memoryId() {
        return this.chatId;
    }

    public AgentContext writeState(String key, Object value) {
        if (value == null) {
            this.invocationState.remove(key);
        } else {
            this.invocationState.put(key, value);
        }
        return this;
    }

    public void writeStates(Map<String, Object> states) {
        this.invocationState.putAll(states);
    }

    public boolean hasState(String key) {
        String s;
        Object value = this.invocationState.get(key);
        return null != value && (!(value instanceof String) || !(s = (String)value).isBlank());
    }

    public Object readState(String state) {
        return this.invocationState.get(state);
    }

    public <T> T readState(String state, T stateValue) {
        return (T)this.invocationState.getOrDefault(state, stateValue);
    }

    public Map<String, Object> state() {
        return this.invocationState;
    }

    public String contextAsConversation(String agentName) {
        StringBuilder stringBuilder = new StringBuilder();
        for (ChatMessage message : this.snapshotMessages) {
            if (message instanceof UserMessage) {
                UserMessage userMessage = (UserMessage)message;
                stringBuilder.append("User: \"").append(userMessage.singleText()).append("\"\n");
                continue;
            }
            if (!(message instanceof AiMessage)) continue;
            AiMessage aiMessage = (AiMessage)message;
            stringBuilder.append(agentName).append(" agent: \"").append(aiMessage.text()).append("\"\n");
        }
        return stringBuilder.toString();
    }

    @Generated
    AgentContext(String chatId, String sessionId, List<ChatMessage> messages, TokenUsage tokenUsage, long executeTime, long firstResponseTime, long step, AgentExecutionState agentExecutionState, List<ChatMessage> snapshotMessages, String snapshotQuestion, String originQuestion, String menuTask, LLMResponse finalLLMResponse, ChatMemory chatMemory, ReadWriteLock lock, String finalResponse, Boolean needRetrieve, List<String> retrievedKnowledgeBases, List<FileInfo> retrievedFiles, String apiChangeFixContext, boolean isApiChangeFix, String promptReferenceContext, Command command, String model) {
        this.chatId = chatId;
        this.sessionId = sessionId;
        this.messages = messages;
        this.tokenUsage = tokenUsage;
        this.executeTime = executeTime;
        this.firstResponseTime = firstResponseTime;
        this.step = step;
        this.agentExecutionState = agentExecutionState;
        this.snapshotMessages = snapshotMessages;
        this.snapshotQuestion = snapshotQuestion;
        this.originQuestion = originQuestion;
        this.menuTask = menuTask;
        this.finalLLMResponse = finalLLMResponse;
        this.chatMemory = chatMemory;
        this.lock = lock;
        this.finalResponse = finalResponse;
        this.needRetrieve = needRetrieve;
        this.retrievedKnowledgeBases = retrievedKnowledgeBases;
        this.retrievedFiles = retrievedFiles;
        this.apiChangeFixContext = apiChangeFixContext;
        this.isApiChangeFix = isApiChangeFix;
        this.promptReferenceContext = promptReferenceContext;
        this.command = command;
        this.model = model;
    }

    @Generated
    public static AgentContextBuilder builder() {
        return new AgentContextBuilder();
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
    public List<ChatMessage> getMessages() {
        return this.messages;
    }

    @Generated
    public TokenUsage getTokenUsage() {
        return this.tokenUsage;
    }

    @Generated
    public long getExecuteTime() {
        return this.executeTime;
    }

    @Generated
    public long getFirstResponseTime() {
        return this.firstResponseTime;
    }

    @Generated
    public long getStep() {
        return this.step;
    }

    @Generated
    public AgentExecutionState getAgentExecutionState() {
        return this.agentExecutionState;
    }

    @Generated
    public List<ChatMessage> getSnapshotMessages() {
        return this.snapshotMessages;
    }

    @Generated
    public String getSnapshotQuestion() {
        return this.snapshotQuestion;
    }

    @Generated
    public String getOriginQuestion() {
        return this.originQuestion;
    }

    @Generated
    public String getMenuTask() {
        return this.menuTask;
    }

    @Generated
    public LLMResponse getFinalLLMResponse() {
        return this.finalLLMResponse;
    }

    @Generated
    public ChatMemory getChatMemory() {
        return this.chatMemory;
    }

    @Generated
    public Map<String, AgentContext> getSubAgentContext() {
        return this.subAgentContext;
    }

    @Generated
    public ReadWriteLock getLock() {
        return this.lock;
    }

    @Generated
    public Map<String, Object> getInvocationState() {
        return this.invocationState;
    }

    @Generated
    public String getFinalResponse() {
        return this.finalResponse;
    }

    @Generated
    public Boolean getNeedRetrieve() {
        return this.needRetrieve;
    }

    @Generated
    public List<String> getRetrievedKnowledgeBases() {
        return this.retrievedKnowledgeBases;
    }

    @Generated
    public List<FileInfo> getRetrievedFiles() {
        return this.retrievedFiles;
    }

    @Generated
    public String getApiChangeFixContext() {
        return this.apiChangeFixContext;
    }

    @Generated
    public boolean isApiChangeFix() {
        return this.isApiChangeFix;
    }

    @Generated
    public String getPromptReferenceContext() {
        return this.promptReferenceContext;
    }

    @Generated
    public Command getCommand() {
        return this.command;
    }

    @Generated
    public String getModel() {
        return this.model;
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
    public void setMessages(List<ChatMessage> messages) {
        this.messages = messages;
    }

    @Generated
    public void setTokenUsage(TokenUsage tokenUsage) {
        this.tokenUsage = tokenUsage;
    }

    @Generated
    public void setExecuteTime(long executeTime) {
        this.executeTime = executeTime;
    }

    @Generated
    public void setFirstResponseTime(long firstResponseTime) {
        this.firstResponseTime = firstResponseTime;
    }

    @Generated
    public void setStep(long step) {
        this.step = step;
    }

    @Generated
    public void setAgentExecutionState(AgentExecutionState agentExecutionState) {
        this.agentExecutionState = agentExecutionState;
    }

    @Generated
    public void setSnapshotMessages(List<ChatMessage> snapshotMessages) {
        this.snapshotMessages = snapshotMessages;
    }

    @Generated
    public void setSnapshotQuestion(String snapshotQuestion) {
        this.snapshotQuestion = snapshotQuestion;
    }

    @Generated
    public void setOriginQuestion(String originQuestion) {
        this.originQuestion = originQuestion;
    }

    @Generated
    public void setMenuTask(String menuTask) {
        this.menuTask = menuTask;
    }

    @Generated
    public void setFinalLLMResponse(LLMResponse finalLLMResponse) {
        this.finalLLMResponse = finalLLMResponse;
    }

    @Generated
    public void setChatMemory(ChatMemory chatMemory) {
        this.chatMemory = chatMemory;
    }

    @Generated
    public void setFinalResponse(String finalResponse) {
        this.finalResponse = finalResponse;
    }

    @Generated
    public void setNeedRetrieve(Boolean needRetrieve) {
        this.needRetrieve = needRetrieve;
    }

    @Generated
    public void setRetrievedKnowledgeBases(List<String> retrievedKnowledgeBases) {
        this.retrievedKnowledgeBases = retrievedKnowledgeBases;
    }

    @Generated
    public void setRetrievedFiles(List<FileInfo> retrievedFiles) {
        this.retrievedFiles = retrievedFiles;
    }

    @Generated
    public void setApiChangeFixContext(String apiChangeFixContext) {
        this.apiChangeFixContext = apiChangeFixContext;
    }

    @Generated
    public void setApiChangeFix(boolean isApiChangeFix) {
        this.isApiChangeFix = isApiChangeFix;
    }

    @Generated
    public void setPromptReferenceContext(String promptReferenceContext) {
        this.promptReferenceContext = promptReferenceContext;
    }

    @Generated
    public void setCommand(Command command) {
        this.command = command;
    }

    @Generated
    public void setModel(String model) {
        this.model = model;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof AgentContext)) {
            return false;
        }
        AgentContext other = (AgentContext)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.getExecuteTime() != other.getExecuteTime()) {
            return false;
        }
        if (this.getFirstResponseTime() != other.getFirstResponseTime()) {
            return false;
        }
        if (this.getStep() != other.getStep()) {
            return false;
        }
        if (this.isApiChangeFix() != other.isApiChangeFix()) {
            return false;
        }
        Boolean this$needRetrieve = this.getNeedRetrieve();
        Boolean other$needRetrieve = other.getNeedRetrieve();
        if (this$needRetrieve == null ? other$needRetrieve != null : !((Object)this$needRetrieve).equals(other$needRetrieve)) {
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
        List<ChatMessage> this$messages = this.getMessages();
        List<ChatMessage> other$messages = other.getMessages();
        if (this$messages == null ? other$messages != null : !((Object)this$messages).equals(other$messages)) {
            return false;
        }
        TokenUsage this$tokenUsage = this.getTokenUsage();
        TokenUsage other$tokenUsage = other.getTokenUsage();
        if (this$tokenUsage == null ? other$tokenUsage != null : !this$tokenUsage.equals(other$tokenUsage)) {
            return false;
        }
        AgentExecutionState this$agentExecutionState = this.getAgentExecutionState();
        AgentExecutionState other$agentExecutionState = other.getAgentExecutionState();
        if (this$agentExecutionState == null ? other$agentExecutionState != null : !((Object)((Object)this$agentExecutionState)).equals((Object)other$agentExecutionState)) {
            return false;
        }
        List<ChatMessage> this$snapshotMessages = this.getSnapshotMessages();
        List<ChatMessage> other$snapshotMessages = other.getSnapshotMessages();
        if (this$snapshotMessages == null ? other$snapshotMessages != null : !((Object)this$snapshotMessages).equals(other$snapshotMessages)) {
            return false;
        }
        String this$snapshotQuestion = this.getSnapshotQuestion();
        String other$snapshotQuestion = other.getSnapshotQuestion();
        if (this$snapshotQuestion == null ? other$snapshotQuestion != null : !this$snapshotQuestion.equals(other$snapshotQuestion)) {
            return false;
        }
        String this$originQuestion = this.getOriginQuestion();
        String other$originQuestion = other.getOriginQuestion();
        if (this$originQuestion == null ? other$originQuestion != null : !this$originQuestion.equals(other$originQuestion)) {
            return false;
        }
        String this$menuTask = this.getMenuTask();
        String other$menuTask = other.getMenuTask();
        if (this$menuTask == null ? other$menuTask != null : !this$menuTask.equals(other$menuTask)) {
            return false;
        }
        LLMResponse this$finalLLMResponse = this.getFinalLLMResponse();
        LLMResponse other$finalLLMResponse = other.getFinalLLMResponse();
        if (this$finalLLMResponse == null ? other$finalLLMResponse != null : !((Object)this$finalLLMResponse).equals(other$finalLLMResponse)) {
            return false;
        }
        ChatMemory this$chatMemory = this.getChatMemory();
        ChatMemory other$chatMemory = other.getChatMemory();
        if (this$chatMemory == null ? other$chatMemory != null : !this$chatMemory.equals(other$chatMemory)) {
            return false;
        }
        Map<String, AgentContext> this$subAgentContext = this.getSubAgentContext();
        Map<String, AgentContext> other$subAgentContext = other.getSubAgentContext();
        if (this$subAgentContext == null ? other$subAgentContext != null : !((Object)this$subAgentContext).equals(other$subAgentContext)) {
            return false;
        }
        ReadWriteLock this$lock = this.getLock();
        ReadWriteLock other$lock = other.getLock();
        if (this$lock == null ? other$lock != null : !this$lock.equals(other$lock)) {
            return false;
        }
        Map<String, Object> this$invocationState = this.getInvocationState();
        Map<String, Object> other$invocationState = other.getInvocationState();
        if (this$invocationState == null ? other$invocationState != null : !((Object)this$invocationState).equals(other$invocationState)) {
            return false;
        }
        String this$finalResponse = this.getFinalResponse();
        String other$finalResponse = other.getFinalResponse();
        if (this$finalResponse == null ? other$finalResponse != null : !this$finalResponse.equals(other$finalResponse)) {
            return false;
        }
        List<String> this$retrievedKnowledgeBases = this.getRetrievedKnowledgeBases();
        List<String> other$retrievedKnowledgeBases = other.getRetrievedKnowledgeBases();
        if (this$retrievedKnowledgeBases == null ? other$retrievedKnowledgeBases != null : !((Object)this$retrievedKnowledgeBases).equals(other$retrievedKnowledgeBases)) {
            return false;
        }
        List<FileInfo> this$retrievedFiles = this.getRetrievedFiles();
        List<FileInfo> other$retrievedFiles = other.getRetrievedFiles();
        if (this$retrievedFiles == null ? other$retrievedFiles != null : !((Object)this$retrievedFiles).equals(other$retrievedFiles)) {
            return false;
        }
        String this$apiChangeFixContext = this.getApiChangeFixContext();
        String other$apiChangeFixContext = other.getApiChangeFixContext();
        if (this$apiChangeFixContext == null ? other$apiChangeFixContext != null : !this$apiChangeFixContext.equals(other$apiChangeFixContext)) {
            return false;
        }
        String this$promptReferenceContext = this.getPromptReferenceContext();
        String other$promptReferenceContext = other.getPromptReferenceContext();
        if (this$promptReferenceContext == null ? other$promptReferenceContext != null : !this$promptReferenceContext.equals(other$promptReferenceContext)) {
            return false;
        }
        Command this$command = this.getCommand();
        Command other$command = other.getCommand();
        if (this$command == null ? other$command != null : !((Object)this$command).equals(other$command)) {
            return false;
        }
        String this$model = this.getModel();
        String other$model = other.getModel();
        return !(this$model == null ? other$model != null : !this$model.equals(other$model));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof AgentContext;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        long $executeTime = this.getExecuteTime();
        result = result * 59 + (int)($executeTime >>> 32 ^ $executeTime);
        long $firstResponseTime = this.getFirstResponseTime();
        result = result * 59 + (int)($firstResponseTime >>> 32 ^ $firstResponseTime);
        long $step = this.getStep();
        result = result * 59 + (int)($step >>> 32 ^ $step);
        result = result * 59 + (this.isApiChangeFix() ? 79 : 97);
        Boolean $needRetrieve = this.getNeedRetrieve();
        result = result * 59 + ($needRetrieve == null ? 43 : ((Object)$needRetrieve).hashCode());
        String $chatId = this.getChatId();
        result = result * 59 + ($chatId == null ? 43 : $chatId.hashCode());
        String $sessionId = this.getSessionId();
        result = result * 59 + ($sessionId == null ? 43 : $sessionId.hashCode());
        List<ChatMessage> $messages = this.getMessages();
        result = result * 59 + ($messages == null ? 43 : ((Object)$messages).hashCode());
        TokenUsage $tokenUsage = this.getTokenUsage();
        result = result * 59 + ($tokenUsage == null ? 43 : $tokenUsage.hashCode());
        AgentExecutionState $agentExecutionState = this.getAgentExecutionState();
        result = result * 59 + ($agentExecutionState == null ? 43 : ((Object)((Object)$agentExecutionState)).hashCode());
        List<ChatMessage> $snapshotMessages = this.getSnapshotMessages();
        result = result * 59 + ($snapshotMessages == null ? 43 : ((Object)$snapshotMessages).hashCode());
        String $snapshotQuestion = this.getSnapshotQuestion();
        result = result * 59 + ($snapshotQuestion == null ? 43 : $snapshotQuestion.hashCode());
        String $originQuestion = this.getOriginQuestion();
        result = result * 59 + ($originQuestion == null ? 43 : $originQuestion.hashCode());
        String $menuTask = this.getMenuTask();
        result = result * 59 + ($menuTask == null ? 43 : $menuTask.hashCode());
        LLMResponse $finalLLMResponse = this.getFinalLLMResponse();
        result = result * 59 + ($finalLLMResponse == null ? 43 : ((Object)$finalLLMResponse).hashCode());
        ChatMemory $chatMemory = this.getChatMemory();
        result = result * 59 + ($chatMemory == null ? 43 : $chatMemory.hashCode());
        Map<String, AgentContext> $subAgentContext = this.getSubAgentContext();
        result = result * 59 + ($subAgentContext == null ? 43 : ((Object)$subAgentContext).hashCode());
        ReadWriteLock $lock = this.getLock();
        result = result * 59 + ($lock == null ? 43 : $lock.hashCode());
        Map<String, Object> $invocationState = this.getInvocationState();
        result = result * 59 + ($invocationState == null ? 43 : ((Object)$invocationState).hashCode());
        String $finalResponse = this.getFinalResponse();
        result = result * 59 + ($finalResponse == null ? 43 : $finalResponse.hashCode());
        List<String> $retrievedKnowledgeBases = this.getRetrievedKnowledgeBases();
        result = result * 59 + ($retrievedKnowledgeBases == null ? 43 : ((Object)$retrievedKnowledgeBases).hashCode());
        List<FileInfo> $retrievedFiles = this.getRetrievedFiles();
        result = result * 59 + ($retrievedFiles == null ? 43 : ((Object)$retrievedFiles).hashCode());
        String $apiChangeFixContext = this.getApiChangeFixContext();
        result = result * 59 + ($apiChangeFixContext == null ? 43 : $apiChangeFixContext.hashCode());
        String $promptReferenceContext = this.getPromptReferenceContext();
        result = result * 59 + ($promptReferenceContext == null ? 43 : $promptReferenceContext.hashCode());
        Command $command = this.getCommand();
        result = result * 59 + ($command == null ? 43 : ((Object)$command).hashCode());
        String $model = this.getModel();
        result = result * 59 + ($model == null ? 43 : $model.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "AgentContext(chatId=" + this.getChatId() + ", sessionId=" + this.getSessionId() + ", messages=" + String.valueOf(this.getMessages()) + ", tokenUsage=" + String.valueOf(this.getTokenUsage()) + ", executeTime=" + this.getExecuteTime() + ", firstResponseTime=" + this.getFirstResponseTime() + ", step=" + this.getStep() + ", agentExecutionState=" + String.valueOf((Object)this.getAgentExecutionState()) + ", snapshotMessages=" + String.valueOf(this.getSnapshotMessages()) + ", snapshotQuestion=" + this.getSnapshotQuestion() + ", originQuestion=" + this.getOriginQuestion() + ", menuTask=" + this.getMenuTask() + ", finalLLMResponse=" + String.valueOf(this.getFinalLLMResponse()) + ", chatMemory=" + String.valueOf(this.getChatMemory()) + ", subAgentContext=" + String.valueOf(this.getSubAgentContext()) + ", lock=" + String.valueOf(this.getLock()) + ", invocationState=" + String.valueOf(this.getInvocationState()) + ", finalResponse=" + this.getFinalResponse() + ", needRetrieve=" + this.getNeedRetrieve() + ", retrievedKnowledgeBases=" + String.valueOf(this.getRetrievedKnowledgeBases()) + ", retrievedFiles=" + String.valueOf(this.getRetrievedFiles()) + ", apiChangeFixContext=" + this.getApiChangeFixContext() + ", isApiChangeFix=" + this.isApiChangeFix() + ", promptReferenceContext=" + this.getPromptReferenceContext() + ", command=" + String.valueOf(this.getCommand()) + ", model=" + this.getModel() + ")";
    }

    @Generated
    public static class AgentContextBuilder {
        @Generated
        private String chatId;
        @Generated
        private String sessionId;
        @Generated
        private List<ChatMessage> messages;
        @Generated
        private TokenUsage tokenUsage;
        @Generated
        private long executeTime;
        @Generated
        private long firstResponseTime;
        @Generated
        private long step;
        @Generated
        private AgentExecutionState agentExecutionState;
        @Generated
        private List<ChatMessage> snapshotMessages;
        @Generated
        private String snapshotQuestion;
        @Generated
        private String originQuestion;
        @Generated
        private String menuTask;
        @Generated
        private LLMResponse finalLLMResponse;
        @Generated
        private ChatMemory chatMemory;
        @Generated
        private ReadWriteLock lock;
        @Generated
        private String finalResponse;
        @Generated
        private Boolean needRetrieve;
        @Generated
        private List<String> retrievedKnowledgeBases;
        @Generated
        private List<FileInfo> retrievedFiles;
        @Generated
        private String apiChangeFixContext;
        @Generated
        private boolean isApiChangeFix;
        @Generated
        private String promptReferenceContext;
        @Generated
        private Command command;
        @Generated
        private String model;

        @Generated
        AgentContextBuilder() {
        }

        @Generated
        public AgentContextBuilder chatId(String chatId) {
            this.chatId = chatId;
            return this;
        }

        @Generated
        public AgentContextBuilder sessionId(String sessionId) {
            this.sessionId = sessionId;
            return this;
        }

        @Generated
        public AgentContextBuilder messages(List<ChatMessage> messages) {
            this.messages = messages;
            return this;
        }

        @Generated
        public AgentContextBuilder tokenUsage(TokenUsage tokenUsage) {
            this.tokenUsage = tokenUsage;
            return this;
        }

        @Generated
        public AgentContextBuilder executeTime(long executeTime) {
            this.executeTime = executeTime;
            return this;
        }

        @Generated
        public AgentContextBuilder firstResponseTime(long firstResponseTime) {
            this.firstResponseTime = firstResponseTime;
            return this;
        }

        @Generated
        public AgentContextBuilder step(long step) {
            this.step = step;
            return this;
        }

        @Generated
        public AgentContextBuilder agentExecutionState(AgentExecutionState agentExecutionState) {
            this.agentExecutionState = agentExecutionState;
            return this;
        }

        @Generated
        public AgentContextBuilder snapshotMessages(List<ChatMessage> snapshotMessages) {
            this.snapshotMessages = snapshotMessages;
            return this;
        }

        @Generated
        public AgentContextBuilder snapshotQuestion(String snapshotQuestion) {
            this.snapshotQuestion = snapshotQuestion;
            return this;
        }

        @Generated
        public AgentContextBuilder originQuestion(String originQuestion) {
            this.originQuestion = originQuestion;
            return this;
        }

        @Generated
        public AgentContextBuilder menuTask(String menuTask) {
            this.menuTask = menuTask;
            return this;
        }

        @Generated
        public AgentContextBuilder finalLLMResponse(LLMResponse finalLLMResponse) {
            this.finalLLMResponse = finalLLMResponse;
            return this;
        }

        @Generated
        public AgentContextBuilder chatMemory(ChatMemory chatMemory) {
            this.chatMemory = chatMemory;
            return this;
        }

        @Generated
        public AgentContextBuilder lock(ReadWriteLock lock) {
            this.lock = lock;
            return this;
        }

        @Generated
        public AgentContextBuilder finalResponse(String finalResponse) {
            this.finalResponse = finalResponse;
            return this;
        }

        @Generated
        public AgentContextBuilder needRetrieve(Boolean needRetrieve) {
            this.needRetrieve = needRetrieve;
            return this;
        }

        @Generated
        public AgentContextBuilder retrievedKnowledgeBases(List<String> retrievedKnowledgeBases) {
            this.retrievedKnowledgeBases = retrievedKnowledgeBases;
            return this;
        }

        @Generated
        public AgentContextBuilder retrievedFiles(List<FileInfo> retrievedFiles) {
            this.retrievedFiles = retrievedFiles;
            return this;
        }

        @Generated
        public AgentContextBuilder apiChangeFixContext(String apiChangeFixContext) {
            this.apiChangeFixContext = apiChangeFixContext;
            return this;
        }

        @Generated
        public AgentContextBuilder isApiChangeFix(boolean isApiChangeFix) {
            this.isApiChangeFix = isApiChangeFix;
            return this;
        }

        @Generated
        public AgentContextBuilder promptReferenceContext(String promptReferenceContext) {
            this.promptReferenceContext = promptReferenceContext;
            return this;
        }

        @Generated
        public AgentContextBuilder command(Command command) {
            this.command = command;
            return this;
        }

        @Generated
        public AgentContextBuilder model(String model) {
            this.model = model;
            return this;
        }

        @Generated
        public AgentContext build() {
            return new AgentContext(this.chatId, this.sessionId, this.messages, this.tokenUsage, this.executeTime, this.firstResponseTime, this.step, this.agentExecutionState, this.snapshotMessages, this.snapshotQuestion, this.originQuestion, this.menuTask, this.finalLLMResponse, this.chatMemory, this.lock, this.finalResponse, this.needRetrieve, this.retrievedKnowledgeBases, this.retrievedFiles, this.apiChangeFixContext, this.isApiChangeFix, this.promptReferenceContext, this.command, this.model);
        }

        @Generated
        public String toString() {
            return "AgentContext.AgentContextBuilder(chatId=" + this.chatId + ", sessionId=" + this.sessionId + ", messages=" + String.valueOf(this.messages) + ", tokenUsage=" + String.valueOf(this.tokenUsage) + ", executeTime=" + this.executeTime + ", firstResponseTime=" + this.firstResponseTime + ", step=" + this.step + ", agentExecutionState=" + String.valueOf((Object)this.agentExecutionState) + ", snapshotMessages=" + String.valueOf(this.snapshotMessages) + ", snapshotQuestion=" + this.snapshotQuestion + ", originQuestion=" + this.originQuestion + ", menuTask=" + this.menuTask + ", finalLLMResponse=" + String.valueOf(this.finalLLMResponse) + ", chatMemory=" + String.valueOf(this.chatMemory) + ", lock=" + String.valueOf(this.lock) + ", finalResponse=" + this.finalResponse + ", needRetrieve=" + this.needRetrieve + ", retrievedKnowledgeBases=" + String.valueOf(this.retrievedKnowledgeBases) + ", retrievedFiles=" + String.valueOf(this.retrievedFiles) + ", apiChangeFixContext=" + this.apiChangeFixContext + ", isApiChangeFix=" + this.isApiChangeFix + ", promptReferenceContext=" + this.promptReferenceContext + ", command=" + String.valueOf(this.command) + ", model=" + this.model + ")";
        }
    }
}

