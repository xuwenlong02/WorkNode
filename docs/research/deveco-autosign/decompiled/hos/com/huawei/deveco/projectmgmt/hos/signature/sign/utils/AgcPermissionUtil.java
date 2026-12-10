/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmodel.ohos.model.ModuleModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.io.FileUtil
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.client.methods.CloseableHttpResponse
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.Permission;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmodel.ohos.model.ModuleModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.io.FileUtil;
import java.io.File;
import java.io.IOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.methods.CloseableHttpResponse;

public class AgcPermissionUtil {
    private static final Logger LOGGER = Logger.getInstance(CommonUtil.class);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();

    public static Map<String, String> getAllRequestPermissionsMap(String teamId) {
        HashMap<String, String> nameIdPermission = new HashMap<String, String>();
        JSONArray permissionList = AgcPermissionUtil.getPermissionList(teamId);
        if (permissionList == null) {
            return nameIdPermission;
        }
        for (Object permission : permissionList) {
            JSONObject permissionJsonObject = JSONObject.parseObject((String)permission.toString());
            String permissionName = permissionJsonObject.getString("permissionName");
            String id = permissionJsonObject.getString("innerId");
            nameIdPermission.put(permissionName, id);
        }
        return nameIdPermission;
    }

    public static List<Permission> getAllRequestPermissions(String teamId) {
        ArrayList<Permission> nameIdPermission = new ArrayList<Permission>();
        JSONArray permissionList = AgcPermissionUtil.getPermissionList(teamId);
        if (permissionList == null) {
            return nameIdPermission;
        }
        for (Object permission : permissionList) {
            JSONObject permissionJsonObject = JSONObject.parseObject((String)permission.toString());
            String permissionName = permissionJsonObject.getString("permissionName");
            String id = permissionJsonObject.getString("innerId");
            Permission permissionObject = new Permission();
            permissionObject.setId(id);
            permissionObject.setPermissionName(permissionName);
            nameIdPermission.add(permissionObject);
        }
        return nameIdPermission;
    }

    private static String getResponse(String teamId) {
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("teamId", teamId);
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        HashMap<String, Object> params = new HashMap<String, Object>();
        params.put("lang", "zh");
        params.put("scene", "privacy");
        params.put("start", 1);
        params.put("pageSize", 1000);
        String url = CommonUtil.getCloudRequestUrl("auto.sign.requestPermissions");
        CloseableHttpResponse httpResponse = RequestAdapter.getInstance().doPost(url, header, params);
        return SERVICE.buildPostResponseContent(httpResponse, SignManager.getInstance().getProject(), url, header, params);
    }

    private static JSONArray getPermissionList(String teamId) {
        String response = AgcPermissionUtil.getResponse(teamId);
        if (StringUtils.isEmpty((CharSequence)response)) {
            return null;
        }
        JSONObject responseJsonObject = JSONObject.parseObject((String)response);
        if (responseJsonObject == null) {
            return null;
        }
        return responseJsonObject.getJSONArray("permissionList");
    }

    public static Set<String> getPermissionIdInProject(Project project) {
        Map<String, String> teamMap = SERVICE.getUserTeamList(project);
        String teamId = teamMap.keySet().stream().findFirst().orElse(null);
        Map<String, String> allRequestPermissions = AgcPermissionUtil.getAllRequestPermissionsMap(teamId);
        HashSet<String> resultHashSet = new HashSet<String>();
        ProjectModel projectModel = ProjectModelManager.getInstance().getTargetProjectModel(project);
        if (projectModel == null) {
            LOGGER.warn("projectModel is null, get permission id in project error");
            return resultHashSet;
        }
        List moduleModelList = projectModel.getModuleModelList();
        if (moduleModelList.isEmpty()) {
            return resultHashSet;
        }
        AgcPermissionUtil.handleModuleModelList(resultHashSet, moduleModelList, allRequestPermissions);
        return resultHashSet;
    }

    private static void handleModuleModelList(Set<String> resultHashSet, List<ModuleModel> moduleModelList, Map<String, String> allRequestPermissions) {
        for (ModuleModel moduleModel : moduleModelList) {
            File file = Path.of(moduleModel.getModulePath(), "/src/main/module.json5").toFile();
            if (!file.exists()) {
                return;
            }
            try {
                String fileContent = FileUtil.loadFile((File)file);
                JSONObject fileJson = JSONObject.parseObject((String)fileContent);
                if (fileJson == null) {
                    return;
                }
                JSONObject moduleJsonObject = fileJson.getJSONObject("module");
                if (moduleJsonObject == null) {
                    return;
                }
                JSONArray requestPermissionsInProject = moduleJsonObject.getJSONArray("requestPermissions");
                if (requestPermissionsInProject == null) {
                    return;
                }
                AgcPermissionUtil.handleResultHashSet(requestPermissionsInProject, allRequestPermissions, resultHashSet);
            }
            catch (IOException exception) {
                LOGGER.warn("file load error", (Throwable)exception);
            }
        }
    }

    private static void handleResultHashSet(JSONArray requestPermissionsInProject, Map<String, String> allRequestPermissions, Set<String> resultHashSet) {
        for (Object permission : requestPermissionsInProject) {
            JSONObject nameJsonObject = JSONObject.parseObject((String)permission.toString());
            String id = allRequestPermissions.get(nameJsonObject.getString("name"));
            if (!StringUtils.isNotEmpty((CharSequence)id)) continue;
            resultHashSet.add(id);
        }
    }
}

