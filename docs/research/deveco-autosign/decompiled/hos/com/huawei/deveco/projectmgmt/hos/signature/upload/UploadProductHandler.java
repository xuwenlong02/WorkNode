/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.util.TraceUtils
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.upload;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignService;
import com.huawei.deveco.projectmgmt.hos.resignature.Result;
import com.huawei.deveco.projectmgmt.hos.utils.PathSecurityUtil;
import com.huawei.deveco.projectmgmt.hos.utils.UploadProductUtil;
import com.huawei.deveco.projectmgmt.hos.utils.UploadTraceUtil;
import com.huawei.deveco.projectmgmt.hos.utils.model.ReSign;
import com.huawei.deveco.projectmgmt.hos.utils.model.UploadApp;
import com.huawei.deveco.projectmgmt.hos.utils.model.UploadProductTraceData;
import com.huawei.deveco.projectmgmt.hos.utils.model.UploadSymbol;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.huawei.deveco.projectmodel.ohos.util.TraceUtils;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.concurrent.ExecutorService;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class UploadProductHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(UploadProductHandler.class);
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-UPLOAD_APP_AND_SYMBOL", (int)1);
    private final Project project;

    public UploadProductHandler(Project project) {
        this.project = project;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            UploadProductHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            UploadProductHandler.$$$reportNull$$$0(1);
        }
        try {
            JSONObject jsonObject = JSON.parseObject((String)data);
            EXECUTOR.execute(() -> {
                if (jsonObject == null) {
                    return;
                }
                Result uploadResult = this.getUploadResult(jsonObject);
                String result2 = JSON.toJSONString((Object)uploadResult);
                callback.success(result2);
                this.traceUploadResult(this.project, jsonObject, uploadResult);
            });
        }
        catch (JSONException jsonException) {
            LOGGER.warn("Upload product failed: parse json error.");
        }
    }

    private void traceUploadResult(Project project, JSONObject jsonObject, Result uploadResult) {
        ProjectModel projectModel = ProjectModelManager.getInstance().getTargetProjectModel(project);
        String projectId = ProjectUtil.getProjectId((String)projectModel.getProjectPath());
        String bundleName = projectModel.getBundleName();
        UploadProductTraceData uploadProductTraceData = this.initTraceData(jsonObject, uploadResult);
        TraceUtils.trace((String)"UploadProduct", (String)JSONObject.toJSONString((Object)uploadProductTraceData, (JSONWriter.Feature[])new JSONWriter.Feature[0]), (String)bundleName, (String)projectId);
    }

    private UploadProductTraceData initTraceData(JSONObject data, Result uploadResult) {
        UploadProductTraceData uploadProductTraceData = new UploadProductTraceData();
        uploadProductTraceData.setDistributionMode("custom");
        uploadProductTraceData.setDistributionType(UploadTraceUtil.getDistributionType(data.getIntValue("businessTag")));
        uploadProductTraceData.setSymbol(data.getBoolean("ifUploadSymbol"));
        uploadProductTraceData.setBuildVersion(data.getBoolean("ifManageBuildVersion"));
        String signMethod = data.getString("signMethod");
        uploadProductTraceData.setResign(new ReSign(signMethod));
        if (!uploadResult.isSuccess()) {
            UploadTraceUtil.updateResult(uploadProductTraceData, uploadResult.getErrorMessage(), uploadResult.getFailedState());
            return uploadProductTraceData;
        }
        uploadProductTraceData.setUploadApp(new UploadApp());
        if (uploadResult.getIfUploadSymbol()) {
            uploadProductTraceData.setUploadSymbol(new UploadSymbol());
        }
        return uploadProductTraceData;
    }

    private Result getUploadResult(JSONObject jsonObject) {
        String appPath = jsonObject.getString("appPath");
        if (!PathSecurityUtil.isPathSafe(appPath)) {
            return Result.failure("appPath is invalid", 1);
        }
        String appId = jsonObject.getString("appId");
        String teamId = jsonObject.getString("teamId");
        String bundleName = jsonObject.getString("bundleName");
        int businessTag = jsonObject.getIntValue("businessTag");
        boolean ifUploadSymbol = jsonObject.getBoolean("ifUploadSymbol");
        ReSignService.UploadParams params = new ReSignService.UploadParams(appPath, appId, teamId, bundleName, businessTag, this.project);
        Result<UploadProductUtil.TestResult> testResultResult = ReSignService.getInstance().uploadAppAndSymbol(params, ifUploadSymbol);
        if (!testResultResult.isSuccess()) {
            return Result.failure(testResultResult.getErrorMessage(), testResultResult.getFailedState());
        }
        return Result.success("", testResultResult.getIfUploadSymbol());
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/upload/UploadProductHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

