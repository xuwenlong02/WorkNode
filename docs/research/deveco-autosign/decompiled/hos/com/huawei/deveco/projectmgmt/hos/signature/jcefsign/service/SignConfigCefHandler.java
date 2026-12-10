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
 *  com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl
 *  com.huawei.deveco.hos.login.service.HiAiLoginService
 *  com.huawei.deveco.hos.login.service.RefreshTokenService
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.SignException
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.util.TraceUtils
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.ModalityState
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.fileChooser.FileChooser
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.fileChooser.FileChooserDescriptorFactory
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.util.Pair
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  com.intellij.util.io.HttpRequests
 *  com.intellij.util.io.HttpRequests$Request
 *  com.intellij.util.io.RequestBuilder
 *  com.intellij.util.net.HttpConfigurable
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.client.methods.CloseableHttpResponse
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
import com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.service.RefreshTokenService;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.HosAutoSigningService;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.ApplyParams;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.ApplySubmitParams;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AutoSignParam;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityApplyTraceData;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityInfo;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityService;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilitySubmitResult;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.util.FileUploadUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.AppBriefInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.SigningConfigsUtil;
import com.huawei.deveco.projectmgmt.hos.signature.util.CapabilityUtil;
import com.huawei.deveco.projectmgmt.hos.signature.util.PermissionUtil;
import com.huawei.deveco.projectmgmt.hos.utils.PathSecurityUtil;
import com.huawei.deveco.projectmgmt.hos.utils.SignTraceUtil;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.huawei.deveco.projectmodel.ohos.util.TraceUtils;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.ide.BrowserUtil;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.ModalityState;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.fileChooser.FileChooser;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.fileChooser.FileChooserDescriptorFactory;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.util.Pair;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.concurrency.AppExecutorUtil;
import com.intellij.util.io.HttpRequests;
import com.intellij.util.io.RequestBuilder;
import com.intellij.util.net.HttpConfigurable;
import java.awt.Component;
import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.MalformedURLException;
import java.net.URL;
import java.nio.file.CopyOption;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import javax.swing.JComponent;
import javax.swing.JPanel;
import javax.swing.SwingUtilities;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class SignConfigCefHandler {
    private static final Logger LOGGER = Logger.getInstance(SignConfigCefHandler.class);
    private static final String LOGIN_TIME_OUT = HosProjectMgmtBundle.message("auto.sign.login.time.out.msg", new Object[0]);
    private static final long MAX_ATTACHMENT_SIZE = 524288000L;
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-HOS_AUTO_SIGN", (int)3);

    private static void checkLoginAndSuccess(CefQueryCallback callback, String message) {
        if (HiAiLoginService.getLoginFlag().booleanValue()) {
            callback.success(message);
        } else {
            callback.failure(2, SignConfigCefHandler.getTimeoutString());
        }
    }

    private static void checkLoginAndFail(CefQueryCallback callback, int reason, String message) {
        if (HiAiLoginService.getLoginFlag().booleanValue()) {
            callback.failure(reason, message);
        } else {
            callback.failure(2, SignConfigCefHandler.getTimeoutString());
        }
    }

    private static String getTimeoutString() {
        JSONObject result2 = new JSONObject();
        result2.put((Object)"errorAction", (Object)401);
        result2.put((Object)"msg", (Object)LOGIN_TIME_OUT);
        return result2.toJSONString(new JSONWriter.Feature[0]);
    }

    public static String getTeamId(JSONObject jsonObject, Map<String, String> userTeamList, Project project) {
        String teamIdFromObject = jsonObject.getString("teamId");
        String lastSelectedTeamId = HosAutoSigningService.getLastSelectedTeamId(project);
        if (lastSelectedTeamId.isEmpty() || !userTeamList.containsKey(lastSelectedTeamId)) {
            lastSelectedTeamId = (String)userTeamList.keySet().stream().findFirst().get();
        }
        return StringUtil.isEmpty((String)teamIdFromObject) ? lastSelectedTeamId : teamIdFromObject;
    }

    public static String filterMessage(String message, int errorCode) {
        String errorAction = HosAutoSigningService.getHelpMessage(message, errorCode);
        String filterStr = message;
        List<String> filterList = Arrays.asList("<br>", "<b>", "</b>", "<html>", "</html>");
        for (String filter : filterList) {
            if (!filterStr.contains(filter)) continue;
            filterStr = filterStr.replaceAll(filter, "");
        }
        JSONObject configObject = new JSONObject();
        configObject.put((Object)"errorAction", (Object)errorAction);
        configObject.put((Object)"msg", (Object)(filterStr + " "));
        configObject.put((Object)"errorCode", (Object)errorCode);
        return JSON.toJSONString((Object)configObject);
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private static String getDownloadUrl(String objectId, String teamId) {
        String url = String.format(Locale.ENGLISH, "%s?objectId=%s", CommonUtil.getCloudRequestUrl("agc.app.download.object.url"), objectId);
        String uid = LoginAccount.getInstance().getUserId();
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("Content-Type", "application/json");
        header.put("uid", uid);
        header.put("teamId", teamId);
        Project project = SignManager.getInstance().getProject();
        if (project != null) {
            RefreshTokenService.getInstance().refresh(project, false);
            header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        }
        JSONObject requestBody = new JSONObject();
        try (CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, requestBody);){
            JSONObject urlInfo;
            if (response == null) {
                String string = null;
                return string;
            }
            String responseContent = SERVICE.buildPostResponseContent(response, project, url, header, requestBody);
            if (StringUtils.isBlank((CharSequence)responseContent)) {
                String string = null;
                return string;
            }
            JSONObject result2 = JSONObject.parseObject((String)responseContent);
            JSONObject ret = result2.getJSONObject("ret");
            if (ret != null && ret.getIntValue("code") == 0 && (urlInfo = result2.getJSONObject("urlInfo")) != null) {
                String string = urlInfo.getString("url");
                return string;
            }
            LOGGER.warn("getDownloadUrl failed");
            String string = null;
            return string;
        }
        catch (JSONException | IOException e) {
            LOGGER.warn("getDownloadUrl parse error");
            return null;
        }
    }

    public static class DownloadSampleAttachmentHandler
    implements CefQueryHandler {
        private static final int CONNECT_TIME_OUT = 30000;

        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                DownloadSampleAttachmentHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                DownloadSampleAttachmentHandler.$$$reportNull$$$0(1);
            }
            LOGGER.info("DownloadSampleAttachmentHandler start");
            CapabilityUtil.JsonParseResult parseResult = CapabilityUtil.parseAndValidateJson(data);
            if (!parseResult.valid) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(HosProjectMgmtBundle.message(SignatureCodeInfo.INTERNAL_ERR.getMessageKey(), new Object[0]), 0));
                return;
            }
            JSONObject jsonObject = parseResult.jsonObject;
            this.processDownloadRequest(jsonObject, callback);
        }

        private void processDownloadRequest(JSONObject jsonObject, CefQueryCallback callback) {
            String objectId = jsonObject.getString("objectId");
            String fileName = jsonObject.getString("fileName");
            String teamId = jsonObject.getString("teamId");
            String capabilityKey = jsonObject.getString("capabilityKey");
            if (!this.validateDownloadParams(objectId, capabilityKey, callback)) {
                return;
            }
            if (StringUtils.isBlank((CharSequence)(teamId = this.resolveTeamId(teamId)))) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("teamId cannot be empty", 0));
                return;
            }
            String downloadUrl = SignConfigCefHandler.getDownloadUrl(objectId, teamId);
            if (downloadUrl == null) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("Failed to get download link", 0));
                return;
            }
            this.downloadAndSaveFile(downloadUrl, fileName, callback);
        }

        private boolean validateDownloadParams(String objectId, String capabilityKey, CefQueryCallback callback) {
            if (StringUtils.isBlank((CharSequence)objectId)) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("objectId cannot be empty", 0));
                return false;
            }
            if (StringUtils.isBlank((CharSequence)capabilityKey)) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("capabilityKey cannot be empty", 0));
                return false;
            }
            return true;
        }

        private String resolveTeamId(String teamId) {
            Map<String, String> teamMap;
            if (StringUtils.isNotBlank((CharSequence)teamId)) {
                return teamId;
            }
            String resolvedTeamId = teamId;
            Project project = SignManager.getInstance().getProject();
            if (project != null) {
                resolvedTeamId = HosAutoSigningService.getLastSelectedTeamId(project);
            }
            if (StringUtils.isBlank((CharSequence)resolvedTeamId) && (teamMap = SERVICE.getUserTeamList(project)) != null && !teamMap.isEmpty()) {
                resolvedTeamId = teamMap.keySet().iterator().next();
            }
            return resolvedTeamId;
        }

        private void downloadAndSaveFile(String downloadUrl, String fileName, CefQueryCallback callback) {
            String finalFileName;
            String tempDir = System.getProperty("java.io.tmpdir");
            String tempFilePath = Paths.get(tempDir, finalFileName = PathSecurityUtil.isFileNameSafe(fileName) ? fileName : "sample_attachment.zip").toString();
            boolean success = this.downloadFile(downloadUrl, tempFilePath);
            if (!success) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("Failed to download file", 0));
                return;
            }
            this.showSaveDialog(tempFilePath, callback);
        }

        private void showSaveDialog(String tempFilePath, CefQueryCallback callback) {
            Project project = SignManager.getInstance().getProject();
            if (project == null) {
                callback.failure(-1, "Project object is null");
                return;
            }
            FileChooserDescriptor descriptor = FileChooserDescriptorFactory.createSingleFolderDescriptor();
            descriptor.setTitle("Select Save Directory");
            SwingUtilities.invokeLater(() -> FileChooser.chooseFile((FileChooserDescriptor)descriptor, (Project)project, null, selectedFile -> {
                if (selectedFile != null) {
                    try {
                        File tempFile = new File(tempFilePath);
                        File destFile = new File(selectedFile.getPath(), new File(tempFilePath).getName());
                        Files.move(tempFile.toPath(), destFile.toPath(), new CopyOption[0]);
                        JSONObject result2 = new JSONObject();
                        result2.put((Object)"filePath", (Object)destFile.getPath());
                        callback.success(result2.toJSONString(new JSONWriter.Feature[0]));
                    }
                    catch (IOException e) {
                        LOGGER.warn("Move file warn");
                        callback.failure(-1, SignConfigCefHandler.filterMessage("Failed to save file: {}", 0));
                    }
                } else {
                    boolean deleted = new File(tempFilePath).delete();
                    if (!deleted) {
                        LOGGER.warn("Failed to delete temp file");
                    }
                    callback.success("");
                }
            }));
        }

        private boolean downloadFile(String newUrl, String filePath) {
            try {
                RequestBuilder requestBuilder = HttpRequests.request((String)newUrl).productNameAsUserAgent().connectTimeout(30000);
                return this.requestConnect(requestBuilder, filePath);
            }
            catch (IOException e) {
                LOGGER.warn(String.format(Locale.ENGLISH, "downloadFile: %s", e.getMessage()));
                return false;
            }
        }

        private boolean requestConnect(RequestBuilder requestBuilder, String filePath) throws IOException {
            return (Boolean)requestBuilder.connect(request -> this.processConnectRequest(request, filePath));
        }

        /*
         * Enabled aggressive block sorting
         * Enabled unnecessary exception pruning
         * Enabled aggressive exception aggregation
         */
        private boolean processConnectRequest(HttpRequests.Request request, String filePath) {
            try (InputStream inputStream2 = request.getInputStream();
                 BufferedInputStream in = new BufferedInputStream(inputStream2);){
                int offset;
                int readBytes;
                int contentLength = request.getConnection().getContentLength();
                byte[] fileData = new byte[contentLength];
                for (offset = 0; offset < contentLength && (readBytes = ((InputStream)in).read(fileData, offset, fileData.length - offset)) != -1; offset += readBytes) {
                }
                if (offset != contentLength) {
                    readBytes = 0;
                    return readBytes != 0;
                }
                try (FileOutputStream outputStream2 = new FileOutputStream(filePath);){
                    outputStream2.write(fileData);
                    outputStream2.flush();
                    return true;
                }
            }
            catch (IOException e) {
                LOGGER.warn(String.format(Locale.ENGLISH, "processConnectRequest error: %s", e.getMessage()));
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
            objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$DownloadSampleAttachmentHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class ChooseCapabilityFileHandler
    implements CefQueryHandler {
        private final Component rootPanel;

        public ChooseCapabilityFileHandler(Component rootPanel) {
            this.rootPanel = rootPanel;
        }

        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            Project project;
            if (data == null) {
                ChooseCapabilityFileHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                ChooseCapabilityFileHandler.$$$reportNull$$$0(1);
            }
            if ((project = SignManager.getInstance().getProject()) == null) {
                callback.failure(-1, "Project object is null");
                return;
            }
            FileChooserDescriptor descriptor = FileUploadUtil.createAttachmentFileChooser();
            descriptor.setTitle("Select Save Directory");
            ApplicationManager.getApplication().invokeLater(() -> FileChooser.chooseFile((FileChooserDescriptor)descriptor, (Project)project, null, selectedFile -> {
                if (selectedFile != null && selectedFile.exists()) {
                    JSONObject response = new JSONObject();
                    response.put((Object)"filePath", (Object)selectedFile.getPath());
                    response.put((Object)"fileName", (Object)selectedFile.getName());
                    response.put((Object)"fileSize", (Object)selectedFile.getLength());
                    callback.success(response.toJSONString(new JSONWriter.Feature[0]));
                } else {
                    callback.success("");
                }
            }), ModalityState.stateForComponent((Component)this.rootPanel));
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
            objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$ChooseCapabilityFileHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class SubmitCapabilityApplyHandler
    implements CefQueryHandler {
        private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
        private final ProjectModel projectModel;

        public SubmitCapabilityApplyHandler(ProjectModel projectModel) {
            this.projectModel = projectModel;
        }

        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                SubmitCapabilityApplyHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                SubmitCapabilityApplyHandler.$$$reportNull$$$0(1);
            }
            EXECUTOR.execute(() -> {
                LOGGER.info("SubmitCapabilityApplyHandler start");
                ApplyParams params = this.extractAndValidateParams(data, callback);
                if (params == null) {
                    return;
                }
                Pair<String, String> appProjectInfo = this.getAppProjectInfo(params.getBundleName(), callback);
                if (appProjectInfo == null) {
                    return;
                }
                String attachmentObjectId = this.uploadAttachmentIfNeeded(params, callback, (String)appProjectInfo.getFirst());
                if (attachmentObjectId == null) {
                    return;
                }
                this.submitApplication(params, appProjectInfo, attachmentObjectId, callback);
            });
        }

        private ApplyParams extractAndValidateParams(String data, CefQueryCallback callback) {
            int needUpload;
            String attachmentFilePath;
            String applyReason;
            String capabilityName;
            String serviceName;
            String capabilityKey;
            ApplyParams params;
            Map<String, String> teamMap;
            Project project;
            CapabilityUtil.JsonParseResult parseResult = CapabilityUtil.parseAndValidateJson(data);
            if (!parseResult.valid) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(HosProjectMgmtBundle.message(SignatureCodeInfo.INTERNAL_ERR.getMessageKey(), new Object[0]), 0));
                return null;
            }
            JSONObject jsonObject = parseResult.jsonObject;
            String bundleName = jsonObject.getString("bundleName");
            String teamId = jsonObject.getString("teamId");
            if (StringUtils.isBlank((CharSequence)teamId)) {
                teamId = AutoSignParam.getInstance().getTeamId();
            }
            if (StringUtils.isBlank((CharSequence)teamId) && (project = SignManager.getInstance().getProject()) != null && (teamMap = SERVICE.getUserTeamList(project)) != null && !teamMap.isEmpty()) {
                teamId = teamMap.keySet().iterator().next();
            }
            if (!this.validateRequiredParams(params = new ApplyParams(bundleName, teamId, capabilityKey = jsonObject.getString("capabilityKey"), serviceName = jsonObject.getString("serviceName"), capabilityName = jsonObject.getString("capabilityName"), applyReason = jsonObject.getString("applyReason"), attachmentFilePath = jsonObject.getString("attachmentFilePath"), needUpload = jsonObject.getIntValue("needUpload")), callback)) {
                return null;
            }
            if (!this.validateAttachment(params, callback)) {
                return null;
            }
            return params;
        }

        private boolean validateRequiredParams(ApplyParams params, CefQueryCallback callback) {
            if (StringUtils.isBlank((CharSequence)params.getCapabilityKey())) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("capabilityKey cannot be empty", 0));
                return false;
            }
            if (StringUtils.isBlank((CharSequence)params.getApplyReason())) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("Apply reason cannot be empty", 0));
                return false;
            }
            if (params.getNeedUpload() == 1 && StringUtils.isBlank((CharSequence)params.getAttachmentFilePath())) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("This permission requires attachment upload", 0));
                return false;
            }
            return true;
        }

        private boolean validateAttachment(ApplyParams params, CefQueryCallback callback) {
            File attachmentFile;
            if (StringUtils.isNotBlank((CharSequence)params.getAttachmentFilePath()) && (attachmentFile = new File(params.getAttachmentFilePath())).exists() && attachmentFile.length() > 524288000L) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(HosProjectMgmtBundle.message("kit.apply.attachment.size", new Object[0]), 0));
                return false;
            }
            return true;
        }

        private Pair<String, String> getAppProjectInfo(String bundleName, CefQueryCallback callback) {
            Project project = this.projectModel.getProject();
            Pair<String, String> appProjectInfo = SERVICE.getAppProjectInfo(project, bundleName);
            if (appProjectInfo == null) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("App info not found", 0));
                return null;
            }
            if (StringUtils.isBlank((CharSequence)((CharSequence)appProjectInfo.second))) {
                callback.failure(-1, SignConfigCefHandler.filterMessage("Project ID not found", 0));
                return null;
            }
            return appProjectInfo;
        }

        private String uploadAttachmentIfNeeded(ApplyParams params, CefQueryCallback callback, String appid) {
            if (StringUtils.isBlank((CharSequence)params.getAttachmentFilePath())) {
                return "";
            }
            String uid = LoginAccount.getInstance().getUserId();
            String attachmentObjectId = FileUploadUtil.uploadCapabilityAttachmentAndGetObjectId(params.getAttachmentFilePath(), uid, params.getTeamId(), appid);
            if (StringUtils.isBlank((CharSequence)attachmentObjectId)) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(HosProjectMgmtBundle.message("kit.attachment.upload.failed", params.getCapabilityName()), 0));
                return null;
            }
            if (!SubmitCapabilityApplyHandler.checkObjectIdAvailable(attachmentObjectId, uid, params.getTeamId(), params.getAttachmentFilePath())) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(HosProjectMgmtBundle.message("kit.apply.attachment.verification.fail", new Object[0]), 0));
                return null;
            }
            return attachmentObjectId;
        }

        private void submitApplication(ApplyParams params, Pair<String, String> appProjectInfo, String attachmentObjectId, CefQueryCallback callback) {
            String uid = LoginAccount.getInstance().getUserId();
            ApplySubmitParams submitParams = new ApplySubmitParams(params.getCapabilityKey(), params.getApplyReason(), uid, params.getTeamId(), (String)appProjectInfo.second, (String)appProjectInfo.first, attachmentObjectId, params.getBundleName(), params.getServiceName(), params.getCapabilityName());
            CapabilitySubmitResult submitResult = this.submitCapabilityApply(submitParams);
            this.traceCapabilityApplyResult(submitParams, submitResult);
            if (submitResult.isSuccess()) {
                JSONObject result2 = new JSONObject();
                result2.put((Object)"success", (Object)true);
                result2.put((Object)"message", (Object)"Permission apply submitted successfully");
                callback.success(result2.toJSONString(new JSONWriter.Feature[0]));
            } else {
                callback.failure(-1, SignConfigCefHandler.filterMessage(HosProjectMgmtBundle.message("kit.apply.attachment.submission.fail", new Object[0]), 0));
            }
        }

        private void traceCapabilityApplyResult(ApplySubmitParams submitParams, CapabilitySubmitResult submitResult) {
            String projectId = "";
            String bundleName = "";
            if (Objects.nonNull(this.projectModel)) {
                projectId = ProjectUtil.getProjectId((String)this.projectModel.getProjectPath());
                bundleName = this.projectModel.getBundleName();
            }
            CapabilityApplyTraceData traceData = this.getCapabilityApplyTraceData(submitParams, submitResult);
            TraceUtils.trace((String)"CapabilityApply", (String)JSONObject.toJSONString((Object)traceData, (JSONWriter.Feature[])new JSONWriter.Feature[0]), (String)bundleName, (String)projectId);
        }

        @NotNull
        private CapabilityApplyTraceData getCapabilityApplyTraceData(ApplySubmitParams submitParams, CapabilitySubmitResult submitResult) {
            CapabilityApplyTraceData traceData = new CapabilityApplyTraceData();
            CapabilityInfo capabilityInfo = new CapabilityInfo();
            capabilityInfo.setCapabilityKey(submitParams.getCapabilityKey());
            capabilityInfo.setCapabilityName(submitParams.getCapabilityName());
            capabilityInfo.setServiceName(submitParams.getServiceName());
            traceData.setCapability(List.of(capabilityInfo));
            traceData.setApplyResult(submitResult.isSuccess() ? "success" : "failed");
            traceData.setFailedCause(submitResult.getErrorMessage());
            CapabilityApplyTraceData capabilityApplyTraceData = traceData;
            if (capabilityApplyTraceData == null) {
                SubmitCapabilityApplyHandler.$$$reportNull$$$0(2);
            }
            return capabilityApplyTraceData;
        }

        private static boolean checkObjectIdAvailable(String objectId, String uid, String teamId, String attachmentFilePath) {
            LOGGER.info("checkObjectIdAvailable begin");
            int maxRetryAttempts = 10;
            long checkIntervalMs = 2000L;
            String checkUrl = CommonUtil.getCloudRequestUrl("agc.app.async.check") + "?autoDelete=false";
            HashMap<String, String> header = new HashMap<String, String>();
            header.put("Content-Type", "application/json");
            header.put("uid", uid);
            header.put("teamId", teamId);
            header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
            JSONArray objectIds = new JSONArray();
            objectIds.add((Object)objectId);
            JSONObject downloadObjectParam = new JSONObject();
            downloadObjectParam.put((Object)"downloadFileName", (Object)new File(attachmentFilePath).getName());
            JSONObject reqBody = new JSONObject();
            reqBody.put((Object)"objectIds", (Object)objectIds);
            reqBody.put((Object)"downloadObjectParam", (Object)downloadObjectParam);
            try {
                CloseableHttpResponse checkResponse = RequestAdapter.getInstance().doPost(checkUrl, header, reqBody);
                if (checkResponse == null) {
                    LOGGER.warn("checkObjectIdAvailable: async/check response is null");
                    return false;
                }
                SERVICE.buildPostResponseContent(checkResponse, SignManager.getInstance().getProject(), checkUrl, header, reqBody);
            }
            catch (JSONException e) {
                LOGGER.warn("checkObjectIdAvailable: async/check parse error");
                return false;
            }
            for (int attempt = 1; attempt <= maxRetryAttempts; ++attempt) {
                try {
                    Thread.sleep(checkIntervalMs);
                }
                catch (InterruptedException e) {
                    return false;
                }
                String downloadUrl = SignConfigCefHandler.getDownloadUrl(objectId, teamId);
                if (StringUtils.isNotBlank((CharSequence)downloadUrl)) {
                    LOGGER.info("checkObjectIdAvailable success");
                    return true;
                }
                LOGGER.info("checkObjectIdAvailable");
            }
            LOGGER.warn("checkObjectIdAvailable failed");
            return false;
        }

        private CapabilitySubmitResult submitCapabilityApply(ApplySubmitParams params) {
            return this.doSubmitCapabilityApply(params);
        }

        private CapabilitySubmitResult doSubmitCapabilityApply(ApplySubmitParams params) {
            String url = this.buildSubmitUrl(params.getProjectId(), params.getAppId());
            Map<String, String> header = this.buildSubmitHeader(params.getUid(), params.getTeamId());
            JSONObject requestBody = this.buildSubmitRequestBody(params);
            return this.executeSubmitRequest(url, header, requestBody);
        }

        private String buildSubmitUrl(String projectId, String appId) {
            String url = CommonUtil.getCloudRequestUrl("agc.submit.capacity.apply");
            return url + "?projectId=" + projectId + "&appId=" + appId;
        }

        private Map<String, String> buildSubmitHeader(String uid, String teamId) {
            HashMap<String, String> header = new HashMap<String, String>();
            header.put("Content-Type", "application/json");
            header.put("uid", uid);
            header.put("teamId", teamId);
            header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
            return header;
        }

        private JSONObject buildSubmitRequestBody(ApplySubmitParams params) {
            JSONObject requestBody = new JSONObject();
            requestBody.put((Object)"serviceName", (Object)params.getServiceName());
            requestBody.put((Object)"productName", (Object)params.getBundleName());
            requestBody.put((Object)"enableApi", (Object)true);
            requestBody.put((Object)"serviceConfigValue", (Object)"");
            requestBody.put((Object)"reason", (Object)params.getApplyReason());
            requestBody.put((Object)"capabilityName", (Object)params.getCapabilityName());
            requestBody.put((Object)"reqSource", (Object)"IDE");
            if (StringUtils.isNotBlank((CharSequence)params.getAttachmentObjectId())) {
                requestBody.put((Object)"attachment", (Object)params.getAttachmentObjectId());
            }
            return requestBody;
        }

        /*
         * Enabled aggressive block sorting
         * Enabled unnecessary exception pruning
         * Enabled aggressive exception aggregation
         */
        private CapabilitySubmitResult executeSubmitRequest(String url, Map<String, String> header, JSONObject requestBody) {
            try (CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, requestBody);){
                if (response == null) {
                    CapabilitySubmitResult capabilitySubmitResult = CapabilitySubmitResult.failureResult("Response is null");
                    return capabilitySubmitResult;
                }
                String responseContent = SERVICE.buildPostResponseContent(response, this.projectModel.getProject(), url, header, requestBody);
                if (StringUtils.isBlank((CharSequence)responseContent)) {
                    CapabilitySubmitResult capabilitySubmitResult = CapabilitySubmitResult.failureResult("Response content is empty");
                    return capabilitySubmitResult;
                }
                JSONObject result2 = JSONObject.parseObject((String)responseContent);
                JSONObject ret = result2.getJSONObject("ret");
                if (ret != null && ret.getIntValue("code") == 0) {
                    CapabilitySubmitResult capabilitySubmitResult = CapabilitySubmitResult.successResult();
                    return capabilitySubmitResult;
                }
                String errorMsg = ret != null ? ret.getString("msg") : "Unknown error";
                CapabilitySubmitResult capabilitySubmitResult = CapabilitySubmitResult.failureResult(errorMsg);
                return capabilitySubmitResult;
            }
            catch (JSONException e) {
                LOGGER.warn("submitCapabilityApply parse error");
                return CapabilitySubmitResult.failureResult("Parse error: " + e.getMessage());
            }
            catch (IOException e) {
                LOGGER.warn("submitCapabilityApply io error");
                return CapabilitySubmitResult.failureResult("IO error: " + e.getMessage());
            }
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
                    objectArray3[0] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$SubmitCapabilityApplyHandler";
                    break;
                }
            }
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$SubmitCapabilityApplyHandler";
                    break;
                }
                case 2: {
                    objectArray = objectArray2;
                    objectArray2[1] = "getCapabilityApplyTraceData";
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
    }

    public static class HosHelpHandler
    implements CefQueryHandler {
        private JPanel rootPanel;

        public HosHelpHandler(JPanel rootPanel) {
            this.rootPanel = rootPanel;
        }

        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                HosHelpHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                HosHelpHandler.$$$reportNull$$$0(1);
            }
            LOGGER.info(String.format(Locale.ENGLISH, "help url: %s", data));
            callback.success("");
            JSONObject errorInfo = this.generateErrorInfo(data);
            if (errorInfo == null) {
                LOGGER.warn("failed to generate error info.");
                return;
            }
            String errorAction = errorInfo.getString("errorAction");
            if (HosAutoSigningService.HTTP_PROXY_SETTINGS.equals(errorAction)) {
                ApplicationManager.getApplication().invokeLater(() -> HttpConfigurable.editConfigurable((JComponent)this.rootPanel), ModalityState.stateForComponent((Component)this.rootPanel));
                return;
            }
            if (HosAutoSigningService.APP_ID_INVALID.equals(errorAction)) {
                BrowserUtil.browse((String)HosAutoSigningService.getAppIdInvalidHelpUrl());
                return;
            }
            if (this.haveResolveViewMoreHelp(errorAction, errorInfo)) {
                return;
            }
            if (this.handleAclPermissionHelp(errorAction)) {
                return;
            }
            String url = HosAutoSigningService.getHelpUrl(errorAction);
            if (StringUtil.isEmpty((String)url)) {
                return;
            }
            try {
                URL nodejsUrl = new URL(url);
                BrowserUtil.browse((URL)nodejsUrl);
            }
            catch (MalformedURLException e) {
                LOGGER.warn((Throwable)e);
            }
        }

        private JSONObject generateErrorInfo(String errorData) {
            JSONObject errorInfo = null;
            try {
                errorInfo = JSON.parseObject((String)errorData);
            }
            catch (JSONException exception) {
                LOGGER.warn("failed to parse error action");
                return null;
            }
            return errorInfo;
        }

        private boolean haveResolveViewMoreHelp(String errorAction, JSONObject errorInfo) {
            if (!HosAutoSigningService.SIGN_ERROR_ACTION_VIEW_MORE.equals(errorAction)) {
                return false;
            }
            int errorCode = errorInfo.getIntValue("errorCode");
            if (SignatureCodeInfo.CERTIFICATE_HAS_EXPIRED.getErrorCode() == errorCode) {
                BrowserUtil.browse((String)HelpUrlPathServiceImpl.getInstance().getDevelopUrl("signature.expired.help.url"));
            } else {
                BrowserUtil.browse((String)HosAutoSigningService.getAppIdInvalidHelpUrl());
            }
            return true;
        }

        private boolean handleAclPermissionHelp(String action) {
            String message = null;
            if (HosAutoSigningService.DUPLICATE_ACL_PERMISSION_ACTION.equals(action)) {
                message = PermissionUtil.assembleFaultyModulesDialogMessage(HosProjectMgmtBundle.message("auto.sign.duplicate.permission.dialog.text", new Object[0]), SignManager.getInstance().getDuplicatePermissionModules());
            }
            if (StringUtil.isEmpty(message)) {
                return false;
            }
            String dialogMsg = message;
            ApplicationManager.getApplication().invokeLater(() -> Messages.showErrorDialog((String)dialogMsg, (String)HosProjectMgmtBundle.message("auto.sign.permission.dialog.title", new Object[0])), ModalityState.stateForComponent((Component)this.rootPanel));
            return true;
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
            objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$HosHelpHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class CheckOpenCapabilitiesHandler
    implements CefQueryHandler {
        private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
        private final ProjectModel projectModel;

        public CheckOpenCapabilitiesHandler(ProjectModel projectModel) {
            this.projectModel = projectModel;
        }

        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                CheckOpenCapabilitiesHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                CheckOpenCapabilitiesHandler.$$$reportNull$$$0(1);
            }
            EXECUTOR.execute(() -> {
                JSONObject jsonObject;
                LOGGER.info("CheckAppExistHandler");
                try {
                    jsonObject = JSON.parseObject((String)data);
                }
                catch (JSONException e) {
                    callback.failure(-1, SignConfigCefHandler.filterMessage(HosProjectMgmtBundle.message("internal.unknown.error", new Object[0]), 0));
                    return;
                }
                if (jsonObject.isEmpty()) {
                    callback.failure(-1, SignConfigCefHandler.filterMessage(HosProjectMgmtBundle.message(SignatureCodeInfo.INTERNAL_ERR.getMessageKey(), new Object[0]), 0));
                    return;
                }
                String bundleName = jsonObject.getString("bundleName");
                try {
                    AutoSignPathUtil.validateBundleName((String)bundleName);
                }
                catch (SignException e) {
                    callback.failure(-1, SignConfigCefHandler.filterMessage(e.getErrorMessage(), 0));
                    return;
                }
                try {
                    this.queryWithBundleName(jsonObject, bundleName, callback);
                }
                catch (IOException e) {
                    LOGGER.warn("CheckAppExistHandler io error");
                }
            });
        }

        public void queryWithBundleName(JSONObject jsonObject, String bundleName, @NotNull CefQueryCallback callback) throws IOException {
            Project project;
            Map<String, String> userTeamList;
            if (callback == null) {
                CheckOpenCapabilitiesHandler.$$$reportNull$$$0(2);
            }
            if ((userTeamList = SERVICE.getUserTeamList(project = this.projectModel.getProject())).isEmpty()) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(SignatureCodeInfo.getErrorMessage(SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO.getMessageKey(), bundleName), SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO.getErrorCode()));
                return;
            }
            String teamId = SignConfigCefHandler.getTeamId(jsonObject, userTeamList, project);
            List<AppBriefInfo> appBriefInfoList = SERVICE.getAppBriefInfoList(project, teamId, bundleName);
            if (appBriefInfoList.isEmpty()) {
                this.handleAppInfoNotFound(teamId, bundleName, callback);
                return;
            }
            AppBriefInfo appBriefInfo = appBriefInfoList.get(0);
            if (appBriefInfo == null || appBriefInfo.getAppId() == null) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(SignatureCodeInfo.getErrorMessage(SignatureCodeInfo.APP_BUNDLE_NAME_NOT_EXIST.getMessageKey(), bundleName), SignatureCodeInfo.APP_BUNDLE_NAME_NOT_EXIST.getErrorCode()));
                return;
            }
            if (1 != appBriefInfo.getPureFlag()) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(SignatureCodeInfo.getErrorMessage(SignatureCodeInfo.APP_NOT_HARMONY_ERROR.getMessageKey(), bundleName), SignatureCodeInfo.APP_NOT_HARMONY_ERROR.getErrorCode()));
                return;
            }
            CapabilityService capabilityService = CapabilityUtil.getWhiteListCapabilities(CapabilityUtil.search(jsonObject, this.projectModel));
            capabilityService = CapabilityUtil.queryApprovalStatus(capabilityService, this.projectModel);
            List<CapabilityService.Service> noApprovalRequiredServices = CapabilityUtil.getFlatNoApprovalServices(capabilityService, false);
            List<CapabilityService.Service> requireApprovalServices = CapabilityUtil.getFlatRequireApprovalServices(capabilityService, false);
            HashMap<String, List<CapabilityService.Service>> resultMap = new HashMap<String, List<CapabilityService.Service>>();
            resultMap.put("noApprovalRequired", noApprovalRequiredServices);
            resultMap.put("requireApproval", requireApprovalServices);
            if ((noApprovalRequiredServices == null || noApprovalRequiredServices.isEmpty()) && (requireApprovalServices == null || requireApprovalServices.isEmpty())) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(HosProjectMgmtBundle.message(SignatureCodeInfo.SEARCH_CAPABILITIES_ERROR.getMessageKey(), new Object[0]), 0));
            }
            callback.success(JSON.toJSONString(resultMap));
        }

        private void handleAppInfoNotFound(String teamId, String bundleName, CefQueryCallback callback) {
            Optional<SignatureCodeInfo> signatureCodeInfoOptional = SigningConfigsUtil.getCheckBundleNameResultIfError(teamId, bundleName, SERVICE, this.projectModel);
            if (signatureCodeInfoOptional.isPresent()) {
                SignatureCodeInfo signatureCodeInfo = signatureCodeInfoOptional.get();
                callback.failure(-1, SignConfigCefHandler.filterMessage(SignatureCodeInfo.getErrorMessage(signatureCodeInfo.getMessageKey(), bundleName), signatureCodeInfo.getErrorCode()));
                return;
            }
            callback.failure(-1, SignConfigCefHandler.filterMessage(SignatureCodeInfo.getErrorMessage(SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO.getMessageKey(), bundleName), SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO.getErrorCode()));
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2;
            Object[] objectArray3 = new Object[3];
            switch (n) {
                default: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "data";
                    break;
                }
                case 1: 
                case 2: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "callback";
                    break;
                }
            }
            objectArray2[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$CheckOpenCapabilitiesHandler";
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[2] = "onQuery";
                    break;
                }
                case 2: {
                    objectArray = objectArray2;
                    objectArray2[2] = "queryWithBundleName";
                    break;
                }
            }
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class SignInHandler
    implements CefQueryHandler {
        private JPanel rootPanel;

        public SignInHandler(JPanel rootPanel) {
            this.rootPanel = rootPanel;
        }

        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                SignInHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                SignInHandler.$$$reportNull$$$0(1);
            }
            LOGGER.info("SignInHandler");
            HosAutoSigningService.signIn(callback, this.rootPanel);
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
            objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$SignInHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class CheckSignHandler
    implements CefQueryHandler {
        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                CheckSignHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                CheckSignHandler.$$$reportNull$$$0(1);
            }
            LOGGER.info("CheckSignHandler");
            callback.success(HosAutoSigningService.checkLogin());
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
            objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$CheckSignHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class HosLoadSignTeamsHandler
    implements CefQueryHandler {
        private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
        private static final String KEY_TEAM_NAME = "teamName";
        private static final String KEY_TEAM_ID = "teamId";

        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                HosLoadSignTeamsHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                HosLoadSignTeamsHandler.$$$reportNull$$$0(1);
            }
            EXECUTOR.execute(() -> {
                Project project = SignManager.getInstance().getProject();
                Map<String, String> teamMap = SERVICE.getUserTeamList(project);
                String lastSelectedTeamId = HosAutoSigningService.getLastSelectedTeamId(project);
                JSONArray teamArray = new JSONArray();
                this.addNotLastSelectedTeam(teamMap, lastSelectedTeamId, teamArray);
                this.handleLastSelectedTeam(teamMap, lastSelectedTeamId, teamArray);
                callback.success(teamArray.toJSONString(new JSONWriter.Feature[0]));
            });
        }

        private void addNotLastSelectedTeam(Map<String, String> teamMap, String lastTeamId, JSONArray teamArray) {
            for (String key : teamMap.keySet()) {
                JSONObject teamObject = new JSONObject();
                if (lastTeamId.equals(key)) continue;
                teamObject.put((Object)KEY_TEAM_NAME, (Object)teamMap.get(key));
                teamObject.put((Object)KEY_TEAM_ID, (Object)key);
                teamArray.add((Object)teamObject);
            }
        }

        private void handleLastSelectedTeam(Map<String, String> teamMap, String lastTeamId, JSONArray teamArray) {
            String lastSelectedTeamName = teamMap.get(lastTeamId);
            if (StringUtil.isEmpty((String)lastSelectedTeamName)) {
                return;
            }
            JSONObject teamObject = new JSONObject();
            teamObject.put((Object)KEY_TEAM_NAME, (Object)lastSelectedTeamName);
            teamObject.put((Object)KEY_TEAM_ID, (Object)lastTeamId);
            teamArray.addFirst((Object)teamObject);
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
            objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$HosLoadSignTeamsHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static class HosLoadSignConfigHandler
    implements CefQueryHandler {
        private static final int ERROR_CODE_WITHOUT_SIGN_EXCEPTION_AND_INVALID_PACKAGE_NAME = 2;
        private final Component rootPanel;
        private final HvigorProjectModelV2<?> projectModel;

        public HosLoadSignConfigHandler(Component rootPanel, HvigorProjectModelV2<?> projectModel) {
            this.rootPanel = rootPanel;
            this.projectModel = projectModel;
        }

        public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
            if (data == null) {
                HosLoadSignConfigHandler.$$$reportNull$$$0(0);
            }
            if (callback == null) {
                HosLoadSignConfigHandler.$$$reportNull$$$0(1);
            }
            LOGGER.info("HosLoadSignConfigHandler");
            EXECUTOR.execute(() -> {
                String signAgr = HosAutoSigningService.signUnrealUserAgreement(SignManager.getInstance().getProject(), ModalityState.stateForComponent((Component)this.rootPanel));
                if (StringUtils.isNotEmpty((CharSequence)signAgr)) {
                    SignConfigCefHandler.checkLoginAndFail(callback, 2, SignConfigCefHandler.filterMessage(signAgr, 0));
                    return;
                }
                String message = "";
                String code = SignatureCodeInfo.DEFAULT_SUCCESS.getCode();
                long beginTime = System.currentTimeMillis();
                try {
                    ResultInfo resultInfo = HosAutoSigningService.getHosLoadSignConfigData(data, null);
                    code = resultInfo.getCode();
                    int errorCode = resultInfo.getErrorCode();
                    if (resultInfo.isSuccess() && !resultInfo.getResultContent().isEmpty()) {
                        SignConfigCefHandler.checkLoginAndSuccess(callback, resultInfo.getResultContent());
                    } else {
                        SignConfigCefHandler.checkLoginAndFail(callback, 0 == errorCode ? 2 : errorCode, SignConfigCefHandler.filterMessage(resultInfo.getResultContent(), errorCode));
                        message = resultInfo.getResultContent();
                    }
                }
                catch (SignException exception) {
                    SignConfigCefHandler.checkLoginAndFail(callback, 1, exception.getErrorMessage());
                    message = exception.getErrorMessage();
                }
                finally {
                    SignManager.getInstance().setRepeatBundleName("");
                    SignManager.getInstance().setRepeatKey("");
                    SignTraceUtil.trace(data, code, message, System.currentTimeMillis() - beginTime, this.projectModel);
                }
            });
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
            objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SignConfigCefHandler$HosLoadSignConfigHandler";
            objectArray[2] = "onQuery";
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }
}

