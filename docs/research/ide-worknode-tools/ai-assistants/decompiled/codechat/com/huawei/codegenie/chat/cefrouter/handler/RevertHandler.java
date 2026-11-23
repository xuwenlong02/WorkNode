/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.infrastructure.context.GitSnapshotManager
 *  com.huawei.codegenie.infrastructure.history.HistoryManager
 *  com.huawei.codegenie.infrastructure.history.model.vo.HistoryDetailVo
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.cef.callback.CefQueryCallback
 *  org.eclipse.jgit.api.errors.GitAPIException
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.cefrouter.handler;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.chat.cefrouter.scanner.Handler;
import com.huawei.codegenie.chat.cefrouter.scanner.RequestMapping;
import com.huawei.codegenie.chat.util.Response;
import com.huawei.codegenie.infrastructure.context.GitSnapshotManager;
import com.huawei.codegenie.infrastructure.history.HistoryManager;
import com.huawei.codegenie.infrastructure.history.model.vo.HistoryDetailVo;
import com.intellij.openapi.project.Project;
import java.io.IOException;
import java.util.List;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.cef.callback.CefQueryCallback;
import org.eclipse.jgit.api.errors.GitAPIException;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Handler
public class RevertHandler {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(RevertHandler.class);

    @RequestMapping(value="context.reset")
    public static void reset(@NotNull Project myProject, @NotNull JSONObject jsonObject, CefQueryCallback callback) throws GitAPIException, IOException {
        if (myProject == null) {
            RevertHandler.$$$reportNull$$$0(0);
        }
        if (jsonObject == null) {
            RevertHandler.$$$reportNull$$$0(1);
        }
        log.info("context reset: {}", (Object)jsonObject);
        String chatId = jsonObject.getString("chatId");
        String messageId = jsonObject.getString("messageId");
        if (StringUtils.isBlank((CharSequence)chatId) || StringUtils.isBlank((CharSequence)messageId)) {
            callback.failure(-1, "invalid params");
            return;
        }
        HistoryDetailVo historyDetail = HistoryManager.getHistoryDetail((String)chatId);
        if (historyDetail == null) {
            callback.failure(-1, "invalid params");
            return;
        }
        RevertHandler.resetHistory(messageId, historyDetail);
        GitSnapshotManager gitSnapshotManager = new GitSnapshotManager(myProject);
        gitSnapshotManager.reset(messageId);
        HistoryManager.updateHistoryMessages((String)chatId, (String)historyDetail.getMessages(), (float)historyDetail.getTokenUsage());
        callback.success(Response.success(historyDetail));
    }

    private static void resetHistory(String messageId, HistoryDetailVo historyDetail) {
        if (historyDetail == null || messageId == null) {
            return;
        }
        String messagesJson = historyDetail.getMessages();
        if (StringUtils.isBlank((CharSequence)messagesJson)) {
            return;
        }
        List messageList = JSONArray.parseArray((String)historyDetail.getMessages(), JSONObject.class);
        int userMessageIndex = 0;
        for (int i = 0; i < messageList.size(); ++i) {
            JSONObject jsonObject = (JSONObject)messageList.get(i);
            if ("User".equals(jsonObject.getString("sender"))) {
                userMessageIndex = i;
            }
            if (messageId.equals(jsonObject.getString("id"))) break;
        }
        historyDetail.setMessages(messageList.subList(0, userMessageIndex).toString());
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "myProject";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "jsonObject";
                break;
            }
        }
        objectArray[1] = "com/huawei/codegenie/chat/cefrouter/handler/RevertHandler";
        objectArray[2] = "reset";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

