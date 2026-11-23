/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.google.re2j.Pattern
 *  com.huawei.codegenie.common.util.SingletonUtil
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.llm.processor;

import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.google.re2j.Pattern;
import com.huawei.codegenie.common.util.SingletonUtil;
import com.huawei.codegenie.infrastructure.agent.model.dto.SetSessionWhiteCommandRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.SetSnapshotToolExecuteModeRequest;
import com.huawei.codegenie.infrastructure.enums.BuiltInAdditionalParametersEnum;
import com.huawei.codegenie.infrastructure.enums.BuiltInTool;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEvent;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEventRequest;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteRequest;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteStatus;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolInvokeRequest;
import com.huawei.codegenie.infrastructure.llm.processor.ToolExecuteProcessor;
import com.huawei.codegenie.infrastructure.llm.processor.ToolInvokeProcessor;
import com.huawei.codegenie.infrastructure.tools.BuiltinToolManager;
import com.huawei.codegenie.infrastructure.tools.builtin.BuiltinToolConfigService;
import com.huawei.codegenie.infrastructure.tools.builtin.toolset.DeepReadTool;
import com.huawei.codegenie.infrastructure.tools.builtin.toolset.VerifyCompilationTool;
import com.huawei.codegenie.infrastructure.utils.ThreadUtil;
import com.intellij.openapi.project.Project;
import java.util.List;
import java.util.Map;
import java.util.concurrent.BlockingDeque;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.LinkedBlockingDeque;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.Lock;
import java.util.concurrent.locks.ReentrantLock;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class ToolCallbackProcessor {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ToolCallbackProcessor.class);
    private static final Pattern DANGEROUS_CHARS = Pattern.compile((String)"[;&|`$(){}\\[\\]<>\\n\\r]");
    private static volatile ToolCallbackProcessor toolCallbackProcessor = null;
    private final ConcurrentHashMap<String, BlockingDeque<ToolCallBackEvent>> toolCallBackEventMap = new ConcurrentHashMap();
    private final ConcurrentHashMap<String, Map<String, Boolean>> toolCallIdMap = new ConcurrentHashMap();
    private final ConcurrentHashMap<String, CompletableFuture<ToolCallBackEvent>> toolTaskMap = new ConcurrentHashMap();
    private final ConcurrentHashMap<String, LockInfo> chatIdLockMap = new ConcurrentHashMap();
    private final ConcurrentHashMap<String, Map<String, Boolean>> autoToolMap = new ConcurrentHashMap();
    private final ConcurrentHashMap<String, List<String>> whiteCommandMap = new ConcurrentHashMap();
    private volatile boolean isDebugTest = false;

    private ToolCallbackProcessor() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static ToolCallbackProcessor getInstance() {
        if (toolCallbackProcessor != null) return toolCallbackProcessor;
        Class<ToolCallbackProcessor> clazz = ToolCallbackProcessor.class;
        synchronized (ToolCallbackProcessor.class) {
            if (toolCallbackProcessor != null) return toolCallbackProcessor;
            toolCallbackProcessor = new ToolCallbackProcessor();
            // ** MonitorExit[var0] (shouldn't be in output)
            return toolCallbackProcessor;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public CompletableFuture<ToolCallBackEvent> invokeToolCallExecutor(ToolCallBackEventRequest toolCallBackEventRequest) {
        if (null == toolCallBackEventRequest) {
            log.warn("ToolCallBackEventRequest is null");
            return CompletableFuture.completedFuture(null);
        }
        String chatId = toolCallBackEventRequest.getChatId();
        this.toolCallBackEventMap.computeIfAbsent(chatId, k -> new LinkedBlockingDeque());
        this.toolCallIdMap.putIfAbsent(chatId, new ConcurrentHashMap());
        if (ToolExecuteStatus.SUBMITTED.equals((Object)toolCallBackEventRequest.getStatus())) {
            ToolCallBackEvent event = ToolCallBackEvent.builder().project(toolCallBackEventRequest.getProject()).chatId(chatId).name(toolCallBackEventRequest.getName()).toolCallId(toolCallBackEventRequest.getToolCallId()).parameters(toolCallBackEventRequest.getParameters()).status(ToolExecuteStatus.SUBMITTED).innerModel(toolCallBackEventRequest.isInnerModel()).build();
            this.toolCallIdMap.get(chatId).put(toolCallBackEventRequest.getToolCallId(), true);
            this.offerToolEvent(event);
        }
        LockInfo lock = this.chatIdLockMap.computeIfAbsent(chatId, k -> new LockInfo());
        lock.getLock().lock();
        log.info("Invoke callback tool, toolName: {}, chatId: {}, toolCallId: {}", new Object[]{toolCallBackEventRequest.getName(), chatId, toolCallBackEventRequest.getToolCallId()});
        CompletableFuture<ToolCallBackEvent> future = new CompletableFuture<ToolCallBackEvent>();
        this.toolTaskMap.put(chatId, future);
        try {
            ThreadUtil.execute(this.processToolStatus(toolCallBackEventRequest.getChatId(), future));
        }
        finally {
            lock.getCondition().signalAll();
            lock.getLock().unlock();
        }
        return future;
    }

    public boolean onCallToolPendingEvent(ToolInvokeRequest request) {
        if (null == request) {
            log.warn("On call tool pending event error");
            return false;
        }
        ToolCallBackEvent.ToolCallBackEventBuilder builder = ToolCallBackEvent.builder();
        builder.project(request.getProject());
        builder.agent(request.getAgent());
        builder.model(request.getModel());
        builder.chatId(request.getChatId());
        builder.name(request.getName());
        builder.toolCallId(request.getToolCallId());
        builder.parameters(request.getParameters());
        if (Boolean.TRUE.equals(request.getConfirmExecute())) {
            builder.status(ToolExecuteStatus.FINISHED);
        } else {
            builder.errorMessage("Tool call rejected by user. Status: failed. Reason: User explicitly denied permission for the %s tool in the user interface.".formatted(request.getName()));
            builder.status(ToolExecuteStatus.CANCELLED);
        }
        builder.resultType(request.getResultType());
        this.offerToolEvent(builder.build());
        return true;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void offerToolEvent(ToolCallBackEvent eventResult) {
        if (null == eventResult) {
            log.warn("Tool callback event is null");
        } else if (null == eventResult.getChatId()) {
            log.warn("Tool callback event chatId is null");
        } else if (null == this.toolCallIdMap.get(eventResult.getChatId()) || !this.toolCallIdMap.get(eventResult.getChatId()).containsKey(eventResult.getToolCallId())) {
            log.warn("Tool callback event toolCallId is not exist, chatId: {}, toolCallId: {}", (Object)eventResult.getChatId(), (Object)eventResult.getToolCallId());
        } else {
            String lockKey = eventResult.getChatId();
            LockInfo lock = this.chatIdLockMap.computeIfAbsent(lockKey, k -> new LockInfo());
            try {
                lock.getLock().lock();
                boolean isOffered = this.toolCallBackEventMap.get(eventResult.getChatId()).offer(eventResult);
                if (isOffered) {
                    return;
                }
                log.warn("Tool callback event is not offered, chatId: {}", (Object)eventResult.getChatId());
            }
            finally {
                lock.getCondition().signalAll();
                lock.getLock().unlock();
            }
        }
    }

    private Runnable processToolStatus(String chatId, CompletableFuture<ToolCallBackEvent> toolFuture) {
        return () -> {
            try {
                block8: while (true) {
                    ToolCallBackEvent event;
                    if (null == (event = this.toolCallBackEventMap.get(chatId).poll(5L, TimeUnit.MINUTES))) {
                        continue;
                    }
                    switch (event.getStatus()) {
                        case SUBMITTED: {
                            this.processToolSubmitted(event);
                            continue block8;
                        }
                        case FINISHED: {
                            this.processToolFinished(event);
                            continue block8;
                        }
                        case CANCELLED: {
                            this.processToolCancelled(event);
                            continue block8;
                        }
                        case SUCCESS: {
                            this.processToolSuccess(event);
                            toolFuture.complete(event);
                            break block8;
                        }
                        default: {
                            this.processToolError(event);
                            toolFuture.complete(event);
                            break block8;
                        }
                    }
                    break;
                }
            }
            catch (InterruptedException e) {
                log.warn("Wait tool event result error, withInterruptedException with {}", (Object)chatId);
                Thread.currentThread().interrupt();
            }
        };
    }

    private void processToolError(ToolCallBackEvent event) {
        log.warn("Tool execute with error, chatId: {}, toolName: {}, toolCallId: {}", new Object[]{event.getChatId(), event.getName(), event.getToolCallId()});
        this.toolCallIdMap.get(event.getChatId()).remove(event.getToolCallId());
        ((ToolInvokeProcessor)SingletonUtil.getInstance(ToolInvokeProcessor.class, (Object[])new Object[0])).invokeToolResultEvent(event);
    }

    private void processToolFinished(ToolCallBackEvent event) {
        ToolCallbackProcessor.injectParameters(event.getProject(), event);
        log.info("User has successfully used the tool, start executing {} tool", (Object)event.getName());
        this.executeTool(event);
    }

    private void processToolSuccess(ToolCallBackEvent event) {
        log.info("Tool execute is success, chatId: {}, toolName: {}, toolCallId: {}", new Object[]{event.getChatId(), event.getName(), event.getToolCallId()});
        this.toolCallIdMap.get(event.getChatId()).remove(event.getToolCallId());
        ((ToolInvokeProcessor)SingletonUtil.getInstance(ToolInvokeProcessor.class, (Object[])new Object[0])).invokeToolResultEvent(event);
    }

    private void processToolCancelled(ToolCallBackEvent event) {
        log.info("Tool execute is cancelled, chatId: {}, toolName: {}, toolCallId: {}", new Object[]{event.getChatId(), event.getName(), event.getToolCallId()});
        this.offerToolErrorEvent(event);
    }

    private void processToolSubmitted(ToolCallBackEvent event) {
        this.parametersTrans(event);
        if (this.isDebugTest) {
            log.info("Default authorization in maintenance and test mode");
            event.setNeedAuthorize(false);
        } else {
            event.setNeedAuthorize(this.isNeedAuthorize(event));
        }
        event.setResultType(BuiltinToolManager.getBuiltinToolResType(event.getName()));
        boolean result = ((ToolInvokeProcessor)SingletonUtil.getInstance(ToolInvokeProcessor.class, (Object[])new Object[0])).invokeToolPendingEvent(event);
        if (!result) {
            event.setErrorMessage("Invoke tool pending event error, before status is SUBMITTED");
            this.offerToolErrorEvent(event);
            return;
        }
        if (this.isDebugTest) {
            log.info("Maintenance mode default response tool execution");
            this.onCallToolPendingEvent(this.convertByEvent(event));
        }
    }

    private ToolInvokeRequest convertByEvent(ToolCallBackEvent event) {
        return ToolInvokeRequest.builder().agent(event.getAgent()).model(event.getModel()).chatId(event.getChatId()).name(event.getName()).toolCallId(event.getToolCallId()).parameters(event.getParameters()).confirmExecute(true).resultType(event.getResultType()).project(event.getProject()).build();
    }

    private boolean isNeedAuthorize(ToolCallBackEvent event) {
        boolean needAuthorize = !this.toolAutoModeCheck(event.getChatId(), event.getName()) && BuiltinToolManager.checkBuiltinToolAuthorization(event) != false;
        needAuthorize = this.isPreRagAuthorize(event, needAuthorize);
        if (this.needCmdCheck(event)) {
            needAuthorize = true;
        }
        return needAuthorize;
    }

    private boolean isPreRagAuthorize(ToolCallBackEvent event, boolean needAuthorize) {
        boolean preRagAndOuterModel = BuiltInTool.BUILTIN_PRE_WEB_RAG.getName().equals(event.getName()) && !event.isInnerModel() && !this.toolAutoModeCheck(event.getChatId(), event.getName());
        return needAuthorize || preRagAndOuterModel;
    }

    public void updateAutoToolMap(boolean autoTool) {
        for (Map.Entry<String, Map<String, Boolean>> entry : this.autoToolMap.entrySet()) {
            for (Map.Entry<String, Boolean> toolEntry : entry.getValue().entrySet()) {
                toolEntry.setValue(autoTool);
            }
        }
    }

    private static void injectParameters(Project project, ToolCallBackEvent event) {
        if (BuiltInTool.BUILTIN_DEEP_READ.getName().equals(event.getName())) {
            DeepReadTool.TOOL_ID_MAP.put(project.getLocationHash(), event.getToolCallId());
        }
    }

    private boolean toolAutoModeCheck(String chatId, String toolName) {
        boolean autoMcpToolSetting = BuiltinToolConfigService.getInstance().getAutoMcpToolSetting();
        Map toolConfigMap = this.autoToolMap.computeIfAbsent(chatId, k -> new ConcurrentHashMap());
        return toolConfigMap.computeIfAbsent(toolName, k -> autoMcpToolSetting);
    }

    private boolean needCmdCheck(ToolCallBackEvent event) {
        if (!event.getName().equals(BuiltInTool.BUILTIN_EXECUTE_COMMAND.getName())) {
            return false;
        }
        String command = JSONObject.parseObject((String)event.getParameters()).getString("command");
        if (DANGEROUS_CHARS.matcher((CharSequence)command).find()) {
            return true;
        }
        for (String cmd : BuiltinToolConfigService.getInstance().getWhiteList()) {
            if (!command.startsWith(cmd)) continue;
            return false;
        }
        List<String> cachedCommands = this.whiteCommandMap.get(event.getChatId());
        if (cachedCommands != null) {
            for (String cachedCommand : cachedCommands) {
                if (!command.startsWith(cachedCommand)) continue;
                return false;
            }
        }
        return true;
    }

    private void offerToolErrorEvent(ToolCallBackEvent event) {
        event.setStatus(ToolExecuteStatus.ERROR);
        this.offerToolEvent(event);
    }

    private void executeTool(ToolCallBackEvent eventResult) {
        ToolExecuteRequest toolExecuteRequest = ToolExecuteRequest.builder().project(eventResult.getProject()).agent(eventResult.getAgent()).model(eventResult.getModel()).chatId(eventResult.getChatId()).name(eventResult.getName()).toolCallId(eventResult.getToolCallId()).parameters(eventResult.getParameters()).status(ToolExecuteStatus.RUNNING).enableAsync(Boolean.FALSE).build();
        ToolExecuteProcessor executor = new ToolExecuteProcessor(toolExecuteRequest);
        CompletableFuture.supplyAsync(executor::executeTool).thenAccept(this::offerToolEvent);
    }

    private void parametersTrans(ToolCallBackEvent event) {
        BuiltInAdditionalParametersEnum parametersEnum = BuiltInAdditionalParametersEnum.getEnum(event.getName());
        switch (parametersEnum) {
            case COMPILE: {
                String compileCommand = String.join((CharSequence)" ", BuiltinToolManager.getDefaultParameters(event.getName()));
                event.setParameters(new JSONObject().fluentPut("command", (Object)compileCommand).toJSONString(new JSONWriter.Feature[0]));
                break;
            }
            case VERIFY_COMPILATION: {
                VerifyCompilationTool verifyCompilationTool = new VerifyCompilationTool();
                String verifyCompilationCommand = String.join((CharSequence)" ", verifyCompilationTool.getCompileCommand());
                event.setParameters(new JSONObject().fluentPut("command", (Object)verifyCompilationCommand).toJSONString(new JSONWriter.Feature[0]));
                break;
            }
        }
    }

    public void setSnapshotToolExecuteMode(SetSnapshotToolExecuteModeRequest request) {
        this.autoToolMap.get(request.getChatId()).put(request.getToolName(), request.isEnableAutoMode());
    }

    public void addSessionWhiteCommand(SetSessionWhiteCommandRequest request) {
        if (request.getCommand() == null || request.getCommand().isBlank() || request.getChatId() == null) {
            log.warn("Add session white command failed, command or chatId is null");
            return;
        }
        String firstWord = request.getCommand().split("\\s+")[0];
        this.whiteCommandMap.computeIfAbsent(request.getChatId(), k -> new CopyOnWriteArrayList()).add(firstWord);
    }

    public void clear(String chatId) {
        if (null == chatId) {
            return;
        }
        log.info("Clear tool callback event in chatId: {}", (Object)chatId);
        this.chatIdLockMap.remove(chatId);
        this.toolCallBackEventMap.remove(chatId);
        this.toolCallIdMap.remove(chatId);
        this.isDebugTest = false;
        this.autoToolMap.remove(chatId);
        this.whiteCommandMap.remove(chatId);
    }

    public void cancelToolExecution(String chatId) {
        log.info("Cancel tool execution in chatId: {}", (Object)chatId);
        CompletableFuture<ToolCallBackEvent> task = this.toolTaskMap.remove(chatId);
        if (null != task) {
            task.cancel(true);
        }
    }

    @Generated
    public void setDebugTest(boolean isDebugTest) {
        this.isDebugTest = isDebugTest;
    }

    private static class LockInfo {
        private final Lock lock = new ReentrantLock();
        private final Condition condition = this.lock.newCondition();

        private LockInfo() {
        }

        @Generated
        public Lock getLock() {
            return this.lock;
        }

        @Generated
        public Condition getCondition() {
            return this.condition;
        }
    }
}

