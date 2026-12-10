/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.annotation.Singleton
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.llm.processor;

import com.huawei.codegenie.common.annotation.Singleton;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEvent;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEventResponse;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteStatus;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Singleton
public class ToolInvokeProcessor {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ToolInvokeProcessor.class);

    private ToolInvokeProcessor() {
    }

    public boolean invokeToolPendingEvent(ToolCallBackEvent event) {
        if (null == event) {
            log.warn("Invoke tool pending event error");
            return false;
        }
        if (!ToolExecuteStatus.SUBMITTED.equals((Object)event.getStatus())) {
            log.warn("Tool callback event is not SUBMITTED");
            return false;
        }
        ToolCallBackEventResponse response = ToolCallBackEventResponse.buildToolInvokeResponse(event);
        ApplicationManager.getApplication().invokeLater(() -> NotifyCallback.getInstance((Project)event.getProject()).sendMessage(JsonUtil.toJSONString((Object)response)));
        return true;
    }

    public void invokeToolResultEvent(ToolCallBackEvent event) {
        if (null == event) {
            log.warn("Invoke tool result event error");
            return;
        }
        boolean isSuccess = ToolExecuteStatus.SUCCESS.equals((Object)event.getStatus());
        event.setToolResult(isSuccess ? event.getToolResult() : (StringUtils.isEmpty((CharSequence)event.getFrontMessage()) ? event.getErrorMessage() : event.getFrontMessage()));
        if (event.isIgnoreNotify()) {
            return;
        }
        ToolCallBackEventResponse response = ToolCallBackEventResponse.buildToolExecuteResponse(event);
        ApplicationManager.getApplication().invokeLater(() -> NotifyCallback.getInstance((Project)event.getProject()).sendMessage(JsonUtil.toJSONString((Object)response)));
    }
}

