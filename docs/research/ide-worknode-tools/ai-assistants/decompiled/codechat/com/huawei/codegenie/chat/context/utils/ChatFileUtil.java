/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.intellij.openapi.project.Project
 */
package com.huawei.codegenie.chat.context.utils;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.chat.common.enums.ChatMessagePostType;
import com.huawei.codegenie.chat.components.ChatMessageManager;
import com.huawei.codegenie.chat.context.model.FileInfo;
import com.huawei.codegenie.chat.context.utils.ChatUtil;
import com.intellij.openapi.project.Project;

public class ChatFileUtil {
    public static void sendFileInfoMessage(Project project) {
        FileInfo fileInfo = ChatUtil.getCurrentFileInfo(project);
        JSONObject jsonObjectMessage = new JSONObject();
        jsonObjectMessage.put((Object)"type", (Object)ChatMessagePostType.CURSOR_CONTEXT.getType());
        jsonObjectMessage.put((Object)"data", (Object)fileInfo);
        ChatMessageManager.getInstance(project).sendChatMessage(JSON.toJSONString((Object)jsonObjectMessage), false, false);
    }
}

