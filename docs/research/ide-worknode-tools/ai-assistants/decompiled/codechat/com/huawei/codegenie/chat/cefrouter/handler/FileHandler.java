/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.intellij.openapi.project.Project
 *  org.apache.commons.lang3.StringUtils
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.codegenie.chat.cefrouter.handler;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.chat.cefrouter.scanner.Handler;
import com.huawei.codegenie.chat.cefrouter.scanner.RequestMapping;
import com.huawei.codegenie.chat.common.enums.MenuTaskEnum;
import com.huawei.codegenie.chat.util.OpenNewUtil;
import com.huawei.codegenie.chat.util.Response;
import com.intellij.openapi.project.Project;
import org.apache.commons.lang3.StringUtils;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

@Handler
public class FileHandler {
    private static final String EXPORT_DEFAULT_FUNCTION_TAG = "export default function";

    @RequestMapping(value="openNew")
    public static void openNew(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            FileHandler.$$$reportNull$$$0(0);
        }
        if (jsonObjectMessage == null) {
            FileHandler.$$$reportNull$$$0(1);
        }
        String menuTask = jsonObjectMessage.getString("menuTask");
        Object messageValue = jsonObjectMessage.getString("value");
        String utFilePath = jsonObjectMessage.getString("test_FilePath");
        String language = jsonObjectMessage.getString("language");
        String utImportInfo = jsonObjectMessage.getString("test_class_context");
        if (FileHandler.isUnitTestGenerate(utFilePath, utImportInfo, (String)messageValue)) {
            menuTask = MenuTaskEnum.UT.getType();
            messageValue = utImportInfo + "\n" + FileHandler.getTestFunctionCodeBlock((String)messageValue);
        }
        OpenNewUtil.openNew(myProject, (String)messageValue, utFilePath, menuTask, language);
        callback.success(Response.success());
    }

    private static boolean isUnitTestGenerate(String utFilePath, String utImportInfo, String messageValue) {
        return StringUtils.isNotEmpty((CharSequence)utFilePath) && StringUtils.isNotEmpty((CharSequence)utImportInfo) && StringUtils.contains((CharSequence)messageValue, (CharSequence)EXPORT_DEFAULT_FUNCTION_TAG);
    }

    private static String getTestFunctionCodeBlock(String code) {
        return code.substring(code.indexOf(EXPORT_DEFAULT_FUNCTION_TAG));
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
                objectArray2[0] = "jsonObjectMessage";
                break;
            }
        }
        objectArray[1] = "com/huawei/codegenie/chat/cefrouter/handler/FileHandler";
        objectArray[2] = "openNew";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

