/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.util.TraceUtils
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.HttpEntity
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.apache.http.entity.ContentType
 *  org.apache.http.entity.FileEntity
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AclApplyTraceData;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.util.FileUploadUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.huawei.deveco.projectmodel.ohos.util.TraceUtils;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicBoolean;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.HttpEntity;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.apache.http.entity.ContentType;
import org.apache.http.entity.FileEntity;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class ApplyAclPermissionHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(ApplyAclPermissionHandler.class);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-APPLY_ACL_PERMISSION", (int)1);
    private static final ScheduledExecutorService ATTACHMENT_CHECK_EXECUTOR = AppExecutorUtil.createBoundedScheduledExecutorService((String)"PROJECT_MGMT-UPLOAD_ACL_ATTACHMENT", (int)1);
    private static final long MAX_ATTACHMENT_SIZE = 524288000L;
    private static final String ACL_APPLY_ACTION = "ACLApply";
    private final Project project;

    public ApplyAclPermissionHandler(Project project) {
        this.project = project;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            ApplyAclPermissionHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            ApplyAclPermissionHandler.$$$reportNull$$$0(1);
        }
        EXECUTOR.execute(() -> {
            PermissionData aclInfo = null;
            try {
                aclInfo = (PermissionData)JSON.parseObject((String)data, PermissionData.class);
            }
            catch (JSONException exception) {
                LOGGER.warn("failed to get acl permissions to apply: invalid data");
                callback.failure(-1, HosProjectMgmtBundle.message("acl.request.error", new Object[0]));
                return;
            }
            List<PermissionInfo> needApplyPermission = aclInfo.getPermissionInfoList().stream().filter(aclDetailToSend -> !aclDetailToSend.getPermissionLanguages().isApplying() && !aclDetailToSend.getPermissionLanguages().isApplied()).toList();
            if (needApplyPermission.isEmpty()) {
                callback.success("no need to apply ACL permissions.");
                return;
            }
            ResultInfo resultInfo = new ResultInfo();
            AclApplyTraceData failedReason = new AclApplyTraceData();
            boolean applyResult = this.sendApplyAclPermissionRequest(aclInfo, needApplyPermission, resultInfo, failedReason);
            if (applyResult) {
                callback.success("");
            } else {
                callback.failure(-1, resultInfo.getResultContent());
            }
            this.traceAclApplyResult(needApplyPermission, applyResult, failedReason.getFailedCause());
        });
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private boolean sendApplyAclPermissionRequest(PermissionData permissionData, List<PermissionInfo> permissions, ResultInfo resultInfo, AclApplyTraceData failedReason) {
        String url = CommonUtil.getCloudRequestUrl("agc.apply.acl.permission.list");
        String appId = permissionData.getAppId();
        String teamId = permissionData.getTeamId();
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("uid", LoginAccount.getInstance().getUserId());
        header.put("teamId", teamId);
        header.put("appId", appId);
        JSONObject params = new JSONObject();
        Optional<Object> objectId = Optional.empty();
        if (!StringUtil.isEmpty((String)permissionData.getAttachment()) && (objectId = this.handleAttachment(permissionData.getAttachment(), teamId, resultInfo, appId)).isEmpty()) {
            failedReason.setFailedCause("attachment is invalid");
            return false;
        }
        params.put((Object)"attachment", (Object)objectId.orElse(""));
        JSONArray aclLists = new JSONArray();
        this.convertPermissionToAclRequest(aclLists, permissions);
        params.put((Object)"aclPermissionList", (Object)aclLists);
        try (CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, params);){
            String responseContent = SERVICE.buildPostResponseContent(response, this.project, url, header, params);
            if (StringUtils.isEmpty((CharSequence)responseContent)) {
                this.setResultWithErrorMessage(resultInfo, HosProjectMgmtBundle.message("acl.request.error", new Object[0]));
                LOGGER.warn("sendApplyAclPermissionRequest valid responseContent is null");
                failedReason.setFailedCause("responseContent is null");
                boolean bl = false;
                return bl;
            }
            JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
            JSONObject ret = jsonObject.getJSONObject("ret");
            int code = ret.getIntValue("code");
            if (code == 0) {
                boolean bl = true;
                return bl;
            }
            this.setResultWithErrorMessage(resultInfo, HosProjectMgmtBundle.message("acl.request.error", new Object[0]));
            LOGGER.warn(String.format(Locale.ROOT, "send apply acl permission request, %s", code));
            failedReason.setFailedCause("responseContent is invalid");
            boolean bl = false;
            return bl;
        }
        catch (IOException exception) {
            this.setResultWithErrorMessage(resultInfo, HosProjectMgmtBundle.message("acl.request.error", new Object[0]));
            LOGGER.warn("sendApplyAclPermissionRequest Error closing response", (Throwable)exception);
            failedReason.setFailedCause("sendApplyAclPermissionRequest Error closing response");
            return false;
        }
    }

    private void traceAclApplyResult(List<PermissionInfo> permissions, boolean applyResult, String failedReason) {
        ProjectModel projectModel = ProjectModelManager.getInstance().getTargetProjectModel(this.project);
        if (projectModel == null) {
            LOGGER.warn("projectModel is null");
            return;
        }
        String projectId = ProjectUtil.getProjectId((String)projectModel.getProjectPath());
        String bundleName = projectModel.getBundleName();
        AclApplyTraceData traceData = new AclApplyTraceData();
        traceData.setAcl(permissions.stream().map(PermissionInfo::getPermissionName).toList());
        traceData.setApplyResult(applyResult ? "success" : "failed");
        traceData.setFailedCause(applyResult ? "" : failedReason);
        TraceUtils.trace((String)ACL_APPLY_ACTION, (String)JSONObject.toJSONString((Object)traceData, (JSONWriter.Feature[])new JSONWriter.Feature[0]), (String)bundleName, (String)projectId);
    }

    private void convertPermissionToAclRequest(JSONArray aclLists, List<PermissionInfo> permissions) {
        permissions.forEach(permissionInfo -> {
            JSONObject permission = new JSONObject();
            permission.put((Object)"name", (Object)permissionInfo.getPermissionName());
            permission.put((Object)"reason", (Object)permissionInfo.getPermissionLanguages().getReasonTemplate());
            permission.put((Object)"sceneKey", (Object)permissionInfo.getSceneKey());
            aclLists.add((Object)permission);
        });
    }

    private Optional<String> handleAttachment(String attachmentPath, String teamId, ResultInfo resultInfo, String appId) {
        File attachment = new File(attachmentPath);
        if (!this.checkFileValidity(attachment)) {
            resultInfo.setErrorCode(-1);
            resultInfo.setResultContent(HosProjectMgmtBundle.message("acl.attachment.size.error", new Object[0]));
            return Optional.empty();
        }
        Optional<String> objectId = this.uploadAttachment(teamId, attachment, resultInfo, appId);
        if (!resultInfo.isSuccess() || objectId.isEmpty()) {
            resultInfo.setErrorCode(-1);
            return Optional.empty();
        }
        return objectId;
    }

    private boolean checkFileValidity(File attachment) {
        if (attachment == null || !attachment.exists()) {
            return false;
        }
        if (!FileUploadUtil.isSupportedAttachmentType(attachment.getName())) {
            LOGGER.warn("checkFileValidity: unsupported file type: " + attachment.getName());
            return false;
        }
        long fileSizeInBytes = attachment.length();
        return fileSizeInBytes <= 524288000L;
    }

    private Optional<String> uploadAttachment(String teamId, File attachment, ResultInfo resultInfo, String appId) {
        Optional<CommonUrlInfo> commonUrlInfo = this.tryToGetUploadUrl(teamId, attachment);
        if (commonUrlInfo.isEmpty()) {
            this.setFileUploadFailedResult(resultInfo);
            return Optional.empty();
        }
        boolean uploadResult = this.uploadAclAttachment(commonUrlInfo.get(), attachment, teamId, appId);
        if (!uploadResult) {
            this.setFileUploadFailedResult(resultInfo);
            LOGGER.warn("upload file failed");
            return Optional.empty();
        }
        boolean startCheckTaskResult = this.startCheckFileTask(teamId, commonUrlInfo.get().objectId);
        if (!startCheckTaskResult) {
            this.setFileUploadFailedResult(resultInfo);
            LOGGER.warn("start check file task failed");
            return Optional.empty();
        }
        Optional<String> validObjectId = this.checkFileValidity(teamId, commonUrlInfo.get().objectId);
        if (validObjectId.isEmpty()) {
            this.setFileUploadFailedResult(resultInfo);
            LOGGER.warn("check attach file task status failed");
            return Optional.empty();
        }
        return validObjectId;
    }

    private void setFileUploadFailedResult(ResultInfo resultInfo) {
        this.setResultWithErrorMessage(resultInfo, HosProjectMgmtBundle.message("acl.attachment.upload.limit", new Object[0]));
    }

    private void setResultWithErrorMessage(ResultInfo resultInfo, String message) {
        resultInfo.setSuccess(false);
        resultInfo.setResultContent(message);
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private Optional<CommonUrlInfo> tryToGetUploadUrl(String teamId, File attachment) {
        String url = CommonUtil.getCloudRequestUrl("agc.app.init.full");
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("teamId", teamId);
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        JSONObject params = new JSONObject();
        params.put((Object)"fileId", (Object)attachment.getName());
        params.put((Object)"fileName", (Object)attachment.getName());
        params.put((Object)"contentLength", (Object)attachment.length());
        try (CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, params);){
            String responseContent = SERVICE.buildPostResponseContent(response, this.project, url, header, params);
            if (StringUtils.isEmpty((CharSequence)responseContent)) {
                LOGGER.warn("get upload acl attachment url failed: request failed");
                Optional<CommonUrlInfo> optional = Optional.empty();
                return optional;
            }
            JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
            JSONObject urlInfoObject = jsonObject.getJSONObject("urlInfo");
            if (urlInfoObject == null) {
                LOGGER.warn(String.format(Locale.ROOT, "get upload acl attachment url failed: invalid response, %s", responseContent));
                Optional<CommonUrlInfo> optional = Optional.empty();
                return optional;
            }
            Optional<CommonUrlInfo> optional = Optional.of((CommonUrlInfo)JSONObject.parseObject((String)urlInfoObject.toJSONString(new JSONWriter.Feature[0]), CommonUrlInfo.class));
            return optional;
        }
        catch (IOException exception) {
            LOGGER.warn("tryToGetUploadUrl Error closing response", (Throwable)exception);
            return Optional.empty();
        }
    }

    private boolean uploadAclAttachment(CommonUrlInfo urlInfo, File attachment, String teamId, String appId) {
        if (attachment.length() < 0x1400000L) {
            return this.uploadSingleAttachment(urlInfo, attachment);
        }
        String objectId = FileUploadUtil.uploadLargeFile(attachment, teamId, appId);
        return !StringUtil.isEmpty((String)objectId);
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private boolean uploadSingleAttachment(CommonUrlInfo urlInfo, File attachment) {
        String uploadUrl = urlInfo.getUrl();
        Map<String, String> headers = urlInfo.getHeaders();
        FileEntity entity = new FileEntity(attachment, ContentType.DEFAULT_BINARY);
        try (CloseableHttpResponse response = RequestAdapter.getInstance().doPutEntity(uploadUrl, (HttpEntity)entity, headers);){
            if (response == null) {
                LOGGER.warn("upload acl attachment: responseEntity is null.");
                boolean bl = false;
                return bl;
            }
            int statusCode = response.getStatusLine().getStatusCode();
            if (statusCode != 200) {
                LOGGER.warn(String.format(Locale.ROOT, "upload acl attachment: upload failed with code: %s", statusCode));
                boolean bl = false;
                return bl;
            }
            boolean bl = true;
            return bl;
        }
        catch (IOException exception) {
            LOGGER.warn("failed to request upload file using obs", (Throwable)exception);
            return false;
        }
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private boolean startCheckFileTask(String teamId, String objectId) {
        String url = CommonUtil.getCloudRequestUrl("agc.create.check.file.task") + "?autoDelete=true";
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("teamId", teamId);
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        JSONObject params = new JSONObject();
        JSONArray objectArray = new JSONArray();
        objectArray.add((Object)objectId);
        params.put((Object)"objectIds", (Object)objectArray);
        try (CloseableHttpResponse checkResponse = RequestAdapter.getInstance().doPost(url, header, params);){
            String checkResponseContent = SERVICE.buildPostResponseContent(checkResponse, this.project, url, header, params);
            if (StringUtils.isEmpty((CharSequence)checkResponseContent)) {
                LOGGER.warn("create check acl attachment file task failed.");
                boolean bl = false;
                return bl;
            }
            JSONObject checkResponseContentObject = CommonUtil.parseProcess(checkResponseContent);
            JSONObject ret = checkResponseContentObject.getJSONObject("ret");
            if (ret.getIntValue("code") == 0) {
                boolean bl = true;
                return bl;
            }
            LOGGER.warn(String.format(Locale.ROOT, "create check acl attachment file task, %s", checkResponseContent));
            boolean bl = false;
            return bl;
        }
        catch (IOException exception) {
            LOGGER.warn("startCheckFileTask Error closing response", (Throwable)exception);
            return false;
        }
    }

    private Optional<String> checkFileValidity(String teamId, String objectId) {
        CompletableFuture future = new CompletableFuture();
        AtomicBoolean shouldStop = new AtomicBoolean(false);
        long checkTimeoutMillis = 30000L;
        long checkIntervalMillis = 1000L;
        ATTACHMENT_CHECK_EXECUTOR.scheduleWithFixedDelay(() -> {
            if (shouldStop.get()) {
                return;
            }
            if (this.executeCheckFileTask(teamId, objectId)) {
                shouldStop.set(true);
                future.complete(true);
            }
        }, checkIntervalMillis, checkIntervalMillis, TimeUnit.MILLISECONDS);
        try {
            future.get(checkTimeoutMillis, TimeUnit.MILLISECONDS);
            return Optional.of(objectId);
        }
        catch (InterruptedException | ExecutionException exception) {
            LOGGER.warn("execute checkAclAttachmentFileValidity failed", (Throwable)exception);
            shouldStop.set(true);
            return Optional.empty();
        }
        catch (TimeoutException timeoutException) {
            LOGGER.warn("check file validity timeout");
            shouldStop.set(true);
            return Optional.empty();
        }
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private boolean executeCheckFileTask(String teamId, String objectId) {
        String checkUrl = CommonUtil.getCloudRequestUrl("agc.get.download.url") + "?objectId=" + objectId;
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("teamId", teamId);
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        JSONObject param = new JSONObject();
        try (CloseableHttpResponse checkResponse = RequestAdapter.getInstance().doPost(checkUrl, header, param);){
            String checkResponseContent = SERVICE.buildPostResponseContent(checkResponse, this.project, checkUrl, header, param);
            if (StringUtils.isEmpty((CharSequence)checkResponseContent)) {
                LOGGER.warn("check upload attachment task status failed: response is empty");
                boolean bl = false;
                return bl;
            }
            JSONObject checkResponseContentObject = CommonUtil.parseProcess(checkResponseContent);
            int result2 = checkResponseContentObject.getJSONObject("ret").getIntValue("code");
            if (result2 == 0) {
                LOGGER.info("Task completed, stopping timer...");
                boolean bl = true;
                return bl;
            }
            boolean bl = false;
            return bl;
        }
        catch (IOException exception) {
            LOGGER.warn("executeCheckFileTask Error closing response", (Throwable)exception);
            return false;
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/ApplyAclPermissionHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    private static class PermissionData {
        private String teamId;
        private String appId;
        private List<PermissionInfo> permissionInfoList;
        private String attachment;

        private PermissionData() {
        }

        @Generated
        public String getTeamId() {
            return this.teamId;
        }

        @Generated
        public String getAppId() {
            return this.appId;
        }

        @Generated
        public List<PermissionInfo> getPermissionInfoList() {
            return this.permissionInfoList;
        }

        @Generated
        public String getAttachment() {
            return this.attachment;
        }

        @Generated
        public void setTeamId(String teamId) {
            this.teamId = teamId;
        }

        @Generated
        public void setAppId(String appId) {
            this.appId = appId;
        }

        @Generated
        public void setPermissionInfoList(List<PermissionInfo> permissionInfoList) {
            this.permissionInfoList = permissionInfoList;
        }

        @Generated
        public void setAttachment(String attachment) {
            this.attachment = attachment;
        }
    }

    private static class CommonUrlInfo {
        String objectId;
        String url;
        Map<String, String> headers;

        private CommonUrlInfo() {
        }

        @Generated
        public String getObjectId() {
            return this.objectId;
        }

        @Generated
        public String getUrl() {
            return this.url;
        }

        @Generated
        public Map<String, String> getHeaders() {
            return this.headers;
        }

        @Generated
        public void setObjectId(String objectId) {
            this.objectId = objectId;
        }

        @Generated
        public void setUrl(String url) {
            this.url = url;
        }

        @Generated
        public void setHeaders(Map<String, String> headers) {
            this.headers = headers;
        }
    }

    private static class PermissionInfo {
        private String permissionName;
        private PermissionLanguages permissionLanguages;
        private String sceneKey;

        private PermissionInfo() {
        }

        @Generated
        public String getPermissionName() {
            return this.permissionName;
        }

        @Generated
        public PermissionLanguages getPermissionLanguages() {
            return this.permissionLanguages;
        }

        @Generated
        public String getSceneKey() {
            return this.sceneKey;
        }

        @Generated
        public void setPermissionName(String permissionName) {
            this.permissionName = permissionName;
        }

        @Generated
        public void setPermissionLanguages(PermissionLanguages permissionLanguages) {
            this.permissionLanguages = permissionLanguages;
        }

        @Generated
        public void setSceneKey(String sceneKey) {
            this.sceneKey = sceneKey;
        }
    }

    private static class PermissionLanguages {
        private boolean applied;
        private boolean applying;
        private String briefInfo;
        private String desc;
        private String language;
        private String reasonPrompt;
        private String reasonTemplate;

        private PermissionLanguages() {
        }

        @Generated
        public boolean isApplied() {
            return this.applied;
        }

        @Generated
        public boolean isApplying() {
            return this.applying;
        }

        @Generated
        public String getBriefInfo() {
            return this.briefInfo;
        }

        @Generated
        public String getDesc() {
            return this.desc;
        }

        @Generated
        public String getLanguage() {
            return this.language;
        }

        @Generated
        public String getReasonPrompt() {
            return this.reasonPrompt;
        }

        @Generated
        public String getReasonTemplate() {
            return this.reasonTemplate;
        }

        @Generated
        public void setApplied(boolean applied) {
            this.applied = applied;
        }

        @Generated
        public void setApplying(boolean applying) {
            this.applying = applying;
        }

        @Generated
        public void setBriefInfo(String briefInfo) {
            this.briefInfo = briefInfo;
        }

        @Generated
        public void setDesc(String desc) {
            this.desc = desc;
        }

        @Generated
        public void setLanguage(String language) {
            this.language = language;
        }

        @Generated
        public void setReasonPrompt(String reasonPrompt) {
            this.reasonPrompt = reasonPrompt;
        }

        @Generated
        public void setReasonTemplate(String reasonTemplate) {
            this.reasonTemplate = reasonTemplate;
        }
    }
}

