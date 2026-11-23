/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.rag.utils.OsArchitectureUtils
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.cefrouter.handler;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.chat.cefrouter.scanner.Handler;
import com.huawei.codegenie.chat.cefrouter.scanner.RequestMapping;
import com.huawei.codegenie.chat.common.enums.NavigationEnum;
import com.huawei.codegenie.chat.context.utils.ChatKnowledgeBaseUtil;
import com.huawei.codegenie.chat.util.Response;
import com.huawei.deveco.rag.utils.OsArchitectureUtils;
import com.intellij.openapi.project.Project;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Handler
public class RagHandler {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(RagHandler.class);

    @RequestMapping(value="getKnowledgeBaseInfo")
    public static void getKnowledgeBaseInfo(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            RagHandler.$$$reportNull$$$0(0);
        }
        if (jsonObjectMessage == null) {
            RagHandler.$$$reportNull$$$0(1);
        }
        log.info("chat:get knowledge base list info");
        ChatKnowledgeBaseUtil.sendKnowledgeBaseInfo(myProject);
        callback.success(Response.success());
    }

    @RequestMapping(value="navigate")
    public static void navigate(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        String navigateUrl;
        if (myProject == null) {
            RagHandler.$$$reportNull$$$0(2);
        }
        if (jsonObjectMessage == null) {
            RagHandler.$$$reportNull$$$0(3);
        }
        if (StringUtils.isEmpty((CharSequence)(navigateUrl = jsonObjectMessage.getString("navigateUrl")))) {
            log.warn("Failed to navigate, cause: navigateUrl is empty");
            callback.success(Response.success());
            return;
        }
        switch (NavigationEnum.getNavigationType(navigateUrl)) {
            case NAVIGATE_DOC: {
                ChatKnowledgeBaseUtil.navigateDoc(myProject);
                break;
            }
            default: {
                log.warn("Failed to navigate, cause: navigateUrl is unknown");
            }
        }
        callback.success(Response.success());
    }

    @RequestMapping(value="getOsArchitecture")
    public static void getOsArchitecture(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            RagHandler.$$$reportNull$$$0(4);
        }
        if (jsonObjectMessage == null) {
            RagHandler.$$$reportNull$$$0(5);
        }
        callback.success(Response.success(OsArchitectureUtils.getOsArchitecture()));
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "myProject";
                break;
            }
            case 1: 
            case 3: 
            case 5: {
                objectArray2 = objectArray3;
                objectArray3[0] = "jsonObjectMessage";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/cefrouter/handler/RagHandler";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "getKnowledgeBaseInfo";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "navigate";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "getOsArchitecture";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

