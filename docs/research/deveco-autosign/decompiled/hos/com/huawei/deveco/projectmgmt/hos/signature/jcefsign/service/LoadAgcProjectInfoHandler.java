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
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.ProjectManager
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.StatusLine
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
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.regex.Pattern;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.StatusLine;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class LoadAgcProjectInfoHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(LoadAgcProjectInfoHandler.class);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private static final String KEY_PROJECT_LISTS = "projectList";
    private static final String QUERY_START_PAGE = "1";
    private static final String QUERY_PAGE_SIZE = "100";
    private static final String DEFAULT_QUERY_FLAG = "0";
    private static final String NO_VERIFIED_USER_MSG_IN_RESPONSE = "The user status is invalid";
    private static final String INSUFFICIENT_USER_PERMISSION_MSG_IN_RESPONSE = "The user permission is insufficient";
    private static final int NOT_VERIFIED_USER_CODE = 4031;
    private static final int INSUFFICIENT_USER_PERMISSION_CODE = 4032;
    private static final Pattern TEAM_ID_PATTERN = Pattern.compile("^\\d{1,20}$");
    private static final String ACTION_IDENTITY_VERIFICATION = HosProjectMgmtBundle.message("add.app.id.button.verify.identity", new Object[0]);
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-NEW_APP_ID_LOAD_AGC_PROJECTS", (int)1);
    private final ProjectModel projectModel;

    public LoadAgcProjectInfoHandler() {
        this(null);
    }

    public LoadAgcProjectInfoHandler(ProjectModel projectModel) {
        this.projectModel = projectModel;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            LoadAgcProjectInfoHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            LoadAgcProjectInfoHandler.$$$reportNull$$$0(1);
        }
        EXECUTOR.execute(() -> {
            String resultMessage = "";
            int traceCode = 0;
            try {
                String teamId;
                AtomicInteger resultCode = new AtomicInteger();
                String string = teamId = data.isEmpty() ? LoginAccount.getInstance().getUserId() : data;
                if (!LoadAgcProjectInfoHandler.isValidTeamId(teamId)) {
                    LOGGER.warn("invalid teamId format");
                    String errorMessage = HosProjectMgmtBundle.message("load.agc.project.list.failed", new Object[0]);
                    throw new AddAppIdException(errorMessage, -1, AddAppIdTraceCode.LOAD_AGC_PROJECT_INTERNAL_ERROR.getCode(), new NewAppIdErrorResponse(errorMessage, CommonConstants.ACTION_TRY_AGAIN));
                }
                Optional<List<AgcProjectInfo>> agcProjectsOptional = this.fetchAgcProjectsInfo(teamId, resultCode);
                if (agcProjectsOptional.isPresent()) {
                    callback.success(JSON.toJSONString(agcProjectsOptional.get()));
                    return;
                }
                if (resultCode.get() == -1) {
                    String message = HosProjectMgmtBundle.message("load.agc.project.list.failed", new Object[0]);
                    throw new AddAppIdException(message, -1, AddAppIdTraceCode.LOAD_AGC_PROJECT_NETWORK_ERROR.getCode(), new NewAppIdErrorResponse(message, CommonConstants.ACTION_PROXY_SETTINGS, CommonConstants.ACTION_TRY_AGAIN));
                }
                if (resultCode.get() == 4031) {
                    String message = HosProjectMgmtBundle.message("load.agc.project.failed.user.verification", new Object[0]);
                    throw new AddAppIdException(message, 4031, AddAppIdTraceCode.LOAD_AGC_PROJECT_USER_PERMISSION.getCode(), new NewAppIdErrorResponse(message, ACTION_IDENTITY_VERIFICATION));
                }
                if (resultCode.get() == 4032) {
                    String message = HosProjectMgmtBundle.message("auto.sign.permissions.validate.error", new Object[0]);
                    throw new AddAppIdException(message, -1, AddAppIdTraceCode.LOAD_AGC_PROJECT_USER_PERMISSION.getCode(), new NewAppIdErrorResponse(message, new Object[0]));
                }
            }
            catch (AddAppIdException e) {
                traceCode = e.getTraceCode();
                resultMessage = e.getMessage();
                callback.failure(e.getErrorCode(), JSON.toJSONString((Object)e.getErrorResponse()));
            }
            finally {
                SignTraceUtil.traceCreateAppId(traceCode, resultMessage, null, this.projectModel);
            }
        });
    }

    private Optional<List<AgcProjectInfo>> fetchAgcProjectsInfo(String teamId, AtomicInteger resultCode) {
        String responseContent = this.getResponseContent(resultCode, teamId);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            return Optional.empty();
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty() || jsonObject.get(KEY_PROJECT_LISTS) == null) {
            resultCode.set(-1);
            LOGGER.warn("failed to parse fetchAgcProjectsInfo response");
            return Optional.empty();
        }
        JSONArray projectList = jsonObject.getJSONArray(KEY_PROJECT_LISTS);
        List projectInfos = null;
        try {
            projectInfos = JSON.parseArray((String)projectList.toJSONString(new JSONWriter.Feature[0]), AgcProjectInfo.class);
        }
        catch (JSONException exception) {
            resultCode.set(-1);
            LOGGER.warn("failed to parse projectLists in response");
            return Optional.empty();
        }
        return Optional.of(projectInfos);
    }

    private String getResponseContent(AtomicInteger resultCode, String teamId) {
        String url = CommonUtil.getCloudRequestUrl("agc.query.projects");
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("teamId", teamId);
        Map<String, String> params = Map.of("uid", LoginAccount.getInstance().getUserId(), "teamId", teamId, "queryFlag", DEFAULT_QUERY_FLAG, "fromPage", QUERY_START_PAGE, "pageSize", QUERY_PAGE_SIZE);
        Optional<CloseableHttpResponse> responseResult = Optional.ofNullable(RequestAdapter.getInstance().doGet(url, header, params));
        if (responseResult.isEmpty()) {
            LOGGER.warn("responseResult is null");
            resultCode.set(-1);
            return "";
        }
        StatusLine statusLine = responseResult.get().getStatusLine();
        if (403 == statusLine.getStatusCode()) {
            LOGGER.warn("user is not verified");
            this.handleForbiddenError(statusLine, resultCode);
            return "";
        }
        String responseContent = SERVICE.buildGetResponseContent(responseResult.get(), ProjectManager.getInstance().getDefaultProject(), url, header);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.warn("responseContent is null");
            resultCode.set(-1);
            return "";
        }
        return responseContent;
    }

    private void handleForbiddenError(StatusLine statusLine, AtomicInteger resultCode) {
        String reasonPhrase = statusLine.getReasonPhrase();
        if (reasonPhrase == null) {
            resultCode.set(4032);
            return;
        }
        if (reasonPhrase.contains(NO_VERIFIED_USER_MSG_IN_RESPONSE)) {
            resultCode.set(4031);
        } else if (reasonPhrase.contains(INSUFFICIENT_USER_PERMISSION_MSG_IN_RESPONSE)) {
            resultCode.set(4032);
        } else {
            resultCode.set(4032);
        }
    }

    private static boolean isValidTeamId(String teamId) {
        return teamId != null && TEAM_ID_PATTERN.matcher(teamId).matches();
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/LoadAgcProjectInfoHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    private static class AgcProjectInfo {
        private String projectId;
        private String name;

        private AgcProjectInfo() {
        }

        public String getProjectId() {
            return this.projectId;
        }

        public void setProjectId(String projectId) {
            this.projectId = projectId;
        }

        public String getName() {
            return this.name;
        }

        public void setName(String name) {
            this.name = name;
        }
    }
}

