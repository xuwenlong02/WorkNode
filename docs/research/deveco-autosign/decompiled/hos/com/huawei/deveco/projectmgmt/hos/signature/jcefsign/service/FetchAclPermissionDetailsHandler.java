/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosAbility
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosModuleModel
 *  com.huawei.deveco.projectmodel.ohos.model.sign.PermissionConfig
 *  com.intellij.DynamicBundle
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.concurrency.AppExecutorUtil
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
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignConfigCefHandler;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AutoSignParam;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.DisplayAclDetail;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.RemoteAclDetail;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.RemoteAclScene;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.util.StringJsonParserUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.AppBriefInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.SigningConfigsUtil;
import com.huawei.deveco.projectmgmt.hos.signature.util.PermissionUtil;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosAbility;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosModuleModel;
import com.huawei.deveco.projectmodel.ohos.model.sign.PermissionConfig;
import com.intellij.DynamicBundle;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.stream.Collectors;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class FetchAclPermissionDetailsHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(FetchAclPermissionDetailsHandler.class);
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-ACL_PERMISSION_MANAGEMENT", (int)1);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private static final int ENABLED_ACL_PERMISSION = 1;
    private final ProjectModel projectModel;

    public FetchAclPermissionDetailsHandler(ProjectModel projectModel) {
        this.projectModel = projectModel;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            FetchAclPermissionDetailsHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            FetchAclPermissionDetailsHandler.$$$reportNull$$$0(1);
        }
        EXECUTOR.execute(() -> {
            JSONObject jsonObject = null;
            try {
                jsonObject = JSON.parseObject((String)data);
            }
            catch (JSONException exception) {
                LOGGER.warn("failed to get appInfo: invalid data");
                this.failureWithInternalError(callback);
                return;
            }
            ResultInfo resultInfo = new ResultInfo();
            Optional<String> currentTeamId = FetchAclPermissionDetailsHandler.getCurrentTeamId(jsonObject, this.projectModel.getProject());
            if (currentTeamId.isEmpty()) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(SignatureCodeInfo.getErrorMessage(SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO.getMessageKey(), new Object[0]), SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO.getErrorCode()));
                return;
            }
            String teamId = currentTeamId.get();
            Optional<Map<String, String>> appInfoIfExists = this.tryToGetAppId(jsonObject.getString("bundleName"), resultInfo, teamId, callback);
            if (appInfoIfExists.isEmpty()) {
                return;
            }
            String appId = appInfoIfExists.get().get("appId");
            String projectId = appInfoIfExists.get().get("projectId");
            JSONObject result2 = new JSONObject();
            List<RemoteAclDetail> permissionList = this.fetchRemoteAclInfos(appId, callback);
            if (permissionList.isEmpty()) {
                return;
            }
            List<DisplayAclDetail> neededPermission = this.generateAclInfosToDisplay(teamId, appId, permissionList, resultInfo, result2);
            if (!resultInfo.isSuccess()) {
                callback.failure(-1, SignConfigCefHandler.filterMessage(resultInfo.getResultContent(), resultInfo.getErrorCode()));
                return;
            }
            List<RemoteAclScene> remoteAclScenes = this.fetchAclSceneInfos(appId, projectId, callback);
            this.addSceneToPermissionList(remoteAclScenes, permissionList, neededPermission);
            result2.put((Object)"appId", (Object)appId);
            result2.put((Object)"localPermissions", neededPermission);
            result2.put((Object)"aclCloudInfos", permissionList);
            callback.success(JSONObject.toJSONString((Object)result2, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
        });
    }

    private Optional<Map<String, String>> tryToGetAppId(String bundleName, ResultInfo resultInfo, String teamId, CefQueryCallback callback) {
        SigningConfigsUtil.checkIsPackageNameValid(resultInfo, teamId, bundleName, this.projectModel.getProject(), SERVICE);
        if (!resultInfo.getResultContent().isEmpty()) {
            callback.failure(-1, SignConfigCefHandler.filterMessage(resultInfo.getResultContent(), resultInfo.getErrorCode()));
            return Optional.empty();
        }
        Optional<Map<String, String>> appInfoIfExists = this.getAppInfoIfExists(teamId, bundleName);
        if (appInfoIfExists.isEmpty()) {
            this.failureWithInternalError(callback);
            return Optional.empty();
        }
        return appInfoIfExists;
    }

    private List<RemoteAclDetail> fetchRemoteAclInfos(String appId, CefQueryCallback callback) {
        Optional<String> fetchResult = this.fetchAgcAclPermissionDetails(appId, this.projectModel.getProject());
        if (fetchResult.isEmpty()) {
            this.failureWithFetchAclPermissionError(callback);
            return Collections.emptyList();
        }
        return JSONArray.parseArray((String)fetchResult.get(), RemoteAclDetail.class);
    }

    private void failureWithInternalError(CefQueryCallback callback) {
        callback.failure(-1, SignConfigCefHandler.filterMessage(SignatureCodeInfo.getErrorMessage(SignatureCodeInfo.INTERNAL_ERR.getMessageKey(), new Object[0]), SignatureCodeInfo.INTERNAL_ERR.getErrorCode()));
    }

    private void failureWithFetchAclPermissionError(CefQueryCallback callback) {
        callback.failure(-1, SignConfigCefHandler.filterMessage(SignatureCodeInfo.getErrorMessage(SignatureCodeInfo.FETCH_ACL_PERMISSIONS_ERROR.getMessageKey(), new Object[0]), SignatureCodeInfo.FETCH_ACL_PERMISSIONS_ERROR.getErrorCode()));
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private Optional<String> fetchAgcAclPermissionDetails(String appId, Project project) {
        String url = CommonUtil.getCloudRequestUrl("agc.load.acl.permission.list");
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        JSONObject params = new JSONObject();
        params.put((Object)"start", (Object)1);
        params.put((Object)"pageSize", (Object)1000);
        params.put((Object)"scene", (Object)"acl");
        params.put((Object)"lang", (Object)this.getAclInfoLang());
        params.put((Object)"appId", (Object)appId);
        params.put((Object)"status", (Object)1);
        try (CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, params);){
            String responseContent = SERVICE.buildPostResponseContent(response, project, url, header, params);
            if (StringUtils.isEmpty((CharSequence)responseContent)) {
                LOGGER.warn("check package name valid responseContent is null");
                Optional<String> optional = Optional.empty();
                return optional;
            }
            JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
            if (jsonObject.isEmpty() || jsonObject.getJSONArray("permissionList") == null) {
                LOGGER.warn("failed to get result in check package name response");
                Optional<String> optional = Optional.empty();
                return optional;
            }
            Optional<String> optional = Optional.of(jsonObject.getJSONArray("permissionList").toJSONString(new JSONWriter.Feature[0]));
            return optional;
        }
        catch (IOException exception) {
            LOGGER.warn("Error closing response", (Throwable)exception);
            return Optional.empty();
        }
    }

    private Optional<Map<String, String>> getAppInfoIfExists(String teamId, String bundleName) {
        List<AppBriefInfo> appBriefInfoList = SERVICE.getAppBriefInfoList(this.projectModel.getProject(), teamId, bundleName);
        if (appBriefInfoList.isEmpty()) {
            return Optional.empty();
        }
        AppBriefInfo first = appBriefInfoList.getFirst();
        if (first == null) {
            return Optional.empty();
        }
        HashMap<String, String> appInfo = new HashMap<String, String>();
        appInfo.put("appId", first.getAppId());
        appInfo.put("projectId", first.getProjectId());
        return Optional.of(appInfo);
    }

    public static Optional<String> getCurrentTeamId(JSONObject userInfo, Project project) {
        String teamId = userInfo.getString("teamId");
        if (!StringUtil.isEmpty((String)teamId)) {
            return Optional.of(teamId);
        }
        Map<String, String> userTeamList = SERVICE.getUserTeamList(project);
        if (userTeamList.isEmpty()) {
            return Optional.empty();
        }
        teamId = SignConfigCefHandler.getTeamId(userInfo, userTeamList, project);
        return Optional.of(teamId);
    }

    private List<DisplayAclDetail> generateAclInfosToDisplay(String teamId, String appId, List<RemoteAclDetail> permissions, ResultInfo resultInfo, JSONObject result2) {
        ArrayList<DisplayAclDetail> neededPermission = new ArrayList<DisplayAclDetail>();
        String appliedUrl = CommonUtil.getCloudRequestUrl("user.permission");
        String applyingUrl = CommonUtil.getCloudRequestUrl("user.permission.apply");
        AutoSignParam.getInstance().setAppId(appId);
        AutoSignParam.getInstance().setTeamId(teamId);
        Optional<Set<String>> applyingAclPermission = PermissionUtil.checkAclPermissionWithCapability(resultInfo, applyingUrl);
        Optional<Set<String>> appliedAclPermission = PermissionUtil.checkAclPermissionWithCapability(resultInfo, appliedUrl);
        if (applyingAclPermission.isEmpty() || appliedAclPermission.isEmpty()) {
            return neededPermission;
        }
        result2.put((Object)"hasApplyingAclPermission", (Object)(!applyingAclPermission.get().isEmpty() ? 1 : 0));
        Map<String, RemoteAclDetail> permissionMap = permissions.stream().map(permission -> {
            List<RemoteAclDetail.AclCloudInfo> cloudInfos = permission.getPermissionLanguages();
            if (cloudInfos == null || cloudInfos.isEmpty()) {
                return permission;
            }
            RemoteAclDetail.AclCloudInfo first = cloudInfos.getFirst();
            if (((Set)applyingAclPermission.get()).contains(permission.getPermissionName())) {
                first.setApplying(true);
            } else if (((Set)appliedAclPermission.get()).contains(permission.getPermissionName())) {
                first.setApplied(true);
            }
            return permission;
        }).collect(Collectors.toMap(RemoteAclDetail::getPermissionName, detail -> detail));
        this.generatePermissions(neededPermission, permissionMap);
        return neededPermission;
    }

    private void generatePermissions(List<DisplayAclDetail> permissions, Map<String, RemoteAclDetail> permissionMap) {
        List<OhosModuleModel> moduleModelList = this.projectModel.getModuleModelList().stream().filter(moduleModel -> moduleModel instanceof OhosModuleModel).map(moduleModel -> (OhosModuleModel)moduleModel).toList();
        for (OhosModuleModel ohosModuleModel : moduleModelList) {
            List permissionConfigs = ohosModuleModel.getPermissionConfigs();
            Map<String, String> stringResourceMap = StringJsonParserUtil.parseStringJson(ohosModuleModel.getModulePath());
            Set<String> allAbilities = this.gatherAbilityNames(ohosModuleModel);
            for (PermissionConfig config : permissionConfigs) {
                DisplayAclDetail.LocalAclConfig localAclConfig = this.generateLocalAclConfig(ohosModuleModel.getModuleName(), allAbilities, config, stringResourceMap);
                this.handlePermissionConfig(localAclConfig, config, permissionMap, permissions);
            }
        }
    }

    private void handlePermissionConfig(DisplayAclDetail.LocalAclConfig localAclConfig, PermissionConfig config, Map<String, RemoteAclDetail> permissionMap, List<DisplayAclDetail> permissions) {
        RemoteAclDetail remoteAclDetail = permissionMap.get(config.getPermissionName());
        boolean isAcl = remoteAclDetail != null;
        Optional<DisplayAclDetail> existPermissionConfig = permissions.stream().filter(permission -> permission.getPermissionName().equals(config.getPermissionName())).findFirst();
        if (existPermissionConfig.isEmpty()) {
            this.addToPermissionList(localAclConfig, config.getPermissionName(), isAcl, remoteAclDetail, permissions);
        } else {
            this.updateLocalConfigs(existPermissionConfig.get(), localAclConfig);
        }
    }

    private DisplayAclDetail.LocalAclConfig generateLocalAclConfig(String moduleName, Set<String> allAbilities, PermissionConfig config, Map<String, String> stringResourceMap) {
        DisplayAclDetail.LocalAclConfig localAclConfig = new DisplayAclDetail.LocalAclConfig();
        localAclConfig.setModuleName(moduleName);
        localAclConfig.setWhen(config.getWhen());
        String reasonValue = this.getReasonValueFromMap(stringResourceMap, config.getReasonKey());
        localAclConfig.setReason(new DisplayAclDetail.AclPermissionReason(config.getReasonKey(), reasonValue, reasonValue != null));
        localAclConfig.setAbilities(this.transferToDisplayAbilities(allAbilities, config));
        return localAclConfig;
    }

    private void addToPermissionList(DisplayAclDetail.LocalAclConfig localAclConfig, String permissionName, boolean isAcl, RemoteAclDetail remoteAclDetail, List<DisplayAclDetail> neededPermission) {
        ArrayList<DisplayAclDetail.LocalAclConfig> locals = new ArrayList<DisplayAclDetail.LocalAclConfig>();
        locals.add(localAclConfig);
        DisplayAclDetail displayAclDetail = new DisplayAclDetail(permissionName, isAcl ? remoteAclDetail.getGrantType() : "", locals, isAcl ? this.getCloudInfo(remoteAclDetail) : new RemoteAclDetail.AclCloudInfo(), isAcl);
        neededPermission.add(displayAclDetail);
    }

    private void updateLocalConfigs(DisplayAclDetail existPermissionConfig, DisplayAclDetail.LocalAclConfig localAclConfig) {
        List<DisplayAclDetail.LocalAclConfig> localConfigs = existPermissionConfig.getLocalConfigs();
        localConfigs.add(localAclConfig);
        existPermissionConfig.setLocalConfigs(localConfigs);
    }

    private RemoteAclDetail.AclCloudInfo getCloudInfo(RemoteAclDetail remoteAclDetail) {
        List<RemoteAclDetail.AclCloudInfo> list = remoteAclDetail.getPermissionLanguages().stream().filter(lang -> lang.getLanguage().equals(this.getAclInfoLang())).toList();
        return list.isEmpty() ? new RemoteAclDetail.AclCloudInfo() : list.getFirst();
    }

    private Set<String> gatherAbilityNames(OhosModuleModel ohosModuleModel) {
        Set<String> abilities = ohosModuleModel.getAbilityList().stream().map(OhosAbility::getName).collect(Collectors.toSet());
        abilities.addAll(ohosModuleModel.getExtensionAbilityList().stream().map(OhosAbility::getName).collect(Collectors.toSet()));
        return abilities;
    }

    private List<DisplayAclDetail.AclPermissionAbility> transferToDisplayAbilities(Set<String> allAbilities, PermissionConfig config) {
        if (config.getAbilities() == null) {
            return Collections.emptyList();
        }
        return config.getAbilities().stream().map(abilityName -> new DisplayAclDetail.AclPermissionAbility((String)abilityName, this.checkAbilityValidity((String)abilityName, allAbilities))).toList();
    }

    private boolean checkAbilityValidity(String abilityName, Set<String> allAbilities) {
        return allAbilities.contains(abilityName);
    }

    private String getReasonValueFromMap(Map<String, String> stringResourceMap, String reasonKey) {
        if (StringUtil.isEmpty((String)reasonKey)) {
            LOGGER.warn("ReasonKey is blank.");
            return null;
        }
        if (!reasonKey.startsWith("$string:")) {
            LOGGER.warn("ReasonKey is invalid.");
            return null;
        }
        String actualKey = reasonKey.substring("$string:".length());
        if (!stringResourceMap.containsKey(actualKey)) {
            LOGGER.warn(String.format(Locale.ROOT, "ReasonKey '%s' not found in stringResourceMap", actualKey));
            return null;
        }
        String value = stringResourceMap.get(actualKey);
        if (value.isEmpty()) {
            LOGGER.warn(String.format(Locale.ROOT, "ReasonKey '%s' found in stringResourceMap but value is empty", actualKey));
        }
        return value;
    }

    private void addSceneToPermissionList(List<RemoteAclScene> remoteAclScenes, List<RemoteAclDetail> permissionList, List<DisplayAclDetail> neededPermission) {
        Map<String, List> sceneMap = remoteAclScenes.stream().filter(scene -> scene.getPermissionName() != null && scene.getScenarioList() != null).collect(Collectors.toMap(RemoteAclScene::getPermissionName, RemoteAclScene::getScenarioList));
        permissionList.forEach(detail -> {
            List scenarioList = (List)sceneMap.get(detail.getPermissionName());
            if (scenarioList != null) {
                detail.setScenarioList(scenarioList);
            }
        });
        neededPermission.forEach(detail -> {
            List scenarioList = (List)sceneMap.get(detail.getPermissionName());
            if (scenarioList != null) {
                detail.setScenarioList(scenarioList);
            }
        });
    }

    private List<RemoteAclScene> fetchAclSceneInfos(String appId, String projectId, CefQueryCallback callback) {
        Optional<String> fetchResult = this.fetchAgcAclPermissionSceneDetails(appId, projectId, this.projectModel.getProject());
        if (fetchResult.isEmpty()) {
            return Collections.emptyList();
        }
        return JSONArray.parseArray((String)fetchResult.get(), RemoteAclScene.class);
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private Optional<String> fetchAgcAclPermissionSceneDetails(String appId, String projectId, Project project) {
        String url = CommonUtil.getCloudRequestUrl("agc.get.profile.scenes");
        String fullUrl = url + "?serviceType=Common&name=aclScenes.auto.approval.config&lang=" + this.getAclSceneLang();
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("appId", appId);
        header.put("productId", projectId);
        try (CloseableHttpResponse response = RequestAdapter.getInstance().doGet(fullUrl, header, new HashMap<String, String>());){
            String responseContent = SERVICE.buildGetResponseContent(response, project, fullUrl, header);
            if (StringUtils.isEmpty((CharSequence)responseContent)) {
                LOGGER.warn("fetch acl scene info response is null");
                Optional<String> optional = Optional.empty();
                return optional;
            }
            JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
            if (jsonObject.isEmpty()) {
                LOGGER.warn("failed to parse fetch acl scene info response");
                Optional<String> optional = Optional.empty();
                return optional;
            }
            Optional<String> optional = this.extractParametersValue(jsonObject);
            return optional;
        }
        catch (IOException exception) {
            LOGGER.warn("Error closing response", (Throwable)exception);
            return Optional.empty();
        }
    }

    private Optional<String> extractParametersValue(JSONObject jsonObject) {
        JSONArray parameters = jsonObject.getJSONArray("parameters");
        if (parameters == null || parameters.isEmpty()) {
            LOGGER.warn("parameters array is null or empty");
            return Optional.empty();
        }
        JSONObject firstParam = parameters.getJSONObject(0);
        if (firstParam == null) {
            LOGGER.warn("first parameter object is null");
            return Optional.empty();
        }
        JSONArray valueArray = firstParam.getJSONArray("value");
        if (valueArray == null) {
            LOGGER.warn("value array is null");
            return Optional.empty();
        }
        return Optional.of(valueArray.toJSONString(new JSONWriter.Feature[0]));
    }

    private String getAclSceneLang() {
        boolean isZh = Locale.CHINESE.getLanguage().equalsIgnoreCase(DynamicBundle.getLocale().getLanguage());
        return isZh ? "zh_CN" : "en_US";
    }

    private String getAclInfoLang() {
        boolean isZh = Locale.CHINESE.getLanguage().equalsIgnoreCase(DynamicBundle.getLocale().getLanguage());
        return isZh ? "zh" : "en";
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/FetchAclPermissionDetailsHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

