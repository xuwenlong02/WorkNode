/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.util.text.StringUtil
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.common;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.util.text.StringUtil;
import java.io.File;
import java.io.IOException;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.stream.Collectors;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class ConfigJson {
    public static final String ATTR_APP = "app";
    public static final String ATTR_DEVICE_CONFIG = "deviceConfig";
    public static final String ATTR_MODULE = "module";
    public static final String ATTR_DEVICE_TYPE = "deviceType";
    public static final String ATTR_DISTRO = "distro";
    public static final String ATTR_MODULE_NAME = "moduleName";
    public static final String ATTR_JS = "js";
    public static final String ATTR_PAGE = "pages";
    public static final String ATTR_ABILITIES = "abilities";
    public static final String ATTR_MODULE_TYPE = "moduleType";
    public static final String ATTR_PACKAGE = "package";
    public static final String ATTR_NAME = "name";
    public static final String ATTR_ICON = "icon";
    public static final String ATTR_META_DATA = "metaData";
    public static final String ATTR_CUSTOMIZE_DATA = "customizeData";
    public static final String ATTR_REQ_PERMISSIONS = "reqPermissions";
    public static final String ATTR_REQ_CAPABILITIES = "reqCapabilities";
    public static final String ATTR_INSTALL_FREE = "installationFree";
    public static final String ATTR_SRC_PATH = "srcPath";
    public static final String HAR_MODULE_TYPE = "har";
    public static final String CONFIG_ABILITIES_TYPE = "type";
    public static final String CONFIG_ABILITIES_TYPE_VALUE = "page";
    public static final String BUNDLE_NAME = "bundleName";
    public static final String ENTRY_MODULE_TYPE = "entry";
    private static final Logger LOG = Logger.getInstance(ConfigJson.class);
    private static final String LITE_WEARABLE = "liteWearable";
    private static final String SMART_CAMERA = "smartVision";
    private static final String ROUTER = "router";
    private static final String WEARABLE = "wearable";
    private static final String MDEIA = "$media:icon";
    private static final String COMMA = ",";
    private static final String CONFIG_ABILITIES = "abilities";
    private static final String CONFIG_ABILITIES_TYPE_CA = "CA";
    private static final String ATTR_FORMS = "forms";
    private static final String ATTR_FORMS_ENABLED = "formsEnabled";
    private static final String EMPTY_STR = "";
    private static final String ATTR_MODE = "mode";
    private static final String ATTR_MODE_SYNTAX = "syntax";
    private static final String ATTR_JS_COMPONENT_TYPE = "type";
    private static final String DECLARATIVE = "declarative";
    private static final String SYNTAX_ETS = "ets";
    private static final String EXTE_COVER_FA_CARD = "exteCoverFACard";
    private File configFile;
    private JSONObject appObj;
    private JSONObject deviceConfigObj;
    private JSONObject moduleObj;
    private JSONObject rootObj;
    private JSONObject metaDataObj;
    private JSONArray jsObject;
    private JSONArray abilitiesArray;
    private JSONArray deviceTypes;
    private JSONArray reqPermissionsArray;
    private JSONArray reqCapabilitiesArray;

    public ConfigJson(File configurePath) {
        this.configFile = configurePath;
        try {
            String content = FileUtil.loadFile((File)this.configFile, (Charset)StandardCharsets.UTF_8);
            this.rootObj = JSON.parseObject((String)content);
            if (this.rootObj == null) {
                return;
            }
            this.appObj = this.rootObj.getJSONObject(ATTR_APP);
            this.deviceConfigObj = this.rootObj.getJSONObject(ATTR_DEVICE_CONFIG);
            this.moduleObj = this.rootObj.getJSONObject(ATTR_MODULE);
            if (this.moduleObj == null) {
                return;
            }
            this.deviceTypes = this.moduleObj.getJSONArray(ATTR_DEVICE_TYPE);
            this.jsObject = this.moduleObj.getJSONArray(ATTR_JS);
            this.metaDataObj = this.moduleObj.getJSONObject(ATTR_META_DATA);
            this.reqPermissionsArray = this.moduleObj.getJSONArray(ATTR_REQ_PERMISSIONS);
            this.abilitiesArray = this.moduleObj.getJSONArray("abilities");
            this.reqCapabilitiesArray = this.moduleObj.getJSONArray(ATTR_REQ_CAPABILITIES);
        }
        catch (IOException e) {
            LOG.warn("Failed to read configFile, " + e.getMessage());
        }
        catch (JSONException e) {
            LOG.warn("Failed to parse json");
        }
    }

    public JSONObject getRootJsonObj() {
        return this.rootObj;
    }

    public Path getConfigFile() {
        return this.configFile.toPath();
    }

    public String getDeviceType() {
        if (this.moduleObj == null) {
            return EMPTY_STR;
        }
        return this.moduleObj.getJSONArray(ATTR_DEVICE_TYPE).stream().map(Object::toString).collect(Collectors.joining(COMMA));
    }

    public String getModuleType() {
        if (this.moduleObj == null) {
            return EMPTY_STR;
        }
        JSONObject distroObj = this.moduleObj.getJSONObject(ATTR_DISTRO);
        if (distroObj == null) {
            return EMPTY_STR;
        }
        return distroObj.getString(ATTR_MODULE_TYPE);
    }

    public String getBundleName() {
        if (this.moduleObj == null) {
            return EMPTY_STR;
        }
        String bundleName = this.appObj.getString(BUNDLE_NAME);
        if (bundleName == null) {
            return EMPTY_STR;
        }
        return bundleName;
    }

    public String getPackage() {
        if (this.moduleObj == null) {
            return EMPTY_STR;
        }
        String packageString = this.moduleObj.getString(ATTR_PACKAGE);
        if (packageString == null) {
            return EMPTY_STR;
        }
        return packageString;
    }

    public boolean isLiteWearableModule() {
        return this.getDeviceType().contains(LITE_WEARABLE);
    }

    public boolean isLiteModule() {
        String deviceType = this.getDeviceType();
        return deviceType.contains(LITE_WEARABLE) || deviceType.contains(SMART_CAMERA) || deviceType.contains(ROUTER);
    }

    public boolean isWearableModule() {
        return Arrays.asList(this.getDeviceType().split(COMMA)).contains(WEARABLE);
    }

    public boolean isEntryModule() {
        return ENTRY_MODULE_TYPE.equals(this.getModuleType());
    }

    public boolean isHarModule() {
        return this.getModuleType().equals(HAR_MODULE_TYPE);
    }

    public void modifyDeviceType(List<String> devices) {
        this.deviceTypes.clear();
        this.deviceTypes.addAll(devices);
    }

    public void deleteJsBundleName(String targetName) {
        if (ATTR_JS.equals(targetName)) {
            this.moduleObj.remove((Object)ATTR_JS);
        } else {
            int targetIndex = -1;
            for (int i = 0; i < this.jsObject.size(); ++i) {
                String candidateName = this.jsObject.getJSONObject(i).getString(ATTR_NAME);
                if (!candidateName.equals(targetName)) continue;
                targetIndex = i;
                break;
            }
            if (targetIndex == -1) {
                return;
            }
            this.jsObject.remove(targetIndex);
        }
    }

    public void deletePage(String targetPageName, String targetComponentName) {
        JSONObject targetObj = this.jsObject.stream().map(o -> {
            if (o instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)o;
                return jsonObject;
            }
            return null;
        }).filter(Objects::nonNull).filter(obj -> targetComponentName.equals(obj.getString(ATTR_NAME))).findFirst().orElse(null);
        if (targetObj == null) {
            return;
        }
        if (targetPageName.equals(ATTR_PAGE)) {
            targetObj.remove((Object)ATTR_PAGE);
            return;
        }
        JSONArray targetPages = targetObj.getJSONArray(ATTR_PAGE);
        targetPages.removeIf(page -> {
            if (page instanceof String) {
                String pageString = (String)page;
                return pageString.endsWith(targetPageName);
            }
            return false;
        });
    }

    public void replaceIconQuote() {
        if (this.abilitiesArray == null) {
            return;
        }
        for (int i = 0; i < this.abilitiesArray.size(); ++i) {
            JSONObject object = this.abilitiesArray.getJSONObject(i);
            object.replace((Object)ATTR_ICON, (Object)MDEIA);
        }
    }

    public void changeModuleName(String name) {
        if (this.moduleObj == null) {
            return;
        }
        JSONObject distroObj = this.moduleObj.getJSONObject(ATTR_DISTRO);
        if (distroObj == null) {
            return;
        }
        distroObj.replace((Object)ATTR_MODULE_NAME, (Object)name);
    }

    public String getModuleName() {
        if (this.moduleObj == null) {
            return EMPTY_STR;
        }
        JSONObject distroObj = this.moduleObj.getJSONObject(ATTR_DISTRO);
        if (distroObj == null) {
            return EMPTY_STR;
        }
        return distroObj.getString(ATTR_MODULE_NAME);
    }

    public boolean isAceModule() {
        return this.jsObject != null;
    }

    public boolean isEtsModule() {
        JSONObject modeObject;
        if (this.jsObject == null || this.jsObject.isEmpty()) {
            return false;
        }
        JSONObject jsComponentObject = new JSONObject();
        Object object = this.jsObject.get(0);
        if (object instanceof JSONObject) {
            JSONObject jsonObject;
            jsComponentObject = jsonObject = (JSONObject)object;
        }
        if ((modeObject = jsComponentObject.getJSONObject(ATTR_MODE)) == null) {
            return DECLARATIVE.equals(jsComponentObject.getString("type"));
        }
        String syntax = modeObject.getString(ATTR_MODE_SYNTAX);
        return SYNTAX_ETS.equals(syntax);
    }

    public void mergeAbility(JSONObject sourceObj) {
        JSONArray sourceAbilities = sourceObj.getJSONArray("abilities");
        if (this.abilitiesArray == null) {
            this.moduleObj.put((Object)"abilities", (Object)sourceAbilities);
            return;
        }
        if (this.abilitiesArray.containsAll((Collection)sourceAbilities)) {
            return;
        }
        this.abilitiesArray.addAll((Collection)sourceAbilities);
    }

    public void mergePages(JSONObject sourceObj) {
        String componentName = sourceObj.getString(ATTR_NAME);
        JSONObject targetObj = this.jsObject.stream().map(o -> {
            if (o instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)o;
                return jsonObject;
            }
            return null;
        }).filter(obj -> componentName.equals(obj.getString(ATTR_NAME))).findFirst().orElse(null);
        if (targetObj == null) {
            return;
        }
        JSONArray sourcePages = sourceObj.getJSONArray(ATTR_PAGE);
        if (!targetObj.containsKey(ATTR_PAGE)) {
            targetObj.put((Object)ATTR_PAGE, (Object)sourcePages);
            return;
        }
        JSONArray targetPages = targetObj.getJSONArray(ATTR_PAGE);
        if (targetPages.containsAll((Collection)sourcePages)) {
            return;
        }
        targetPages.addAll((Collection)sourcePages);
    }

    public void mergeJS(JSONObject sourceObj) {
        JSONArray sourceJS = sourceObj.getJSONArray(ATTR_JS);
        if (this.jsObject == null) {
            this.moduleObj.put((Object)ATTR_JS, (Object)sourceJS);
            return;
        }
        if (this.jsObject.containsAll((Collection)sourceJS)) {
            return;
        }
        this.jsObject.addAll((Collection)sourceJS);
    }

    public boolean isInputModule() {
        if (this.moduleObj == null) {
            return false;
        }
        JSONArray valueArray = this.moduleObj.getJSONArray("abilities");
        if (valueArray == null || valueArray.isEmpty()) {
            return false;
        }
        for (Object value : valueArray) {
            JSONObject valueObject;
            if (!(value instanceof JSONObject) || (valueObject = (JSONObject)value).isEmpty() || !CONFIG_ABILITIES_TYPE_CA.equals(valueObject.get("type"))) continue;
            return true;
        }
        return false;
    }

    public void mergeMetaData(JSONObject sourceObj) {
        JSONObject sourceMetaData = sourceObj.getJSONObject(ATTR_META_DATA);
        if (this.metaDataObj == null || this.metaDataObj.size() == 0) {
            this.moduleObj.put((Object)ATTR_META_DATA, (Object)sourceMetaData);
        }
    }

    public void mergeReqPermissions(JSONObject sourceObj) {
        JSONArray sourceReqPermissions = sourceObj.getJSONArray(ATTR_REQ_PERMISSIONS);
        if (this.reqPermissionsArray == null) {
            this.moduleObj.put((Object)ATTR_REQ_PERMISSIONS, (Object)sourceReqPermissions);
            return;
        }
        if (this.reqPermissionsArray.containsAll((Collection)sourceReqPermissions)) {
            return;
        }
        this.reqPermissionsArray.addAll((Collection)sourceReqPermissions);
    }

    public void mergeReqCapabilities(JSONObject sourceObj) {
        JSONArray sourceReqCapabilities = sourceObj.getJSONArray(ATTR_REQ_CAPABILITIES);
        if (this.reqCapabilitiesArray == null) {
            this.moduleObj.put((Object)ATTR_REQ_CAPABILITIES, (Object)sourceReqCapabilities);
            return;
        }
        if (this.reqCapabilitiesArray.containsAll((Collection)sourceReqCapabilities)) {
            return;
        }
        this.reqCapabilitiesArray.addAll((Collection)sourceReqCapabilities);
    }

    public void mergerDeviceConfig(JSONObject sourceObj) {
        JSONObject sourceDeviceConfig = sourceObj.getJSONObject(ATTR_DEVICE_CONFIG);
        if (this.deviceConfigObj == null || this.deviceConfigObj.size() == 0) {
            this.rootObj.put((Object)ATTR_DEVICE_CONFIG, (Object)sourceDeviceConfig);
        }
    }

    public JSONArray getAbilityArray() {
        return this.abilitiesArray;
    }

    public JSONObject getTargetAbilityObject(String targetAbilityName) {
        JSONObject targetAbility = new JSONObject();
        if (this.abilitiesArray == null) {
            return targetAbility;
        }
        return this.abilitiesArray.stream().map(object -> {
            if (object instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)object;
                return jsonObject;
            }
            return null;
        }).filter(Objects::nonNull).filter(ability -> {
            String currentAbilityName = ability.getString(ATTR_NAME);
            return StringUtil.isNotEmpty((String)currentAbilityName) && targetAbilityName.equals(currentAbilityName);
        }).findFirst().orElse(targetAbility);
    }

    public boolean isTargetAbilityContainsForms(String targetAbilityName) {
        JSONArray formsJsonArray = this.getTargetAbilityFormsJsonArray(targetAbilityName);
        return formsJsonArray != null && !formsJsonArray.isEmpty();
    }

    public String getTargetAbilityFormsType(String targetAbilityName) {
        JSONArray formsJsonArray = this.getTargetAbilityFormsJsonArray(targetAbilityName);
        if (formsJsonArray == null) {
            return EMPTY_STR;
        }
        return formsJsonArray.stream().findFirst().map(object -> {
            if (object instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)object;
                return jsonObject;
            }
            return null;
        }).map(jsonObject -> jsonObject.getString("type")).orElse(EMPTY_STR);
    }

    public int getFormsNum() {
        int formsNum = 0;
        if (this.abilitiesArray == null) {
            return formsNum;
        }
        return this.abilitiesArray.stream().map(object -> {
            if (object instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)object;
                return jsonObject;
            }
            return null;
        }).filter(Objects::nonNull).map(jsonObject -> jsonObject.getJSONArray(ATTR_FORMS)).filter(Objects::nonNull).mapToInt(ArrayList::size).sum();
    }

    public boolean getInstallFree() {
        JSONObject distroObj = this.getDistroObj();
        if (distroObj == null) {
            return false;
        }
        Boolean isInstallFree = distroObj.getBoolean(ATTR_INSTALL_FREE);
        if (isInstallFree == null) {
            return true;
        }
        return isInstallFree;
    }

    public Set<String> getFormsNameSet() {
        HashSet<String> formsNameSet = new HashSet<String>();
        if (this.abilitiesArray == null) {
            return formsNameSet;
        }
        this.abilitiesArray.stream().map(object -> {
            if (object instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)object;
                return jsonObject;
            }
            return null;
        }).filter(Objects::nonNull).map(jsonObject -> jsonObject.getJSONArray(ATTR_FORMS)).filter(Objects::nonNull).forEach(formsJsonArray -> formsNameSet.addAll(formsJsonArray.stream().map(object -> {
            if (object instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)object;
                return jsonObject;
            }
            return null;
        }).filter(Objects::nonNull).map(formsObject -> formsObject.getString(ATTR_NAME)).collect(Collectors.toSet())));
        return formsNameSet;
    }

    public List<String> getPageAbilityNames() {
        if (this.abilitiesArray == null) {
            return new ArrayList<String>();
        }
        return this.abilitiesArray.stream().filter(object -> object instanceof JSONObject).map(object -> (JSONObject)object).filter(ability -> {
            String currentAbilityType = ability.getString("type");
            return StringUtil.isNotEmpty((String)currentAbilityType) && currentAbilityType.equals(CONFIG_ABILITIES_TYPE_VALUE);
        }).map(ability -> ability.getString(ATTR_NAME)).filter(StringUtil::isNotEmpty).collect(Collectors.toList());
    }

    public void addAbilityForm(@NotNull String targetAbilityName, JSONObject formObject) {
        JSONObject targetAbility;
        if (targetAbilityName == null) {
            ConfigJson.$$$reportNull$$$0(0);
        }
        if ((targetAbility = this.getTargetAbilityObject(targetAbilityName)).isEmpty()) {
            return;
        }
        targetAbility.put((Object)ATTR_FORMS_ENABLED, (Object)true);
        JSONArray formsJsonArray = targetAbility.getJSONArray(ATTR_FORMS);
        if (formsJsonArray == null) {
            JSONArray jsonArray = this.getFormJsonArray(formObject);
            targetAbility.put((Object)ATTR_FORMS, (Object)jsonArray);
            return;
        }
        formsJsonArray.add((Object)formObject);
    }

    public boolean isBaliServiceWidget(String widgetName) {
        if (this.abilitiesArray == null) {
            return false;
        }
        JSONObject targetFormJsonObject = this.getTargetFormJsonObject(widgetName);
        if (targetFormJsonObject == null) {
            return false;
        }
        JSONObject metaDataJsonObject = targetFormJsonObject.getJSONObject(ATTR_META_DATA);
        if (metaDataJsonObject == null) {
            return false;
        }
        JSONArray customizeData = metaDataJsonObject.getJSONArray(ATTR_CUSTOMIZE_DATA);
        if (customizeData == null) {
            return false;
        }
        return customizeData.stream().map(object -> {
            if (object instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)object;
                return jsonObject;
            }
            return null;
        }).filter(Objects::nonNull).anyMatch(jsonObject -> EXTE_COVER_FA_CARD.equals(jsonObject.getString(ATTR_NAME)));
    }

    private JSONObject getTargetFormJsonObject(String widgetName) {
        List formJsonArrayList = this.abilitiesArray.stream().map(object -> {
            if (object instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)object;
                return jsonObject;
            }
            return null;
        }).filter(Objects::nonNull).map(jsonObject -> jsonObject.getJSONArray(ATTR_FORMS)).filter(jsArray -> jsArray != null && !jsArray.isEmpty()).collect(Collectors.toList());
        JSONObject targetFormJsonObject = null;
        for (JSONArray formJsonArray : formJsonArrayList) {
            targetFormJsonObject = formJsonArray.stream().map(object -> {
                if (object instanceof JSONObject) {
                    JSONObject jsonObject = (JSONObject)object;
                    return jsonObject;
                }
                return null;
            }).filter(jsonObject -> jsonObject != null && widgetName.equals(jsonObject.getString(ATTR_NAME))).findFirst().orElse(null);
            if (targetFormJsonObject == null) continue;
            return targetFormJsonObject;
        }
        return targetFormJsonObject;
    }

    @Nullable
    private JSONObject getDistroObj() {
        if (this.moduleObj == null) {
            return null;
        }
        return this.moduleObj.getJSONObject(ATTR_DISTRO);
    }

    private JSONArray getFormJsonArray(JSONObject formObject) {
        JSONArray jsonArray = new JSONArray();
        jsonArray.add((Object)formObject);
        return jsonArray;
    }

    private JSONArray getTargetAbilityFormsJsonArray(String targetAbilityName) {
        return this.getTargetAbilityObject(targetAbilityName).getJSONArray(ATTR_FORMS);
    }

    public String getSrcPathByAbilityName(String abilityName) {
        if (this.abilitiesArray == null || this.abilitiesArray.size() == 0 || StringUtil.isEmpty((String)abilityName)) {
            return null;
        }
        JSONObject ability = this.abilitiesArray.stream().map(obj -> {
            if (obj instanceof JSONObject) {
                JSONObject jsonObject = (JSONObject)obj;
                return jsonObject;
            }
            return null;
        }).filter(Objects::nonNull).filter(obj -> abilityName.equals(obj.getString(ATTR_NAME))).findFirst().orElse(null);
        if (ability == null) {
            return null;
        }
        return ability.getString(ATTR_SRC_PATH);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "targetAbilityName", "com/huawei/common/ConfigJson", "addAbilityForm"));
    }
}

