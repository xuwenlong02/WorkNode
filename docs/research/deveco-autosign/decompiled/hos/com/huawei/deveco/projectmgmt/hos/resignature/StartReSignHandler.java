/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmgmt.ohos.utils.CommonProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.util.TraceUtils
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignService;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignStatus;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignStatusManager;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignTaskContext;
import com.huawei.deveco.projectmgmt.hos.resignature.Result;
import com.huawei.deveco.projectmgmt.hos.utils.UploadProductUtil;
import com.huawei.deveco.projectmgmt.hos.utils.UploadTraceUtil;
import com.huawei.deveco.projectmgmt.hos.utils.model.ReSign;
import com.huawei.deveco.projectmgmt.hos.utils.model.UploadProductTraceData;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmgmt.ohos.utils.CommonProjectUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.huawei.deveco.projectmodel.ohos.util.TraceUtils;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class StartReSignHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(StartReSignHandler.class);
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-START_RESIGN_HANDLER", (int)1);
    @Nullable
    private final Project project;

    public StartReSignHandler(@Nullable Project project) {
        this.project = project;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            StartReSignHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            StartReSignHandler.$$$reportNull$$$0(1);
        }
        LOGGER.info(String.format(Locale.ENGLISH, "StartReSignHandler received request: %s", data));
        EXECUTOR.execute(() -> {
            try {
                ReSignTaskParams params = this.parseRequest(data);
                String taskId = this.initializeTask();
                this.sendTaskIdResponse(callback, taskId);
                this.executeReSignTask(taskId, params);
            }
            catch (IllegalArgumentException exception) {
                callback.success("");
            }
            catch (JSONException jsonException) {
                LOGGER.warn("parse resign param error");
                callback.success("");
            }
        });
    }

    private ReSignTaskParams parseRequest(String data) {
        try {
            JSONObject request = JSON.parseObject((String)data);
            if (request == null) {
                throw new IllegalArgumentException("ReSignTaskParams request cannot be null");
            }
            int businessTag = request.containsKey("businessTag") ? request.getIntValue("businessTag") : 0;
            String appPath = request.getString("appPath");
            String appId = request.getString("appId");
            String teamId = request.getString("teamId");
            String bundleName = request.getString("bundleName");
            String buildVersion = request.getString("buildVersion");
            Integer versionCode = request.getInteger("versionCode");
            String versionName = request.getString("versionName");
            LOGGER.info(String.format(Locale.ENGLISH, "Parsed request - appPath: %s, appId: %s, teamId: %s, bundleName: %s, businessTag: %d, buildVersion: %s, versionCode: %d, versionName: %s", appPath, appId, teamId, bundleName, businessTag, buildVersion, versionCode, versionName));
            this.validateRequiredField("appPath", appPath);
            this.validateRequiredField("appId", appId);
            this.validateRequiredField("teamId", teamId);
            this.validateRequiredField("bundleName", bundleName);
            this.validateRequiredField("buildVersion", buildVersion);
            this.validateNotNullField("versionCode", versionCode);
            this.validateRequiredField("versionName", versionName);
            return new ReSignTaskParams(appPath, appId, teamId, bundleName, businessTag, this.project, buildVersion, versionCode, versionName);
        }
        catch (JSONException | IllegalArgumentException exception) {
            throw new IllegalArgumentException(exception);
        }
    }

    private void validateRequiredField(String fieldName, String value) {
        if (value == null || value.trim().isEmpty()) {
            throw new IllegalArgumentException(fieldName + " cannot be null or empty");
        }
    }

    private void validateNotNullField(String fieldName, Integer value) {
        if (value == null) {
            throw new IllegalArgumentException(fieldName + " cannot be null");
        }
    }

    private String initializeTask() {
        String taskId = UUID.randomUUID().toString();
        LOGGER.info(String.format(Locale.ENGLISH, "Generated taskId: %s", taskId));
        ReSignStatusManager.getInstance().initializeStatus(taskId);
        LOGGER.info(String.format(Locale.ENGLISH, "Initialized status for task: %s", taskId));
        return taskId;
    }

    private void sendTaskIdResponse(CefQueryCallback callback, String taskId) {
        JSONObject response = new JSONObject();
        response.put((Object)"taskId", (Object)taskId);
        callback.success(JSON.toJSONString((Object)response));
        LOGGER.info(String.format(Locale.ENGLISH, "Returned taskId to frontend: %s", taskId));
    }

    private String getFailedStepInfo(String errorMessage, int failState) {
        if (errorMessage != null && errorMessage.contains("ReSign failed")) {
            return "FailStepReSign";
        }
        if (failState == 3) {
            return "FailStepUploadSymbol";
        }
        return "FailStepUploadApp";
    }

    private void executeReSignTask(String taskId, ReSignTaskParams params) {
        ReSignTaskContext.setTaskId(taskId);
        LOGGER.info(String.format(Locale.ENGLISH, "Starting re-sign task - taskId: %s, appPath: %s, businessTag: %d", taskId, params.getAppPath(), params.getBusinessTag()));
        UploadProductTraceData traceData = this.initUploadTraceData(params);
        ReSignResult result2 = this.doReSign(taskId, params, traceData);
        this.cleanupTaskResources(taskId, traceData, result2);
    }

    private ReSignResult doReSign(String taskId, ReSignTaskParams params, UploadProductTraceData traceData) {
        Path tempFileToClean = null;
        int failState = 0;
        try {
            LOGGER.info(String.format(Locale.ENGLISH, "Task %s: Validating app", taskId));
            ReSignStatusManager.getInstance().updateStatus(taskId, ReSignStatus.VALIDATING_APP);
            LOGGER.info(String.format(Locale.ENGLISH, "Task %s: Updating build version", taskId));
            ReSignStatusManager.getInstance().updateStatus(taskId, ReSignStatus.UPDATING_BUILD_VERSION);
            UploadProductUtil.PackInfo packInfo = StartReSignHandler.getPackInfo(params);
            tempFileToClean = new UploadProductUtil().updateBuildVersion(params.getProject(), params.getAppPath(), packInfo);
            LOGGER.info(String.format(Locale.ENGLISH, "Task %s: Re-signing app", taskId));
            ReSignStatusManager.getInstance().updateStatus(taskId, ReSignStatus.RE_SIGNING);
            String appPathToSign = tempFileToClean != null ? tempFileToClean.toFile().getCanonicalPath() : params.getAppPath();
            ReSignService.ReSignAndUploadParams reSignAndUploadParams = new ReSignService.ReSignAndUploadParams(appPathToSign, params.getAppPath(), params.getAppId(), params.getTeamId(), params.getBundleName(), params.getBusinessTag(), params.getProject());
            Result<ReSignService.ReSignAndUploadResult> result2 = ReSignService.getInstance().reSignAndUpload(reSignAndUploadParams, traceData);
            if (!result2.isSuccess()) {
                failState = result2.getFailedState();
                UploadTraceUtil.updateResult(traceData, result2.getErrorMessage(), failState);
                throw new IllegalStateException(result2.getErrorMessage());
            }
            String reSignedAppPath = result2.getData().getReSignedAppPath();
            String reSignedAppName = new File(reSignedAppPath).getName();
            LOGGER.info(String.format(Locale.ENGLISH, "Task %s: Re-sign succeeded, path: %s, name: %s", taskId, reSignedAppPath, reSignedAppName));
            ReSignStatusManager.getInstance().updateStatus(taskId, ReSignStatus.SUCCESS);
            ReSignStatusManager.getInstance().updateReSignedAppName(taskId, reSignedAppName);
        }
        catch (InterruptedException ex) {
            LOGGER.info(String.format(Locale.ENGLISH, "Task %s: Re-sign cancelled - %s", taskId, ex.getMessage()));
            ReSignStatusManager.getInstance().updateStatus(taskId, ReSignStatus.CANCELLED);
        }
        catch (IOException | RuntimeException ex) {
            LOGGER.warn(String.format(Locale.ENGLISH, "Task %s: Re-sign failed - %s", taskId, ex.getMessage()), (Throwable)ex);
            if (failState != 2 && failState != 3) {
                UploadTraceUtil.updateResignResult(traceData, ex.getMessage());
            }
            ReSignStatusManager.getInstance().updateStatus(taskId, ReSignStatus.FAILED, ex.getMessage() + this.getFailedStepInfo(ex.getMessage(), failState));
        }
        return new ReSignResult(tempFileToClean, failState);
    }

    private void cleanupTaskResources(String taskId, UploadProductTraceData traceData, ReSignResult reSignResult) {
        ProjectModel projectModel = CommonProjectUtil.getProjectModel((Project)this.project);
        String bundleName = "";
        String projectId = "";
        if (projectModel != null) {
            String projectPath = projectModel.getProjectPath();
            projectId = ProjectUtil.getProjectId((String)projectPath);
            bundleName = projectModel.getBundleName();
        }
        TraceUtils.trace((String)"UploadProduct", (String)JSONObject.toJSONString((Object)traceData, (JSONWriter.Feature[])new JSONWriter.Feature[0]), (String)bundleName, (String)projectId);
        this.clearTempFiles(reSignResult.tempFileToClean);
        ReSignTaskContext.clearTaskId();
        LOGGER.info(String.format(Locale.ENGLISH, "Task %s: Cleared task context", taskId));
    }

    private void clearTempFiles(Path tempFileToClean) {
        if (tempFileToClean != null) {
            try {
                Files.deleteIfExists(tempFileToClean);
            }
            catch (IOException e) {
                LOGGER.warn("failed to delete temp file", (Throwable)e);
            }
        }
    }

    private UploadProductTraceData initUploadTraceData(ReSignTaskParams params) {
        UploadProductTraceData traceData = new UploadProductTraceData();
        traceData.setSymbol(true);
        traceData.setBuildVersion(true);
        traceData.setDistributionType(UploadTraceUtil.getDistributionType(params.getBusinessTag()));
        traceData.setDistributionMode(UploadTraceUtil.getDistributionMode(params.getBusinessTag()));
        ReSign reSign = new ReSign("auto");
        traceData.setResign(reSign);
        return traceData;
    }

    private static @NotNull UploadProductUtil.PackInfo getPackInfo(ReSignTaskParams params) {
        UploadProductUtil.PackInfo packInfo = new UploadProductUtil.PackInfo();
        packInfo.setAppId(params.getAppId());
        packInfo.setTeamId(params.getTeamId());
        UploadProductUtil.VersionInfo versionInfo = new UploadProductUtil.VersionInfo();
        versionInfo.setBuildVersion(params.getBuildVersion());
        versionInfo.setVersionCode(params.getVersionCode());
        versionInfo.setVersionName(params.getVersionName());
        packInfo.setVersionInfo(versionInfo);
        UploadProductUtil.PackInfo packInfo2 = packInfo;
        if (packInfo2 == null) {
            StartReSignHandler.$$$reportNull$$$0(2);
        }
        return packInfo2;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 2 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "data";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "callback";
                break;
            }
            case 2: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/deveco/projectmgmt/hos/resignature/StartReSignHandler";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/deveco/projectmgmt/hos/resignature/StartReSignHandler";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[1] = "getPackInfo";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "onQuery";
                break;
            }
            case 2: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 2 -> new IllegalStateException(string);
        };
    }

    private static class ReSignTaskParams {
        private final String appPath;
        private final String appId;
        private final String teamId;
        private final String bundleName;
        private final int businessTag;
        private final Project project;
        private final String buildVersion;
        private final int versionCode;
        private final String versionName;

        ReSignTaskParams(String appPath, String appId, String teamId, String bundleName, int businessTag, Project project, String buildVersion, int versionCode, String versionName) {
            this.appPath = appPath;
            this.appId = appId;
            this.teamId = teamId;
            this.bundleName = bundleName;
            this.businessTag = businessTag;
            this.project = project;
            this.buildVersion = buildVersion;
            this.versionCode = versionCode;
            this.versionName = versionName;
        }

        public String getAppPath() {
            return this.appPath;
        }

        public String getAppId() {
            return this.appId;
        }

        public String getTeamId() {
            return this.teamId;
        }

        public String getBundleName() {
            return this.bundleName;
        }

        public int getBusinessTag() {
            return this.businessTag;
        }

        public Project getProject() {
            return this.project;
        }

        public String getBuildVersion() {
            return this.buildVersion;
        }

        public int getVersionCode() {
            return this.versionCode;
        }

        public String getVersionName() {
            return this.versionName;
        }
    }

    private record ReSignResult(Path tempFileToClean, int failState) {
    }
}

