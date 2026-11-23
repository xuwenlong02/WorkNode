/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  com.alibaba.fastjson2.TypeReference
 *  com.huawei.deveco.common.ide.InnerToolsLocationUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.OhosProjectModelV2
 *  com.huawei.deveco.sdkmanager.core.api.PathAndApiVersion
 *  com.huawei.deveco.sdkmanager.core.api.SdkInfoHandler
 *  com.huawei.deveco.sdkmanager.core.constants.ComponentPath
 *  com.huawei.deveco.sdkmanager.core.domain.ApiVersion
 *  com.huawei.deveco.sdkmanager.core.domain.Component
 *  com.huawei.deveco.sdkmanager.ohos.idea.api.OhIdeaCacheSdkInfoHandler
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.ResourceUtil
 */
package com.huawei.deveco.projectmgmt.ohos.signature.utils;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.alibaba.fastjson2.TypeReference;
import com.huawei.deveco.common.ide.InnerToolsLocationUtil;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtConfigBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.model.AclPermissionInfo;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.v2.impl.OhosProjectModelV2;
import com.huawei.deveco.sdkmanager.core.api.PathAndApiVersion;
import com.huawei.deveco.sdkmanager.core.api.SdkInfoHandler;
import com.huawei.deveco.sdkmanager.core.constants.ComponentPath;
import com.huawei.deveco.sdkmanager.core.domain.ApiVersion;
import com.huawei.deveco.sdkmanager.core.domain.Component;
import com.huawei.deveco.sdkmanager.ohos.idea.api.OhIdeaCacheSdkInfoHandler;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.ResourceUtil;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

public class AclPermissionConfig {
    private static final Logger LOGGER = Logger.getInstance(AclPermissionConfig.class);
    private static final ApiVersion MIN_API_TO_FIND_ACL_IN_SDK = new ApiVersion("23");
    private static final String ACL_PREFIX = "ohos.permission.";
    private static final String ACL_PERMISSIONS_CONFIG_PATH = "aclPermission/aclPermissionsInfo.json";
    private static final Set<String> ACL_HAVE_INSTEAD_NAME = Set.of("ohos.permission.SYSTEM_FLOAT_WINDOW", "ohos.permission.READ_CONTACTS", "ohos.permission.READ_IMAGEVIDEO", "ohos.permission.WRITE_IMAGEVIDEO", "ohos.permission.READ_AUDIO", "ohos.permission.WRITE_AUDIO", "ohos.permission.READ_PASTEBOARD");
    private static final String ACL_AVAILABLE_LEVEL_VALUE = "system_basic";
    private static final String ACL_AVAILABLE_TYPE_VALUE = "NORMAL";
    private static final String ACL_AVAILABLE_LEVEL_KEY = "availableLevel";
    private static final String ACL_AVAILABLE_TYPE_KEY = "availableType";
    private static final String ACL_PROVISION_ENABLE_KEY = "provisionEnable";
    private static final String ACL_NAME_KEY = "name";
    private static final String ACL_CONFIG_PREFIX = "acl.";
    private static final String ACL_INSTEAD_NAME_SUFFIX = ".instead.name";
    private static final String ACL_HELP_URL_KEY_SUFFIX = ".help.key";
    private static final String ACL_DEFINE_PERMISSION_KEY = "definePermissions";
    private static final String ACL_SINCE_KEY = "since";
    private static final Path TOOLCHAINS_RELATIVE_PATH = Path.of("default/openharmony/toolchains", new String[0]);
    private static final Path PERMISSION_DEFINITIONS_RELATIVE_PATH = Path.of("lib/permissionDefinitions.json", new String[0]);
    private static final Map<String, Set<AclPermissionInfo>> aclPermissionInfoMap = new ConcurrentHashMap<String, Set<AclPermissionInfo>>();
    private static final Map<String, Set<String>> aclPermissionNamesMap = new ConcurrentHashMap<String, Set<String>>();
    private static final Set<String> aclWhiteList = new HashSet<String>();
    private static final Set<String> aclBlackList = new HashSet<String>();

    private static void initAclPermissionFromBuiltInConfig(Set<String> currentAclNames, Set<AclPermissionInfo> currentAclInfos) {
        try (InputStream aclPermissionInputStream = AclPermissionConfig.class.getClassLoader().getResourceAsStream(ACL_PERMISSIONS_CONFIG_PATH);){
            if (aclPermissionInputStream == null) {
                LOGGER.warn("failed to create aclPermissionsInfo.json input stream");
                return;
            }
            Set aclPermissions = (Set)JSON.parseObject((String)ResourceUtil.loadText((InputStream)aclPermissionInputStream), (TypeReference)new TypeReference<Set<AclPermissionInfo>>(){}, (JSONReader.Feature[])new JSONReader.Feature[0]);
            aclPermissions.forEach(aclPermissionInfo -> {
                String permissionInsteadName = aclPermissionInfo.getPermissionInsteadName();
                if (StringUtil.isNotEmpty((String)permissionInsteadName)) {
                    aclPermissionInfo.setPermissionInsteadName(ProjectMgmtConfigBundle.getBundleConfig(permissionInsteadName, new Object[0]));
                }
                currentAclNames.add(aclPermissionInfo.getPermissionName());
            });
            currentAclInfos.addAll(aclPermissions);
        }
        catch (IOException exception) {
            LOGGER.warn("Can not read acl permissions config file", (Throwable)exception);
        }
        catch (JSONException exception) {
            LOGGER.warn("failed to parse aclPermissionsInfo.json");
        }
    }

    private static void initAclPermissionFromSDK(ProjectModel projectModel, Set<String> currentAclNames, Set<AclPermissionInfo> currentAclInfos) {
        JSONArray permissionArray = AclPermissionConfig.parsePermissionDefinitionFile(projectModel);
        if (permissionArray == null) {
            return;
        }
        permissionArray.forEach(jsonElement -> {
            if (!(jsonElement instanceof JSONObject)) {
                return;
            }
            JSONObject permissionObject = (JSONObject)jsonElement;
            String permissionName = permissionObject.getString(ACL_NAME_KEY);
            if (!AclPermissionConfig.isAclPermission(permissionObject, permissionName)) {
                return;
            }
            if (StringUtil.isEmpty((String)permissionName)) {
                return;
            }
            AclPermissionConfig.generateAclInfos(currentAclInfos, permissionName, permissionObject);
            currentAclNames.add(permissionName);
        });
    }

    private static boolean isAclPermission(JSONObject permissionObject, String permissionName) {
        if (aclWhiteList.contains(permissionName)) {
            return true;
        }
        if (aclBlackList.contains(permissionName)) {
            return false;
        }
        if (!ACL_AVAILABLE_LEVEL_VALUE.equals(permissionObject.getString(ACL_AVAILABLE_LEVEL_KEY))) {
            return false;
        }
        if (!ACL_AVAILABLE_TYPE_VALUE.equals(permissionObject.getString(ACL_AVAILABLE_TYPE_KEY))) {
            return false;
        }
        return permissionObject.getBooleanValue(ACL_PROVISION_ENABLE_KEY);
    }

    private static void generateAclInfos(Set<AclPermissionInfo> aclPermissionInfos, String permissionName, JSONObject permissionObject) {
        AclPermissionInfo aclPermissionInfo = new AclPermissionInfo();
        aclPermissionInfo.setPermissionName(permissionName);
        String displayName = permissionName.replaceFirst(ACL_PREFIX, "");
        aclPermissionInfo.setPermissionDisplayName(displayName);
        aclPermissionInfo.setMinSupportApiLevel(permissionObject.getString(ACL_SINCE_KEY));
        AclPermissionConfig.handleInsteadName(aclPermissionInfo, displayName);
        aclPermissionInfos.add(aclPermissionInfo);
    }

    private static JSONArray parsePermissionDefinitionFile(ProjectModel projectModel) {
        if (projectModel == null) {
            LOGGER.warn("project model is null, failed to parsePermissionDefinitionFile.");
            return null;
        }
        Path configPath = AclPermissionConfig.getToolchainsLocationByRuntimeOS(projectModel).resolve(PERMISSION_DEFINITIONS_RELATIVE_PATH);
        if (!configPath.toFile().exists()) {
            return null;
        }
        JSONObject fileObject = null;
        try {
            fileObject = JSON.parseObject((String)FileUtil.loadFile((File)configPath.toFile()));
        }
        catch (IOException exception) {
            LOGGER.warn("failed to load permissionDefinitions.json");
            return null;
        }
        catch (JSONException exception) {
            LOGGER.warn("failed to parse permissionDefinitions.json");
            return null;
        }
        if (fileObject == null) {
            LOGGER.warn("json object is null");
            return null;
        }
        return fileObject.getJSONArray(ACL_DEFINE_PERMISSION_KEY);
    }

    private static Path getToolchainsLocationByRuntimeOS(ProjectModel projectModel) {
        if (projectModel instanceof OhosProjectModelV2) {
            OhosProjectModelV2 ohosProjectModel = (OhosProjectModelV2)projectModel;
            SdkInfoHandler sdkInfoHandler = OhIdeaCacheSdkInfoHandler.getInstance();
            Map localSdks = sdkInfoHandler.getLocalSdks();
            ApiVersion sdkVersion = ohosProjectModel.getFullCompileSdkVersion();
            Component component = (Component)localSdks.get(new PathAndApiVersion(ComponentPath.TOOLCHAINS.value(), sdkVersion));
            if (component == null) {
                return Path.of("", new String[0]);
            }
            return component.getLocation();
        }
        return Path.of(InnerToolsLocationUtil.getSdkLocation(), new String[0]).resolve(TOOLCHAINS_RELATIVE_PATH);
    }

    private static void handleInsteadName(AclPermissionInfo aclPermissionInfo, String displayName) {
        if (!ACL_HAVE_INSTEAD_NAME.contains(aclPermissionInfo.getPermissionName())) {
            return;
        }
        aclPermissionInfo.setPermissionInsteadName(ProjectMgmtConfigBundle.getBundleConfig(ACL_CONFIG_PREFIX + displayName + ACL_INSTEAD_NAME_SUFFIX, new Object[0]));
        aclPermissionInfo.setPermissionHelpUrlKey(ProjectMgmtConfigBundle.getBundleConfig(ACL_CONFIG_PREFIX + displayName + ACL_HELP_URL_KEY_SUFFIX, new Object[0]));
    }

    public static void initAclPermission(ProjectModel projectModel) {
        if (projectModel == null) {
            LOGGER.warn("project model is null, failed to initAclPermission.");
            return;
        }
        Set currentAclNames = aclPermissionNamesMap.computeIfAbsent(projectModel.getProjectPath(), key -> new HashSet());
        Set currentAclInfos = aclPermissionInfoMap.computeIfAbsent(projectModel.getProjectPath(), key -> new HashSet());
        currentAclNames.clear();
        currentAclInfos.clear();
        ApiVersion fullCompileSdkVersion = projectModel.getFullCompileSdkVersion();
        if (MIN_API_TO_FIND_ACL_IN_SDK.compareTo(fullCompileSdkVersion) > 0) {
            AclPermissionConfig.initAclPermissionFromBuiltInConfig(currentAclNames, currentAclInfos);
            return;
        }
        AclPermissionConfig.initAclPermissionFromSDK(projectModel, currentAclNames, currentAclInfos);
    }

    public static void dispose(ProjectModel projectModel) {
        if (projectModel == null) {
            LOGGER.warn("project model is null, failed to dispose.");
            return;
        }
        String projectPath = projectModel.getProjectPath();
        aclPermissionInfoMap.get(projectPath).clear();
        aclPermissionNamesMap.get(projectPath).clear();
    }

    public static Set<AclPermissionInfo> getAclPermissionInfos(ProjectModel projectModel) {
        if (projectModel == null) {
            LOGGER.warn("project model is null, failed to getAclPermissionInfos.");
            return Set.of();
        }
        return aclPermissionInfoMap.getOrDefault(projectModel.getProjectPath(), new HashSet());
    }

    public static Set<String> getAclPermissionNames(ProjectModel projectModel) {
        if (projectModel == null) {
            LOGGER.warn("project model is null, failed to getAclPermissionNames.");
            return Set.of();
        }
        return aclPermissionNamesMap.getOrDefault(projectModel.getProjectPath(), new HashSet());
    }

    public static void addAclWhiteList(Set<String> aclPermissionNames) {
        aclWhiteList.addAll(aclPermissionNames);
    }

    public static void addAclBlackList(Set<String> aclPermissionNames) {
        aclBlackList.addAll(aclPermissionNames);
    }
}

