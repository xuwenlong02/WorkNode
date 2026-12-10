/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.intellij.openapi.diagnostic.Logger
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignStatusManager;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.intellij.openapi.diagnostic.Logger;
import java.util.Locale;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class CancelReSignHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(CancelReSignHandler.class);

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            CancelReSignHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            CancelReSignHandler.$$$reportNull$$$0(1);
        }
        LOGGER.info("CancelReSignHandler received request");
        try {
            JSONObject request = JSON.parseObject((String)data);
            if (request == null || !request.containsKey("taskId")) {
                LOGGER.warn("Invalid request: data is empty or missing taskId");
                JSONObject error = new JSONObject();
                error.put((Object)"success", (Object)false);
                error.put((Object)"message", (Object)"invalid request\uff1amissed taskId");
                callback.success(JSON.toJSONString((Object)error));
                return;
            }
            String taskId = request.getString("taskId");
            LOGGER.info(String.format(Locale.ENGLISH, "Cancelling task: %s", taskId));
            boolean success = ReSignStatusManager.getInstance().cancelTask(taskId);
            JSONObject response = new JSONObject();
            response.put((Object)"success", (Object)success);
            if (success) {
                response.put((Object)"message", (Object)"task canceled");
                LOGGER.info(String.format(Locale.ENGLISH, "Successfully cancelled task: %s", taskId));
            } else {
                response.put((Object)"message", (Object)"task not found or already completed");
                LOGGER.warn(String.format(Locale.ENGLISH, "Failed to cancel task: %s - task not found or already completed", taskId));
            }
            callback.success(JSON.toJSONString((Object)response));
            LOGGER.info(String.format(Locale.ENGLISH, "Returned cancel result to frontend for taskId: %s, success: %b", taskId, success));
        }
        catch (JSONException ex) {
            LOGGER.warn("Failed to cancel re-sign task: " + ex.getMessage(), (Throwable)ex);
            JSONObject error = new JSONObject();
            error.put((Object)"success", (Object)false);
            error.put((Object)"message", (Object)"cancel failed: internal error.");
            callback.success(JSON.toJSONString((Object)error));
        }
        catch (Exception e) {
            LOGGER.warn("Failed to cancel re-sign task", (Throwable)e);
        }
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/resignature/CancelReSignHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

