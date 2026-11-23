/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class RefreshProfileAddressHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(RefreshProfileAddressHandler.class);
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-REFRESH_PROFILE_URL", (int)1);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private final ProjectModel projectModel;

    public RefreshProfileAddressHandler(ProjectModel projectModel) {
        this.projectModel = projectModel;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            RefreshProfileAddressHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            RefreshProfileAddressHandler.$$$reportNull$$$0(1);
        }
        EXECUTOR.execute(() -> {
            JSONObject jsonObject = JSON.parseObject((String)data);
            String teamId = jsonObject.getString("teamId");
            String appId = jsonObject.getString("appId");
            String provisionId = jsonObject.getString("provisionId");
            if (StringUtils.isEmpty((CharSequence)teamId) || StringUtils.isEmpty((CharSequence)appId) || StringUtils.isEmpty((CharSequence)provisionId)) {
                LOGGER.warn("missing required parameters");
                callback.failure(-1, "missing required parameters");
                return;
            }
            Optional<String> objectIdOpt = this.refreshProfileAddress(teamId, appId, provisionId, this.projectModel.getProject());
            if (objectIdOpt.isEmpty()) {
                callback.failure(-1, HosProjectMgmtBundle.message("re-sign.check.refresh.error", new Object[0]));
                return;
            }
            String objectId = objectIdOpt.get();
            JSONObject responseJson = new JSONObject();
            responseJson.put((Object)"objectId", (Object)objectId);
            callback.success(responseJson.toJSONString(new JSONWriter.Feature[0]));
        });
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private Optional<String> refreshProfileAddress(String teamId, String appId, String provisionId, Project project) {
        String encodeProvisionId = URLEncoder.encode(provisionId, StandardCharsets.UTF_8);
        String url = CommonUtil.getCloudRequestUrl("agc.profile.refresh") + "?provisionId=" + encodeProvisionId;
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("uid", LoginAccount.getInstance().getUserId());
        header.put("teamId", teamId);
        header.put("appId", appId);
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        JSONObject params = new JSONObject();
        try (CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, params);){
            String responseContent = SERVICE.buildPostResponseContent(response, project, url, header, params);
            if (StringUtils.isEmpty((CharSequence)responseContent)) {
                LOGGER.warn("responseContent is null");
                Optional<String> optional = Optional.empty();
                return optional;
            }
            JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
            if (jsonObject.isEmpty() || jsonObject.get("objectId") == null) {
                LOGGER.warn("jsonObject is empty");
                Optional<String> optional = Optional.empty();
                return optional;
            }
            Optional<String> optional = Optional.ofNullable(jsonObject.getString("objectId"));
            return optional;
        }
        catch (IOException exception) {
            LOGGER.warn("Error closing response", (Throwable)exception);
            return Optional.empty();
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/resignature/RefreshProfileAddressHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

