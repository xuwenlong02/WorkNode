/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignStatus;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignStatusManager;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.concurrent.ExecutorService;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class QueryReSignStatusHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(QueryReSignStatusHandler.class);
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-QUERY_RESIGN_HANDLER", (int)1);

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            QueryReSignStatusHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            QueryReSignStatusHandler.$$$reportNull$$$0(1);
        }
        EXECUTOR.execute(() -> {
            try {
                JSONObject request = JSON.parseObject((String)data);
                if (request == null || !request.containsKey("taskId")) {
                    LOGGER.warn("Invalid request: data is empty or missing taskId");
                    JSONObject error = this.getBasicErrorJsonObject();
                    callback.success(JSON.toJSONString((Object)error));
                    return;
                }
                String taskId = request.getString("taskId");
                if (StringUtil.isEmpty((String)taskId)) {
                    LOGGER.warn("Invalid taskId format");
                    JSONObject error = this.getBasicErrorJsonObject();
                    callback.success(JSON.toJSONString((Object)error));
                    return;
                }
                ReSignStatusManager.ReSignStatusInfo statusInfo = ReSignStatusManager.getInstance().getStatus(taskId);
                JSONObject response = new JSONObject();
                if (statusInfo != null) {
                    response.put((Object)"status", (Object)statusInfo.getStatus().getCode());
                    response.put((Object)"message", (Object)statusInfo.getStatus().getMessage());
                    response.put((Object)"taskId", (Object)statusInfo.getTaskId());
                    response.put((Object)"elapsedTime", (Object)statusInfo.getElapsedTime());
                    if (statusInfo.getErrorMessage() != null) {
                        response.put((Object)"errorMessage", (Object)statusInfo.getErrorMessage());
                    }
                    if (statusInfo.getReSignedAppName() != null) {
                        response.put((Object)"reSignedAppName", (Object)statusInfo.getReSignedAppName());
                    }
                } else {
                    LOGGER.warn("Task not found: " + taskId);
                    response.put((Object)"status", (Object)ReSignStatus.FAILED.getCode());
                    response.put((Object)"message", (Object)HosProjectMgmtBundle.message("re-sign.status.failed", new Object[0]));
                    response.put((Object)"errorMessage", (Object)HosProjectMgmtBundle.message("re-sign.status.failed", new Object[0]));
                }
                callback.success(JSON.toJSONString((Object)response));
            }
            catch (JSONException ex) {
                LOGGER.warn("QueryReSignStatusHandler failed to parse JSON: " + ex.getMessage(), (Throwable)ex);
                JSONObject error = this.getBasicErrorJsonObject();
                callback.success(JSON.toJSONString((Object)error));
            }
            catch (Exception e) {
                JSONObject error = this.getBasicErrorJsonObject();
                callback.success(JSON.toJSONString((Object)error));
                LOGGER.warn("QueryReSignStatusHandler failed", (Throwable)e);
            }
        });
    }

    private JSONObject getBasicErrorJsonObject() {
        JSONObject error = new JSONObject();
        error.put((Object)"status", (Object)ReSignStatus.FAILED.getCode());
        error.put((Object)"message", (Object)HosProjectMgmtBundle.message("re-sign.status.failed", new Object[0]));
        error.put((Object)"errorMessage", (Object)HosProjectMgmtBundle.message("re-sign.status.failed", new Object[0]));
        return error;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "data";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "callback";
                break;
            }
        }
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/resignature/QueryReSignStatusHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

