/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.codegenie.common.deveco.trace.DiffToolActionDetail
 *  com.huawei.codegenie.common.deveco.trace.ModifiedFile
 *  com.huawei.codegenie.common.deveco.trace.TraceUtils
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.openapi.vfs.VirtualFileManager
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.tools.builtin.diff;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.codegenie.common.deveco.trace.DiffToolActionDetail;
import com.huawei.codegenie.common.deveco.trace.ModifiedFile;
import com.huawei.codegenie.common.deveco.trace.TraceUtils;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.infrastructure.agent.model.dto.BuiltinSingleDiffRequest;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEventResponse;
import com.huawei.codegenie.infrastructure.tools.builtin.diff.BuiltinDiffListener;
import com.huawei.codegenie.infrastructure.tools.builtin.diff.BuiltinDiffService;
import com.huawei.codegenie.infrastructure.tools.builtin.diff.BuiltinFileListener;
import com.huawei.codegenie.infrastructure.utils.LocalFileUtil;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.openapi.vfs.VirtualFileManager;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Service(value={Service.Level.PROJECT})
public final class BuiltinDiffManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(BuiltinDiffManager.class);
    private static final String REJECT_ALL = "rejectAll";
    private static final String ACCEPT_ALL = "acceptAll";
    private static final String REJECT_SINGLE = "rejectSingle";
    private static final String ACCEPT_SINGLE = "acceptSingle";
    private static final String ACCEPT_ALL_FIX = "acceptAllFix";
    private static final String REJECT_ALL_FIX = "rejectAllFix";
    private static final String ACCEPT_SINGLE_FIX = "acceptSingleFix";
    private static final String REJECT_SINGLE_FIX = "rejectSingleFix";
    private static final String OPEN_DIFF = "openDIff";
    private static final String OPEN_HIS_DIFF = "openHisDIff";
    private final Project project;
    private final Map<String, BuiltinDiffService> filePathToDiffServiceMap = Collections.synchronizedMap(new LinkedHashMap(16, 0.75f, true));
    private final ConcurrentHashMap<String, BuiltinDiffService> hisDiffServiceMap = new ConcurrentHashMap();
    private final ConcurrentHashMap<Path, BuiltinDiffListener> listenerMap = new ConcurrentHashMap();
    private Disposable disposable;

    private BuiltinDiffManager(Project project) {
        this.project = project;
    }

    public static BuiltinDiffManager getInstance(@NotNull Project project) {
        if (project == null) {
            BuiltinDiffManager.$$$reportNull$$$0(0);
        }
        if (project.isDisposed()) {
            return null;
        }
        return (BuiltinDiffManager)project.getService(BuiltinDiffManager.class);
    }

    public BuiltinDiffService addWritableDiffCache(VirtualFile virtualFile, String newText, String oldContent) {
        BuiltinDiffService service;
        String path;
        try {
            path = Path.of(this.project.getBasePath(), new String[0]).relativize(virtualFile.toNioPath()).normalize().toString();
        }
        catch (IllegalArgumentException e) {
            path = null;
        }
        if (this.filePathToDiffServiceMap.containsKey(path)) {
            service = this.filePathToDiffServiceMap.get(path);
            service.setNewText(newText);
            service.freshDiffLines(newText);
        } else {
            service = new BuiltinDiffService(this.project, virtualFile, newText, true, oldContent);
            this.filePathToDiffServiceMap.putIfAbsent(service.getRelativePath() == null ? service.getFilePath().toString() : service.getRelativePath(), service);
            this.enableFileListener();
        }
        this.sendDiffListMessage();
        return service;
    }

    public String addReadOnlyDiffCache(VirtualFile virtualFile, String newText, String oldContent) {
        BuiltinDiffService service = new BuiltinDiffService(this.project, virtualFile, newText, false, oldContent);
        this.hisDiffServiceMap.putIfAbsent(service.getId(), service);
        HashMap<String, Object> diffResult = new HashMap<String, Object>();
        diffResult.put("filePath", service.getRelativePath() == null ? service.getFilePath().toString() : service.getRelativePath());
        diffResult.put("addedLines", service.getAddedLines());
        diffResult.put("removedLines", service.getRemovedLines());
        diffResult.put("id", service.getId());
        return JSON.toJSONString(Collections.singletonList(diffResult));
    }

    public void openDiff(BuiltinSingleDiffRequest request) {
        String filePath = LocalFileUtil.getNormalizedFilePath(request.getFilePath()).toString();
        if (!this.filePathToDiffServiceMap.containsKey(filePath)) {
            throw new AIRuntimeException(String.format("Failed to find the diff file: %s", filePath));
        }
        String traceDetail = JSON.toJSONString((Object)DiffToolActionDetail.builder().chatId(request.getChatId()).action(OPEN_DIFF).build(), (JSONWriter.Feature[])new JSONWriter.Feature[]{JSONWriter.Feature.IgnoreEmpty});
        TraceUtils.trace((String)"DiffToolAction", (String)traceDetail);
        this.filePathToDiffServiceMap.get(filePath).show();
    }

    public void openHistoryDiff(BuiltinSingleDiffRequest request) {
        String id = request.getId();
        if (!this.hisDiffServiceMap.containsKey(id)) {
            throw new AIRuntimeException("Failed to find the his diff file.");
        }
        String traceDetail = JSON.toJSONString((Object)DiffToolActionDetail.builder().chatId(request.getChatId()).action(OPEN_HIS_DIFF).build(), (JSONWriter.Feature[])new JSONWriter.Feature[]{JSONWriter.Feature.IgnoreEmpty});
        TraceUtils.trace((String)"DiffToolAction", (String)traceDetail);
        this.hisDiffServiceMap.get(id).show();
    }

    public void acceptSingleDiff(BuiltinSingleDiffRequest request, Boolean isCompileFix) {
        String filePath = LocalFileUtil.getNormalizedFilePath(request.getFilePath()).toString();
        if (!this.filePathToDiffServiceMap.containsKey(filePath)) {
            throw new AIRuntimeException(String.format("Failed to find the diff file: %s", filePath));
        }
        BuiltinDiffService service = this.filePathToDiffServiceMap.remove(filePath);
        this.listenerMap.remove(Path.of(filePath, new String[0]));
        if (service != null) {
            service.destroy();
            if (isCompileFix.booleanValue()) {
                this.traceSingleDiff(request, service, ACCEPT_SINGLE_FIX);
            } else {
                this.traceSingleDiff(request, service, ACCEPT_SINGLE);
            }
        }
        if (this.filePathToDiffServiceMap.isEmpty() && this.disposable != null) {
            Disposer.dispose((Disposable)this.disposable);
            this.disposable = null;
        }
        this.sendDiffListMessage();
    }

    private void traceSingleDiff(BuiltinSingleDiffRequest request, BuiltinDiffService service, String acceptSingle) {
        DiffToolActionDetail traceDetail = DiffToolActionDetail.builder().chatId(request.getChatId()).action(acceptSingle).addLines(service.getAddedLines()).removeLines(service.getRemovedLines()).fileNums(1).build();
        ArrayList<ModifiedFile> modifiedFileList = new ArrayList<ModifiedFile>();
        if (ACCEPT_SINGLE.equals(acceptSingle) || ACCEPT_SINGLE_FIX.equals(acceptSingle)) {
            ModifiedFile modifiedFile = ModifiedFile.builder().fileName(TraceUtils.getHashPath((String)service.getRelativePath())).changeLines(service.getAddedLines() + service.getRemovedLines()).build();
            modifiedFileList.add(modifiedFile);
        }
        traceDetail.setModifiedFileList(modifiedFileList);
        TraceUtils.traceAIDiffToolAction((DiffToolActionDetail)traceDetail, (Project)this.project);
    }

    public void rejectSingleDiff(BuiltinSingleDiffRequest request, Boolean isCompileFix) {
        String filePath = LocalFileUtil.getNormalizedFilePath(request.getFilePath()).toString();
        BuiltinDiffService service = this.filePathToDiffServiceMap.remove(filePath);
        this.listenerMap.remove(Path.of(filePath, new String[0]));
        if (service != null) {
            service.revert();
            if (isCompileFix.booleanValue()) {
                this.traceSingleDiff(request, service, REJECT_SINGLE_FIX);
            } else {
                this.traceSingleDiff(request, service, REJECT_SINGLE);
            }
        }
        if (this.filePathToDiffServiceMap.isEmpty() && this.disposable != null) {
            Disposer.dispose((Disposable)this.disposable);
            this.disposable = null;
        }
        this.sendDiffListMessage();
    }

    public void acceptAllDiff(String chatId, Boolean isCompileFix) {
        if (isCompileFix.booleanValue()) {
            this.dealDiff(chatId, ACCEPT_ALL_FIX);
        } else {
            this.dealDiff(chatId, ACCEPT_ALL);
        }
    }

    public void rejectAllDiff(String chatId, Boolean isCompileFix) {
        if (isCompileFix.booleanValue()) {
            this.dealDiff(chatId, REJECT_ALL_FIX);
        } else {
            this.dealDiff(chatId, REJECT_ALL);
        }
    }

    private void dealDiff(String chatId, String action) {
        int addCount = 0;
        int removeCount = 0;
        int fileCount = 0;
        boolean isAccept = ACCEPT_ALL.equals(action) || ACCEPT_ALL_FIX.equals(action);
        ArrayList<ModifiedFile> modifiedFileList = new ArrayList<ModifiedFile>(this.filePathToDiffServiceMap.size());
        for (Map.Entry<String, BuiltinDiffService> entry : this.filePathToDiffServiceMap.entrySet()) {
            BuiltinDiffService service = entry.getValue();
            addCount += service.getAddedLines();
            removeCount += service.getRemovedLines();
            ++fileCount;
            if (isAccept) {
                service.destroy();
                ModifiedFile modifiedFile = ModifiedFile.builder().fileName(TraceUtils.getHashPath((String)service.getRelativePath())).changeLines(service.getAddedLines() + service.getRemovedLines()).build();
                modifiedFileList.add(modifiedFile);
                continue;
            }
            service.revert();
        }
        DiffToolActionDetail traceDetail = DiffToolActionDetail.builder().chatId(chatId).action(action).addLines(addCount).removeLines(removeCount).fileNums(fileCount).build();
        traceDetail.setModifiedFileList(modifiedFileList);
        this.dealCache(traceDetail);
    }

    private void dealCache(DiffToolActionDetail diffToolActionDetail) {
        this.filePathToDiffServiceMap.clear();
        this.listenerMap.clear();
        if (this.disposable != null) {
            Disposer.dispose((Disposable)this.disposable);
            this.disposable = null;
        }
        TraceUtils.traceAIDiffToolAction((DiffToolActionDetail)diffToolActionDetail, (Project)this.project);
        this.sendDiffListMessage();
    }

    public void refreshCount(String filePath, String newText) {
        if (this.filePathToDiffServiceMap.containsKey(filePath)) {
            BuiltinDiffService service = this.filePathToDiffServiceMap.get(filePath);
            service.setNewText(newText);
            service.freshDiffLines(newText);
            service.clearCheck();
            if (service.isFinishFlag()) {
                this.filePathToDiffServiceMap.remove(filePath);
                this.listenerMap.remove(Path.of(filePath, new String[0]));
            }
        }
        this.sendDiffListMessage();
    }

    public void dealFileModify(String filePath) {
        if (this.filePathToDiffServiceMap.containsKey(filePath)) {
            BuiltinDiffService service = this.filePathToDiffServiceMap.remove(filePath);
            this.listenerMap.remove(Path.of(filePath, new String[0]));
            if (service != null) {
                service.destroy();
            }
            log.info("A file removed from cache, caused by the file properties changed");
            this.sendDiffListMessage();
        }
        if (this.filePathToDiffServiceMap.isEmpty() && this.disposable != null) {
            Disposer.dispose((Disposable)this.disposable);
            this.disposable = null;
        }
    }

    public synchronized void clearCache() {
        for (Map.Entry<String, BuiltinDiffService> entry : this.filePathToDiffServiceMap.entrySet()) {
            BuiltinDiffService service = entry.getValue();
            if (service == null) continue;
            service.destroy();
        }
        this.filePathToDiffServiceMap.clear();
        this.listenerMap.clear();
        this.hisDiffServiceMap.clear();
        if (this.disposable != null) {
            Disposer.dispose((Disposable)this.disposable);
            this.disposable = null;
        }
        this.sendDiffListMessage();
    }

    public void sendDiffListMessage() {
        this.sendMessage("diffList");
    }

    private void sendMessage(String resultType) {
        ToolCallBackEventResponse response = ToolCallBackEventResponse.builder().menuTask("agentChat").type("toolCall").toolCallId(UUID.randomUUID().toString()).resultType(resultType).build();
        switch (resultType) {
            case "diffList": {
                ArrayList<JSONObject> list = new ArrayList<JSONObject>(this.filePathToDiffServiceMap.values().stream().map(service -> {
                    JSONObject object = new JSONObject();
                    object.fluentPut("filePath", (Object)(service.getRelativePath() == null ? service.getFilePath().toString() : service.getRelativePath())).fluentPut("addedLines", (Object)service.getAddedLines()).fluentPut("removedLines", (Object)service.getRemovedLines()).fluentPut("state", (Object)(service.isDeleteFlag() ? -1 : (service.isModifyFlag() ? -2 : 0)));
                    return object;
                }).toList());
                Collections.reverse(list);
                response.setToolResult(JSON.toJSONString(list));
            }
        }
        ApplicationManager.getApplication().invokeLater(() -> NotifyCallback.getInstance((Project)this.project).sendMessage(JsonUtil.toJSONString((Object)response)));
    }

    private void enableFileListener() {
        if (this.disposable == null) {
            this.disposable = Disposer.newDisposable();
            this.project.getMessageBus().connect(this.disposable).subscribe(VirtualFileManager.VFS_CHANGES, (Object)new BuiltinFileListener(this.project));
        }
    }

    public void addListenerCache(String path, BuiltinDiffListener listener) {
        this.listenerMap.put(Path.of(path, new String[0]), listener);
    }

    public void updateDocument(Path path, Document document) {
        Path normalizedPath = Path.of(this.project.getBasePath(), new String[0]).relativize(path).normalize();
        if (this.listenerMap.containsKey(normalizedPath)) {
            this.listenerMap.get(path).updateDocument(document);
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "project", "com/huawei/codegenie/infrastructure/tools/builtin/diff/BuiltinDiffManager", "getInstance"));
    }
}

