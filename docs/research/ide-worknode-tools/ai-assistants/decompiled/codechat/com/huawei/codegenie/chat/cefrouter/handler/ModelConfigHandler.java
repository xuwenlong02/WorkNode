/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.annotation.BackgroundMethod
 *  com.huawei.codegenie.infrastructure.llm.ModelConfigService
 *  com.huawei.codegenie.infrastructure.llm.model.dto.FetchModelPropertyRequest
 *  com.huawei.codegenie.infrastructure.llm.model.dto.ModelConfig
 *  com.intellij.openapi.project.Project
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.codegenie.chat.cefrouter.handler;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.chat.cefrouter.scanner.Handler;
import com.huawei.codegenie.chat.cefrouter.scanner.RequestMapping;
import com.huawei.codegenie.chat.util.Response;
import com.huawei.codegenie.common.annotation.BackgroundMethod;
import com.huawei.codegenie.infrastructure.llm.ModelConfigService;
import com.huawei.codegenie.infrastructure.llm.model.dto.FetchModelPropertyRequest;
import com.huawei.codegenie.infrastructure.llm.model.dto.ModelConfig;
import com.intellij.openapi.project.Project;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

@Handler
public class ModelConfigHandler {
    @RequestMapping(value="llm.getModelInfos")
    public static void getModelInfos(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ModelConfigHandler.$$$reportNull$$$0(0);
        }
        if (jsonObjectMessage == null) {
            ModelConfigHandler.$$$reportNull$$$0(1);
        }
        callback.success(Response.success(ModelConfigService.getInstance().getModelInfos()));
    }

    @RequestMapping(value="llm.fetchInnerModels")
    public static void fetchInnerModels(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ModelConfigHandler.$$$reportNull$$$0(2);
        }
        if (jsonObjectMessage == null) {
            ModelConfigHandler.$$$reportNull$$$0(3);
        }
        ModelConfigService.getInstance().fetchInnerModels(myProject);
        callback.success(Response.success());
    }

    @RequestMapping(value="llm.addModel")
    public static void addModel(@NotNull Project myProject, @NotNull ModelConfig modelConfig, CefQueryCallback callback) {
        if (myProject == null) {
            ModelConfigHandler.$$$reportNull$$$0(4);
        }
        if (modelConfig == null) {
            ModelConfigHandler.$$$reportNull$$$0(5);
        }
        ModelConfigService.getInstance().addModel(modelConfig);
        callback.success(Response.success());
    }

    @BackgroundMethod
    @RequestMapping(value="llm.checkConnection")
    public static void checkConnection(@NotNull Project myProject, @NotNull ModelConfig modelConfig, CefQueryCallback callback) {
        if (myProject == null) {
            ModelConfigHandler.$$$reportNull$$$0(6);
        }
        if (modelConfig == null) {
            ModelConfigHandler.$$$reportNull$$$0(7);
        }
        callback.success(Response.success(ModelConfigService.getInstance().checkModelConnection(modelConfig)));
    }

    @RequestMapping(value="llm.deleteModel")
    public static void deleteModel(@NotNull Project myProject, @NotNull Integer modelId, CefQueryCallback callback) {
        if (myProject == null) {
            ModelConfigHandler.$$$reportNull$$$0(8);
        }
        if (modelId == null) {
            ModelConfigHandler.$$$reportNull$$$0(9);
        }
        ModelConfigService.getInstance().deleteModel(modelId.intValue());
        callback.success(Response.success());
    }

    @RequestMapping(value="llm.updateModel")
    public static void updateModel(@NotNull Project myProject, @NotNull ModelConfig modelConfig, CefQueryCallback callback) {
        if (myProject == null) {
            ModelConfigHandler.$$$reportNull$$$0(10);
        }
        if (modelConfig == null) {
            ModelConfigHandler.$$$reportNull$$$0(11);
        }
        ModelConfigService.getInstance().updateModelConfig(modelConfig);
        callback.success(Response.success());
    }

    @RequestMapping(value="llm.getAvailableProviders")
    public static void getAvailableProviders(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ModelConfigHandler.$$$reportNull$$$0(12);
        }
        if (jsonObjectMessage == null) {
            ModelConfigHandler.$$$reportNull$$$0(13);
        }
        callback.success(Response.success(ModelConfigService.getInstance().getAvailableProviders()));
    }

    @RequestMapping(value="llm.getModelProperty")
    public static void getModelProperty(@NotNull Project myProject, @NotNull FetchModelPropertyRequest request, CefQueryCallback callback) {
        if (myProject == null) {
            ModelConfigHandler.$$$reportNull$$$0(14);
        }
        if (request == null) {
            ModelConfigHandler.$$$reportNull$$$0(15);
        }
        callback.success(Response.success(ModelConfigService.getInstance().getModelProperty(request)));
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
            case 13: {
                objectArray2 = objectArray3;
                objectArray3[0] = "jsonObjectMessage";
                break;
            }
            case 5: 
            case 7: 
            case 11: {
                objectArray2 = objectArray3;
                objectArray3[0] = "modelConfig";
                break;
            }
            case 9: {
                objectArray2 = objectArray3;
                objectArray3[0] = "modelId";
                break;
            }
            case 15: {
                objectArray2 = objectArray3;
                objectArray3[0] = "request";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/cefrouter/handler/ModelConfigHandler";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "getModelInfos";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "fetchInnerModels";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "addModel";
                break;
            }
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "checkConnection";
                break;
            }
            case 8: 
            case 9: {
                objectArray = objectArray2;
                objectArray2[2] = "deleteModel";
                break;
            }
            case 10: 
            case 11: {
                objectArray = objectArray2;
                objectArray2[2] = "updateModel";
                break;
            }
            case 12: 
            case 13: {
                objectArray = objectArray2;
                objectArray2[2] = "getAvailableProviders";
                break;
            }
            case 14: 
            case 15: {
                objectArray = objectArray2;
                objectArray2[2] = "getModelProperty";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

