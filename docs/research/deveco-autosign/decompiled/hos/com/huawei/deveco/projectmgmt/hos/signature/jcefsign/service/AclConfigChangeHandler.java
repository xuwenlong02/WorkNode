/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.model.ModuleModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.sync.OhosSyncInvoker
 *  com.huawei.deveco.projectmodel.ohos.sync.SyncRequest
 *  com.huawei.deveco.projectmodel.ohos.util.PsiJsonFileUtil
 *  com.huawei.deveco.projectmodel.ohos.util.TraceUtils
 *  com.intellij.json.psi.JsonArray
 *  com.intellij.json.psi.JsonObject
 *  com.intellij.json.psi.JsonProperty
 *  com.intellij.json.psi.JsonPsiUtil
 *  com.intellij.json.psi.JsonValue
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.ModalityState
 *  com.intellij.openapi.application.ReadAction
 *  com.intellij.openapi.command.WriteCommandAction
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.psi.PsiElement
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.apache.commons.collections.CollectionUtils
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.alibaba.fastjson2.JSONWriter;
import com.google.gson.Gson;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.DisplayAclDetail;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.util.StringJsonParserUtil;
import com.huawei.deveco.projectmgmt.hos.utils.HosCommonConstant;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.model.ModuleModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.sync.OhosSyncInvoker;
import com.huawei.deveco.projectmodel.ohos.sync.SyncRequest;
import com.huawei.deveco.projectmodel.ohos.util.PsiJsonFileUtil;
import com.huawei.deveco.projectmodel.ohos.util.TraceUtils;
import com.intellij.json.psi.JsonArray;
import com.intellij.json.psi.JsonObject;
import com.intellij.json.psi.JsonProperty;
import com.intellij.json.psi.JsonPsiUtil;
import com.intellij.json.psi.JsonValue;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.ModalityState;
import com.intellij.openapi.application.ReadAction;
import com.intellij.openapi.command.WriteCommandAction;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.psi.PsiElement;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.awt.Component;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import javax.swing.JPanel;
import org.apache.commons.collections.CollectionUtils;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class AclConfigChangeHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(AclConfigChangeHandler.class);
    private static final ExecutorService MODIFY_MODULE_JSON_EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-MODIFY_MODULE_JSON", (int)1);
    private static final String DUMMY_JSON5_FILE_NAME = "dummy.json5";
    private final ProjectModel projectModel;
    private final JPanel rootPanel;

    public AclConfigChangeHandler(ProjectModel projectModel, JPanel rootPanel) {
        this.projectModel = projectModel;
        this.rootPanel = rootPanel;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            AclConfigChangeHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            AclConfigChangeHandler.$$$reportNull$$$0(1);
        }
        LOGGER.info("cef query acl config change config");
        if (StringUtil.isEmpty((String)data)) {
            callback.success("");
            LOGGER.warn("Acl config data is null or empty.");
            return;
        }
        try {
            TraceUtils.traceUsage((String)"ACLEdit");
            JSONArray newModuleInfo = JSON.parseArray((String)data);
            ApplicationManager.getApplication().invokeLater(() -> this.updateModuleProfile(this.projectModel, newModuleInfo), ModalityState.stateForComponent((Component)this.rootPanel));
        }
        catch (JSONException jsonException) {
            LOGGER.warn("Failed to parse acl config data.");
            callback.success("");
        }
    }

    private void updateModuleProfile(ProjectModel projectModel, JSONArray newModuleInfo) {
        if (projectModel == null) {
            LOGGER.warn("Failed to update module profile: project model is null.");
            return;
        }
        Project project = projectModel.getProject();
        if (project == null) {
            LOGGER.warn("Failed to update module profile: project is null.");
            return;
        }
        WriteCommandAction.runWriteCommandAction((Project)project, () -> this.modifyModuleConfig(projectModel, newModuleInfo));
    }

    private void modifyModuleConfig(ProjectModel projectModel, JSONArray newModuleInfo) {
        List moduleModelList = projectModel.getModuleModelList();
        if (moduleModelList == null || CollectionUtils.isEmpty((Collection)moduleModelList)) {
            LOGGER.warn("Failed to modify module config: module list is empty.");
            return;
        }
        for (Object module : newModuleInfo) {
            ModuleModel moduleModel;
            String modulePath;
            Optional<ModuleModel> moduleOptional;
            JSONArray aclConfigs;
            JSONObject jsonModule;
            JSONObject newModuleBasicInfo;
            if (!(module instanceof JSONObject) || (newModuleBasicInfo = (jsonModule = (JSONObject)module).getJSONObject("basicInfo")) == null || newModuleBasicInfo.isEmpty() || newModuleBasicInfo.getString("name") == null || (aclConfigs = newModuleBasicInfo.getJSONArray("aclConfigs")) == null || (moduleOptional = moduleModelList.stream().filter(item -> item.getModuleName().equals(newModuleBasicInfo.getString("name"))).findFirst()).isEmpty() || StringUtil.isEmpty((String)(modulePath = (moduleModel = moduleOptional.get()).getModulePath()))) continue;
            Project project = projectModel.getProject();
            if (project == null) {
                LOGGER.warn("Failed to update module.json because project is null.");
                continue;
            }
            Map<String, String> stringJsonMap = StringJsonParserUtil.parseStringJson(modulePath);
            String aclConfigJson = this.convertAclConfig(aclConfigs, stringJsonMap);
            MODIFY_MODULE_JSON_EXECUTOR.execute(() -> {
                this.modifyModuleJson(aclConfigJson, modulePath, project);
                this.modifyStringJson(modulePath, stringJsonMap, project);
            });
        }
        OhosSyncInvoker.getInstance().doSync(projectModel.getProject(), SyncRequest.MODIFY_MODULE_CONFIG);
    }

    private String convertAclConfig(JSONArray aclConfigs, Map<String, String> stringJsonMap) {
        JSONArray aclConfigArray = new JSONArray();
        for (Object aclConfig : aclConfigs) {
            if (!(aclConfig instanceof JSONObject)) continue;
            JSONObject aclConfigJsonObject = (JSONObject)aclConfig;
            JSONObject config = new JSONObject();
            String permissionName = aclConfigJsonObject.getString("permissionName");
            config.put((Object)"name", (Object)permissionName);
            String reasonKey = this.getReasonKey(aclConfigJsonObject, permissionName, stringJsonMap);
            if (!"".equals(reasonKey)) {
                config.put((Object)"reason", (Object)reasonKey);
            }
            this.setUsedScene(config, aclConfigJsonObject);
            aclConfigArray.add((Object)config);
        }
        JSONObject result2 = new JSONObject();
        result2.put((Object)"requestPermissions", (Object)aclConfigArray);
        return result2.toString();
    }

    private void setUsedScene(JSONObject config, JSONObject aclConfigJsonObject) {
        JSONArray abilities = aclConfigJsonObject.getJSONArray("abilities");
        String when = aclConfigJsonObject.getString("when");
        if (StringUtil.isEmpty((String)when) && (abilities == null || abilities.isEmpty())) {
            return;
        }
        JSONObject usedScene = new JSONObject();
        if (StringUtil.isNotEmpty((String)when)) {
            usedScene.put((Object)"when", (Object)when);
        }
        if (abilities != null && !abilities.isEmpty()) {
            usedScene.put((Object)"abilities", (Object)abilities.toArray(String.class, new JSONReader.Feature[0]));
        }
        config.put((Object)"usedScene", (Object)usedScene);
    }

    private String getReasonKey(JSONObject aclConfigJsonObject, String permissionName, Map<String, String> stringJsonMap) {
        JSONObject jsonObject = aclConfigJsonObject.getJSONObject("reason");
        if (jsonObject == null) {
            return "";
        }
        DisplayAclDetail.AclPermissionReason aclPermissionReason = (DisplayAclDetail.AclPermissionReason)JSON.parseObject((String)jsonObject.toJSONString(new JSONWriter.Feature[0]), DisplayAclDetail.AclPermissionReason.class);
        String reasonName = aclPermissionReason.getReasonName();
        if (StringUtil.isNotEmpty((String)reasonName)) {
            stringJsonMap.put(reasonName.substring("$string:".length()), aclPermissionReason.getReasonValue());
            return reasonName;
        }
        String reasonValue = aclPermissionReason.getReasonValue();
        if (StringUtil.isNotEmpty((String)reasonValue)) {
            String key = this.getUniqueKey(stringJsonMap, permissionName);
            stringJsonMap.put(key, reasonValue);
            return "$string:" + key;
        }
        return "";
    }

    private String getUniqueKey(Map<String, String> stringJsonMap, String permissionName) {
        Object key;
        String keyPart = StringUtil.substringAfterLast((String)permissionName, (String)".");
        Object object = key = StringUtil.isEmpty((String)keyPart) ? permissionName : keyPart + "_reason";
        if (stringJsonMap.get(key) == null) {
            return key;
        }
        int suffix = 1;
        while (stringJsonMap.get((String)key + suffix) != null) {
            ++suffix;
        }
        return (String)key + suffix;
    }

    private void modifyModuleJson(String data, String modulePath, Project project) {
        Path moduleJsonPath = Paths.get(modulePath, HosCommonConstant.FILE_PATH_MODULE_JSON);
        JsonObject targetModuleJsonObject = (JsonObject)ReadAction.compute(() -> PsiJsonFileUtil.findPsiFileJsonObject((Project)project, (Path)moduleJsonPath));
        JsonObject newModuleJsonObject = (JsonObject)ReadAction.compute(() -> PsiJsonFileUtil.createPsiJson5Object((Project)project, (String)DUMMY_JSON5_FILE_NAME, (String)data));
        if (targetModuleJsonObject == null) {
            LOGGER.warn("Failed to update module.json5 because targetModuleJsonObject is null.");
            return;
        }
        if (newModuleJsonObject == null) {
            LOGGER.warn("Failed to update module.json5 because newModuleJsonObject is null.");
            return;
        }
        WriteCommandAction.runWriteCommandAction((Project)project, () -> this.replaceRequestPermissions(targetModuleJsonObject, newModuleJsonObject));
    }

    private void replaceRequestPermissions(JsonObject target, JsonObject source2) {
        String key = "requestPermissions";
        JsonProperty sourceProperty = source2.findProperty(key);
        if (sourceProperty == null) {
            LOGGER.warn("Failed to replace key: sourceProperty is null.");
            return;
        }
        JsonObject moduleJsonObject = PsiJsonFileUtil.getPsiJsonObject((JsonObject)target, (String)"module");
        if (moduleJsonObject == null) {
            LOGGER.warn("Failed to replace key: moduleJsonObject is null.");
            return;
        }
        JsonProperty targetProperty = moduleJsonObject.findProperty(key);
        if (targetProperty == null && !this.isAclConfigsEmpty(sourceProperty)) {
            JsonPsiUtil.addProperty((JsonObject)moduleJsonObject, (JsonProperty)sourceProperty, (boolean)false);
        } else {
            targetProperty.replace((PsiElement)sourceProperty);
        }
    }

    private boolean isAclConfigsEmpty(JsonProperty sourceProperty) {
        JsonValue jsonValue = sourceProperty.getValue();
        if (!(jsonValue instanceof JsonArray)) {
            return false;
        }
        JsonArray jsonArray = (JsonArray)jsonValue;
        return jsonArray.getValueList().isEmpty();
    }

    private void modifyStringJson(String modulePath, Map<String, String> stringJsonMap, Project project) {
        Path stringJsonPath = Paths.get(modulePath, HosCommonConstant.STRING_JSON_PATH);
        String data = this.convertStringJson(stringJsonMap);
        if (project == null) {
            LOGGER.warn("Failed to update string.json because project is null.");
            return;
        }
        JsonObject targetStringJsonObject = (JsonObject)ReadAction.compute(() -> PsiJsonFileUtil.findPsiFileJsonObject((Project)project, (Path)stringJsonPath));
        JsonObject newStringJsonObject = (JsonObject)ReadAction.compute(() -> PsiJsonFileUtil.createPsiJson5Object((Project)project, (String)DUMMY_JSON5_FILE_NAME, (String)data));
        if (targetStringJsonObject == null) {
            LOGGER.warn("Failed to update string.json because targetModuleJsonObject is null.");
            return;
        }
        if (newStringJsonObject == null) {
            LOGGER.warn("Failed to update string.json because newModuleJsonObject is null.");
            return;
        }
        WriteCommandAction.runWriteCommandAction((Project)project, () -> this.replaceString(targetStringJsonObject, newStringJsonObject));
    }

    private void replaceString(JsonObject target, JsonObject source2) {
        String key = "string";
        JsonProperty sourceProperty = source2.findProperty(key);
        if (sourceProperty == null) {
            LOGGER.warn("Failed to replace key: sourceProperty is null.");
            return;
        }
        JsonProperty targetProperty = target.findProperty(key);
        if (targetProperty == null) {
            JsonPsiUtil.addProperty((JsonObject)target, (JsonProperty)sourceProperty, (boolean)false);
        } else {
            targetProperty.replace((PsiElement)sourceProperty);
        }
    }

    private String convertStringJson(Map<String, String> stringJsonMap) {
        List<Map> list = stringJsonMap.entrySet().stream().map(entry -> {
            LinkedHashMap<String, String> map = new LinkedHashMap<String, String>();
            map.put("name", (String)entry.getKey());
            map.put("value", (String)entry.getValue());
            return map;
        }).toList();
        Map<String, List<Map>> result2 = Map.of("string", list);
        return new Gson().toJson(result2);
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/AclConfigChangeHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

