/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.projectmgmt.hos.signature.util.CapabilityUtil;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.io.IOException;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class QueryServiceApplyingStatusHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(QueryServiceApplyingStatusHandler.class);
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT_LOAD_ACL_PERMISSIONS", (int)1);
    final ProjectModel projectModel;

    public QueryServiceApplyingStatusHandler(ProjectModel projectModel) {
        this.projectModel = projectModel;
    }

    public void onQuery(@NotNull String s, @NotNull CefQueryCallback cefQueryCallback) {
        if (s == null) {
            QueryServiceApplyingStatusHandler.$$$reportNull$$$0(0);
        }
        if (cefQueryCallback == null) {
            QueryServiceApplyingStatusHandler.$$$reportNull$$$0(1);
        }
        JSONObject object = JSONObject.parseObject((String)s);
        JSONArray names = object.getJSONArray("names");
        EXECUTOR.execute(() -> {
            try {
                Map<String, Integer> result2 = CapabilityUtil.queryApprovalStatusMap(this.projectModel, names.toJavaList(String.class, new JSONReader.Feature[0]));
                cefQueryCallback.success(JSONObject.toJSONString(result2, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
            }
            catch (JSONException | IOException e) {
                LOGGER.warn("query service applying status failed", e);
                cefQueryCallback.success("{}");
            }
        });
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "s";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "cefQueryCallback";
                break;
            }
        }
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/QueryServiceApplyingStatusHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

