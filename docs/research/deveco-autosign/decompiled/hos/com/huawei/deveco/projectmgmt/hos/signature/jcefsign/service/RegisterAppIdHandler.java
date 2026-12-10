/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.ProjectManager
 *  com.intellij.openapi.util.text.Strings
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AddAppIdException;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AddAppIdTraceCode;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.NewAppIdErrorResponse;
import com.huawei.deveco.projectmgmt.hos.signature.sign.constants.CommonConstants;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.hos.utils.SignTraceUtil;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.ProjectManager;
import com.intellij.openapi.util.text.Strings;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class RegisterAppIdHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(RegisterAppIdHandler.class);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private static final int INSTALLATION_FREE_ATOMIC_SERVICE = 1;
    private static final String KEY_APP_ID = "appId";
    private static final String KEY_TEAM_ID = "teamId";
    private static final String KEY_NEW_APP_ID_INFO = "newAppIdInfo";
    private static final String KEY_PROJECT_ID = "projectId";
    private static final String KEY_PROJECT_NAME = "projectName";
    private static final String KEY_MAPPING = "mapping";
    private static final String KEY_APP_NAME = "appName";
    private static final String KEY_PACKAGE_NAME = "packageName";
    private static final String KEY_PARENT_TYPE = "parentType";
    private static final String KEY_INSTALLATION_FREE = "installationFree";
    private static final String ERROR_CODE_NEW_PROJECT_EXCEED_LIMIT = "203358571";
    private static final String ERROR_CODE_NEW_APP_INVALID_BUNDLE_NAME = "204144746";
    private static final String RESPONSE_KEY_RET = "ret";
    private static final String RESPONSE_KEY_MSG = "msg";
    private static final String ERROR_ACTION_VIEW_DETAILS = HosProjectMgmtBundle.message("auto.sign.duplicate.permission.link", new Object[0]);
    private static final int CREATE_ALLIANCE_PROJECT = 1;
    private static final int NOT_CREATE_DEV_PROJECT = 0;
    private static final int NOT_CREATE_TENANT_PROJECT = 0;
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-REGISTER_APP_ID", (int)1);
    private final ProjectModel projectModel;

    public RegisterAppIdHandler() {
        this(null);
    }

    public RegisterAppIdHandler(ProjectModel projectModel) {
        this.projectModel = projectModel;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            RegisterAppIdHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            RegisterAppIdHandler.$$$reportNull$$$0(1);
        }
        EXECUTOR.execute(() -> {
            int resultCode = 0;
            String resultMessage = "";
            boolean needNewProjectInAgc = false;
            try {
                JSONObject newAppIdParam;
                JSONObject jsonObject = this.parseParams(data);
                this.checkValidateStringEmpty(jsonObject, KEY_TEAM_ID);
                String teamId = jsonObject.getString(KEY_TEAM_ID);
                if (StringUtils.isBlank((CharSequence)teamId)) {
                    teamId = LoginAccount.getInstance().getUserId();
                }
                if ((newAppIdParam = jsonObject.getJSONObject(KEY_NEW_APP_ID_INFO)) == null) {
                    LOGGER.warn("new app id param is not complete");
                    this.throwInternalErrorException();
                }
                this.checkValidateStringEmpty(newAppIdParam, KEY_PROJECT_ID);
                String projectId = newAppIdParam.getString(KEY_PROJECT_ID);
                needNewProjectInAgc = projectId.isEmpty();
                if (needNewProjectInAgc) {
                    projectId = this.processNewProjectInAgc(newAppIdParam, teamId);
                }
                String appId = this.newAppInAgc(newAppIdParam, teamId, projectId);
                callback.success(appId);
            }
            catch (AddAppIdException exception) {
                resultCode = exception.getTraceCode();
                resultMessage = exception.getMessage();
                LOGGER.warn("add app id error: " + resultMessage);
                callback.failure(exception.getErrorCode(), JSON.toJSONString((Object)exception.getErrorResponse()));
            }
            finally {
                JSONObject createAppIdInfo = JSON.parseObject((String)data);
                createAppIdInfo.put((Object)"isNewProject", (Object)needNewProjectInAgc);
                SignTraceUtil.traceCreateAppId(resultCode, resultMessage, createAppIdInfo, this.projectModel);
            }
        });
    }

    private String processNewProjectInAgc(JSONObject newAppIdParam, String teamId) throws AddAppIdException {
        this.checkValidateStringEmpty(newAppIdParam, KEY_PROJECT_NAME);
        String projectName = newAppIdParam.getString(KEY_PROJECT_NAME);
        Optional<String> projectIdOptional = this.newProjectInAgc(projectName, teamId);
        this.checkValidateOptionalEmpty(projectIdOptional);
        return projectIdOptional.get();
    }

    private JSONObject parseParams(String params) throws AddAppIdException {
        JSONObject jsonObject = null;
        try {
            jsonObject = JSON.parseObject((String)params);
        }
        catch (JSONException exception) {
            LOGGER.warn("failed to parse params json.");
            this.throwInternalErrorException();
        }
        return jsonObject;
    }

    private void checkValidateStringEmpty(JSONObject jsonObject, String key) throws AddAppIdException {
        String value = jsonObject.getString(key);
        if (value == null) {
            LOGGER.warn(String.format(Locale.ENGLISH, "new app id param %s is missing", key));
            this.throwInternalErrorException();
        }
    }

    private void checkValidateOptionalEmpty(Optional<?> optional) throws AddAppIdException {
        if (optional.isEmpty()) {
            LOGGER.warn("register app id optional is empty");
            this.throwNetworkErrorException();
        }
    }

    private Optional<String> newProjectInAgc(String projectName, String teamId) throws AddAppIdException {
        String url = CommonUtil.getAgcUpsRequestUrl("new.agc.project");
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put(KEY_TEAM_ID, teamId);
        Map<String, Object> params = Map.of("uid", LoginAccount.getInstance().getUserId(), KEY_TEAM_ID, teamId, "name", projectName, "createAllianceProjectFlag", 1, "createDevProjectFlag", 0, "createTenantProjectFlag", 0);
        Optional<CloseableHttpResponse> responseResult = Optional.ofNullable(RequestAdapter.getInstance().doPost(url, header, params));
        if (responseResult.isEmpty()) {
            LOGGER.warn("responseResult is null, in newProjectInAgc");
            return Optional.empty();
        }
        String responseContent = SERVICE.buildGetResponseContent(responseResult.get(), ProjectManager.getInstance().getDefaultProject(), url, header);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.warn("responseContent is null, in newProjectInAgc");
            return Optional.empty();
        }
        if (responseContent.contains(ERROR_CODE_NEW_PROJECT_EXCEED_LIMIT)) {
            LOGGER.warn("The number of projects created per day exceeds the limit.");
            String message = HosProjectMgmtBundle.message("add.app.id.project.exceed.limit", new Object[0]);
            throw new AddAppIdException(message, -1, AddAppIdTraceCode.ADD_APP_ID_PROJECT_EXCEED_LIMIT.getCode(), new NewAppIdErrorResponse(message, new Object[0]));
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        JSONObject mappingObject = jsonObject.getJSONObject(KEY_MAPPING);
        if (jsonObject.isEmpty() || mappingObject == null) {
            LOGGER.warn("failed to get mapping object");
            return Optional.empty();
        }
        String projectId = mappingObject.getString(KEY_PROJECT_ID);
        if (projectId == null) {
            LOGGER.warn("failed to get latest project id");
            return Optional.empty();
        }
        return Optional.of(projectId);
    }

    private String newAppInAgc(JSONObject jsonObject, String teamId, String projectId) throws AddAppIdException {
        String responseContent;
        String url = CommonUtil.getAgcUpsRequestUrl("new.agc.app");
        NewAppParam newAppParam = this.generateNewAppParam(jsonObject);
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put(KEY_TEAM_ID, teamId);
        Map<String, Object> params = Map.of(KEY_TEAM_ID, teamId, KEY_PROJECT_ID, projectId, KEY_APP_NAME, newAppParam.appName, KEY_PACKAGE_NAME, newAppParam.isApp ? newAppParam.packageName : "", KEY_PARENT_TYPE, newAppParam.parentType, KEY_INSTALLATION_FREE, newAppParam.installationFree);
        Optional<CloseableHttpResponse> responseResult = Optional.ofNullable(RequestAdapter.getInstance().doPost(url, header, params));
        if (responseResult.isEmpty()) {
            LOGGER.warn("responseResult is null, in newAppInAgc");
            this.throwNetworkErrorException();
        }
        if (StringUtils.isEmpty((CharSequence)(responseContent = SERVICE.buildGetResponseContent(responseResult.get(), ProjectManager.getInstance().getDefaultProject(), url, header)))) {
            LOGGER.warn("responseContent is null, in newAppInAgc");
            this.throwNetworkErrorException();
        }
        JSONObject responseObject = CommonUtil.parseProcess(responseContent);
        String appId = responseObject.getString(KEY_APP_ID);
        if (responseObject.isEmpty() || Strings.isEmpty((String)appId)) {
            LOGGER.warn("appId is empty, in newAppInAgc");
            this.handleNewAppError(responseContent, responseObject);
        }
        return appId;
    }

    private NewAppParam generateNewAppParam(JSONObject jsonObject) throws AddAppIdException {
        String appName = jsonObject.getString(KEY_APP_NAME);
        Integer parentType = jsonObject.getInteger(KEY_PARENT_TYPE);
        Integer installationFree = jsonObject.getInteger(KEY_INSTALLATION_FREE);
        if (appName == null || parentType == null || installationFree == null) {
            LOGGER.warn("new app in agc param is missing");
            this.throwInternalErrorException();
        }
        boolean isApp = installationFree != 1;
        String packageName = jsonObject.getString(KEY_PACKAGE_NAME);
        if (isApp && Strings.isEmpty((String)packageName)) {
            LOGGER.warn("packageName param is missing");
            this.throwInternalErrorException();
        }
        NewAppParam newAppParam = null;
        try {
            newAppParam = (NewAppParam)JSON.parseObject((String)jsonObject.toJSONString(new JSONWriter.Feature[0]), NewAppParam.class);
        }
        catch (JSONException e) {
            LOGGER.warn("failed to parse new app param.");
            this.throwInternalErrorException();
        }
        newAppParam.isApp = isApp;
        return newAppParam;
    }

    private void handleNewAppError(String responseContent, JSONObject responseObject) throws AddAppIdException {
        if (responseContent.contains(ERROR_CODE_NEW_APP_INVALID_BUNDLE_NAME)) {
            LOGGER.warn("The application package name contains reserved characters.");
            String message = HosProjectMgmtBundle.message("add.app.id.invalid.bundle.name", new Object[0]);
            int errorCode = AddAppIdTraceCode.ADD_APP_ID_SENSITIVE_BUNDLE_NAME.getCode();
            throw new AddAppIdException(message, errorCode, errorCode, new NewAppIdErrorResponse(message, ERROR_ACTION_VIEW_DETAILS));
        }
        JSONObject retObject = responseObject.getJSONObject(RESPONSE_KEY_RET);
        if (retObject != null && !Strings.isEmpty((String)retObject.getString(RESPONSE_KEY_MSG))) {
            String msg = retObject.getString(RESPONSE_KEY_MSG);
            LOGGER.warn("unknown error when new app");
            throw new AddAppIdException(msg, -1, AddAppIdTraceCode.ADD_APP_ID_UNKNOWN_ERROR.getCode(), new NewAppIdErrorResponse(msg, CommonConstants.ACTION_TRY_AGAIN));
        }
        this.throwNetworkErrorException();
    }

    private void throwInternalErrorException() throws AddAppIdException {
        String message = HosProjectMgmtBundle.message("add.app.id.failed.internal.error", new Object[0]);
        throw new AddAppIdException(message, -1, AddAppIdTraceCode.ADD_APP_ID_INTERNAL_ERROR.getCode(), new NewAppIdErrorResponse(message, CommonConstants.ACTION_TRY_AGAIN));
    }

    private void throwNetworkErrorException() throws AddAppIdException {
        String message = HosProjectMgmtBundle.message("add.app.id.failed.network.error", new Object[0]);
        throw new AddAppIdException(message, -1, AddAppIdTraceCode.ADD_APP_ID_NETWORK_ERROR.getCode(), new NewAppIdErrorResponse(message, CommonConstants.ACTION_PROXY_SETTINGS, CommonConstants.ACTION_TRY_AGAIN));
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/RegisterAppIdHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    private static class NewAppParam {
        private String appName;
        private String packageName;
        private int parentType;
        private int installationFree;
        private boolean isApp;

        private NewAppParam() {
        }

        public String getAppName() {
            return this.appName;
        }

        public void setAppName(String appName) {
            this.appName = appName;
        }

        public int getParentType() {
            return this.parentType;
        }

        public void setParentType(int parentType) {
            this.parentType = parentType;
        }

        public String getPackageName() {
            return this.packageName;
        }

        public void setPackageName(String packageName) {
            this.packageName = packageName;
        }

        public int getInstallationFree() {
            return this.installationFree;
        }

        public void setInstallationFree(int installationFree) {
            this.installationFree = installationFree;
        }

        public boolean isApp() {
            return this.isApp;
        }

        public void setApp(boolean app) {
            this.isApp = app;
        }
    }
}

