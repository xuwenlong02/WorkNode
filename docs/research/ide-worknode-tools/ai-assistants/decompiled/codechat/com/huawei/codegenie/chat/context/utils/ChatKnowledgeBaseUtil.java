/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.rag.ui.persistence.RagConfigConfigurator
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.context.utils;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.chat.common.constants.RagPromptConstUtil;
import com.huawei.codegenie.chat.common.enums.ChatMessageGetType;
import com.huawei.codegenie.chat.components.ChatMessageManager;
import com.huawei.deveco.rag.ui.persistence.RagConfigConfigurator;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import java.util.List;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class ChatKnowledgeBaseUtil {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ChatKnowledgeBaseUtil.class);

    public static void sendKnowledgeBaseInfo(Project project) {
        RagConfigConfigurator docConfigSettings = ChatKnowledgeBaseUtil.getRagConfigSetting();
        JSONObject jsonObject = new JSONObject().fluentPut("type", (Object)ChatMessageGetType.GET_KNOWLEDGE_BASE_INFO.getType()).fluentPut("data", (Object)docConfigSettings.getAvailableKnowledgeBase());
        ChatMessageManager.getInstance(project).sendChatMessage(JSON.toJSONString((Object)jsonObject), false, false);
    }

    private static RagConfigConfigurator getRagConfigSetting() {
        return (RagConfigConfigurator)ApplicationManager.getApplication().getService(RagConfigConfigurator.class);
    }

    public static void navigateDoc(Project project) {
        RagConfigConfigurator docConfigSettings = ChatKnowledgeBaseUtil.getRagConfigSetting();
        docConfigSettings.navigateDoc(project);
    }

    public static String buildPrompt(List<String> resultList, String queryText) {
        if (resultList.isEmpty()) {
            return queryText;
        }
        StringBuilder builder = new StringBuilder();
        builder.append(RagPromptConstUtil.RESOURCES_HEADER);
        for (int i = 0; i < resultList.size(); ++i) {
            builder.append(i + 1).append(". ").append(resultList.get(i)).append(RagPromptConstUtil.LINE_SEPARATOR);
        }
        builder.append("\u8bf7\u7ed3\u5408\u4ee5\u4e0a\u8d44\u6599\u548c\u4f60\u7684\u77e5\u8bc6\u56de\u7b54\u7528\u6237\u95ee\u9898\uff1a{}").append(queryText);
        return builder.toString();
    }
}

