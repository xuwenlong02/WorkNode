/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  com.alibaba.fastjson2.TypeReference
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.cefrouter.handler;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.alibaba.fastjson2.TypeReference;
import com.huawei.codegenie.chat.cefrouter.scanner.Handler;
import com.huawei.codegenie.chat.cefrouter.scanner.RequestMapping;
import com.huawei.codegenie.chat.context.model.FileInfo;
import com.huawei.codegenie.chat.context.model.FileListOnCharacterRes;
import com.huawei.codegenie.chat.context.utils.ChatUtil;
import com.huawei.codegenie.chat.util.Response;
import com.intellij.openapi.project.Project;
import java.util.List;
import lombok.Generated;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Handler
public class ContextHandler {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ContextHandler.class);
    private static final int DEFAULT_PAGE_NUM = 1;

    @RequestMapping(value="getCurrentFileInfo")
    public static void getCurrentFileInfo(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ContextHandler.$$$reportNull$$$0(0);
        }
        if (jsonObjectMessage == null) {
            ContextHandler.$$$reportNull$$$0(1);
        }
        log.info("get current file info");
        FileInfo fileInfo = ChatUtil.getCurrentFileInfo(myProject);
        callback.success(Response.success(fileInfo));
    }

    @RequestMapping(value="getOpenFileList")
    public static void getOpenFileList(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ContextHandler.$$$reportNull$$$0(2);
        }
        if (jsonObjectMessage == null) {
            ContextHandler.$$$reportNull$$$0(3);
        }
        log.info("get open file list");
        List<FileInfo> fileInfos = ChatUtil.getProjectOpenedFileList(myProject);
        callback.success(Response.success(fileInfos));
    }

    @RequestMapping(value="getOpenFileListOnCharacter")
    public static void getOpenFileListOnCharacter(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ContextHandler.$$$reportNull$$$0(4);
        }
        if (jsonObjectMessage == null) {
            ContextHandler.$$$reportNull$$$0(5);
        }
        log.info("get file list on input");
        JSONObject messageValues = jsonObjectMessage.getJSONObject("value");
        String input = messageValues.getString("input");
        int curPageNum = messageValues.getIntValue("curPageNum", 1);
        FileListOnCharacterRes res = ChatUtil.obtainProjectFileListOnCharacter(myProject, input, curPageNum);
        callback.success(Response.success(res));
    }

    @RequestMapping(value="getProjectPath")
    public static void getProjectPath(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ContextHandler.$$$reportNull$$$0(6);
        }
        if (jsonObjectMessage == null) {
            ContextHandler.$$$reportNull$$$0(7);
        }
        log.info("get project path");
        String basePath = myProject.getBasePath();
        callback.success(Response.success(basePath));
    }

    @RequestMapping(value="queryAddFilesList")
    public static void queryAddFileList(@NotNull Project myProject, @NotNull JSONArray paramArray, CefQueryCallback callback) {
        if (myProject == null) {
            ContextHandler.$$$reportNull$$$0(8);
        }
        if (paramArray == null) {
            ContextHandler.$$$reportNull$$$0(9);
        }
        log.info("query add file list");
        try {
            String valueArrayStr = paramArray.toString();
            List fileInfoList = (List)JSON.parseObject((String)valueArrayStr, (TypeReference)new TypeReference<List<FileInfo>>(){}, (JSONReader.Feature[])new JSONReader.Feature[0]);
            List<FileInfo> fileInfos = ChatUtil.queryAddFileListInfo(myProject, fileInfoList);
            callback.success(Response.success(fileInfos));
        }
        catch (JSONException exception) {
            log.warn("queryAddFileList parse json error");
        }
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
            case 5: 
            case 7: {
                objectArray2 = objectArray3;
                objectArray3[0] = "jsonObjectMessage";
                break;
            }
            case 9: {
                objectArray2 = objectArray3;
                objectArray3[0] = "paramArray";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/cefrouter/handler/ContextHandler";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "getCurrentFileInfo";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "getOpenFileList";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "getOpenFileListOnCharacter";
                break;
            }
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "getProjectPath";
                break;
            }
            case 8: 
            case 9: {
                objectArray = objectArray2;
                objectArray2[2] = "queryAddFileList";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

