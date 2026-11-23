/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig
 *  com.huawei.deveco.projectmodel.ohos.util.PsiJsonFileUtil
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.json.psi.JsonArray
 *  com.intellij.json.psi.JsonElement
 *  com.intellij.json.psi.JsonObject
 *  com.intellij.json.psi.JsonProperty
 *  com.intellij.json.psi.JsonPsiUtil
 *  com.intellij.json.psi.JsonValue
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.psi.PsiElement
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.projectmgmt.ohos.signature.utils;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.projectmgmt.ohos.dialog.ProjectStructureDialog;
import com.huawei.deveco.projectmgmt.ohos.signature.common.ConfigConstant;
import com.huawei.deveco.projectmgmt.ohos.signature.common.OhosSignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.model.SigningConfigItem;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.DebugSignPathUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignFilePermissionUtil;
import com.huawei.deveco.projectmgmt.ohos.utils.CommonProjectUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig;
import com.huawei.deveco.projectmodel.ohos.util.PsiJsonFileUtil;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.json.psi.JsonArray;
import com.intellij.json.psi.JsonElement;
import com.intellij.json.psi.JsonObject;
import com.intellij.json.psi.JsonProperty;
import com.intellij.json.psi.JsonPsiUtil;
import com.intellij.json.psi.JsonValue;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.psi.PsiElement;
import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.stream.Collectors;
import org.apache.commons.lang3.StringUtils;

public class DebugSignConfigFuncUtil {
    public static final String DEBUG_NAME_PREFIX = "debug_";
    public static final String GET_UDID_SUCCESS_INFO = "udid of current device is :";
    private static final Logger LOG = Logger.getInstance(AutoSignPathUtil.class);
    private static final int MAX_DEVICE_ID = 100;
    private static final String DEBUG_PROFILE_TEMPLATE = "UnsgnedDebugProfileTemplate.json";
    private static final String DEBUG_DEFAULT_ALIAS = "openharmony application profile debug";
    private static final String PROFILE_OUTFILE = "-outFile";
    private static final String PRODUCTS_SIGNING_CONFIG = "signingConfig";

    private DebugSignConfigFuncUtil() {
    }

    public static void generateDebugSigning(String configName, String bundleName, String projectBaseName) throws SignException {
        AutoSignPathUtil.checkPathIsExist();
        String signTemplatePath = AutoSignPathUtil.getSignTemplatePath();
        String keyStorePath = DebugSignPathUtil.getDebugKeyStorePath(configName, bundleName, projectBaseName);
        String csrPath = DebugSignPathUtil.getDebugCsrPath(configName, bundleName, projectBaseName);
        String cerPath = DebugSignPathUtil.getDebugCertPath(configName, bundleName, projectBaseName);
        try {
            SignConfigFuncUtil.generateKeyFile(keyStorePath, signTemplatePath);
            SignConfigFuncUtil.generateCSRFile(csrPath, keyStorePath, signTemplatePath);
            SignConfigFuncUtil.generateCerFile(csrPath, cerPath, signTemplatePath);
            DebugSignConfigFuncUtil.generateDebugProfileFile(bundleName, configName, signTemplatePath, cerPath, projectBaseName);
        }
        catch (SignException signException) {
            LOG.warn(String.format(Locale.ENGLISH, "Failed to generate the debug signature.: %s", signException.getErrorMessage()));
        }
    }

    public static boolean genProjectModel(Project currentProject) {
        ProjectModel projectModel = CommonProjectUtil.getProjectModel(currentProject);
        if (!(projectModel instanceof HvigorProjectModelV2)) {
            LOG.info("load project structure error, cause:projectModel is null");
            return false;
        }
        HvigorProjectModelV2 projectModelV2 = (HvigorProjectModelV2)projectModel;
        SignConfigManager.getInstance().setProjectModel(projectModelV2);
        return true;
    }

    public static boolean reGenerateSign(String bundleName, OhosSigningConfig config) throws SignException {
        String storeFile = SignConfigFuncUtil.convertAbsolutePath(config.getMaterial().getStoreFile());
        String certPath = SignConfigFuncUtil.convertAbsolutePath(config.getMaterial().getCertpath());
        String profilePath = SignConfigFuncUtil.convertAbsolutePath(config.getMaterial().getProfile());
        if (!(new File(storeFile).exists() && new File(certPath).exists() && new File(profilePath).exists())) {
            return true;
        }
        List<String> udidList = DebugSignConfigFuncUtil.getOhosDevice();
        String profileContent = SignConfigFuncUtil.readFile(profilePath);
        for (String udid : udidList) {
            if (profileContent.contains(udid)) continue;
            return true;
        }
        String certificateContent = SignConfigFuncUtil.getCertificateFile(certPath);
        if (!profileContent.contains(bundleName) || !profileContent.contains(JSON.toJSONString((Object)certificateContent))) {
            return true;
        }
        return DebugSignConfigFuncUtil.checkCerFingerprint(storeFile, config.getMaterial().getStorePassword(), config.getMaterial().getKeyPassword(), config.getMaterial().getKeyAlias());
    }

    public static String genSigningConfigJson(String configName, String bundleName, String projectBaseName) {
        String storeFile = DebugSignPathUtil.getDebugKeyStorePath(configName, bundleName, projectBaseName);
        SigningConfigItem item = new SigningConfigItem(storeFile, SignConfigFuncUtil.getEncryptPassword(storeFile, ConfigConstant.KRY_STORE), "debugKey", DebugSignPathUtil.getDebugProfilePath(configName, bundleName, projectBaseName), DebugSignPathUtil.getDebugCertPath(configName, bundleName, projectBaseName), SignConfigFuncUtil.getEncryptPassword(storeFile, ConfigConstant.KRY_STORE));
        JSONObject configObject = new JSONObject();
        JSONObject configItemObject = new JSONObject();
        configItemObject.put((Object)"name", (Object)configName);
        configItemObject.put((Object)"bundleName", (Object)bundleName);
        configItemObject.put((Object)"material", JSON.toJSON((Object)item));
        JSONArray configArray = new JSONArray();
        configArray.add((Object)configItemObject);
        configObject.put((Object)"signingConfigs", (Object)configArray);
        return JSON.toJSONString((Object)configObject);
    }

    public static void modifyHotReloadSigningCft(JsonObject targetAppJsonObject, Project project, String configName, String bundleName) {
        String configItemJson = DebugSignConfigFuncUtil.genSigningConfigJson(configName, bundleName, AutoSignPathUtil.getProjectBaseName());
        JsonObject newJsonObject = PsiJsonFileUtil.createPsiJson5Object((Project)project, (String)"signingConfigs.json5", (String)configItemJson);
        JsonArray viewSigningJsonArray = PsiJsonFileUtil.getPsiJsonArray((JsonObject)newJsonObject, (String)"signingConfigs");
        if (viewSigningJsonArray == null) {
            return;
        }
        Optional<JsonArray> targetSigningJsonArrayOp = ProjectStructureDialog.getTargetJsonArray(targetAppJsonObject, project, "signingConfigs");
        if (targetSigningJsonArrayOp.isEmpty()) {
            return;
        }
        JsonArray targetSigningJsonArray = targetSigningJsonArrayOp.get();
        Map<String, JsonObject> targetSigningJsonObjectMap = ProjectStructureDialog.findTargetSigningJsonObjectMap(targetSigningJsonArray);
        List<JsonObject> initSigningJsonObjectList = DebugSignConfigFuncUtil.findInitialSigningJsonObjectList(viewSigningJsonArray);
        for (JsonObject initSigningJsonObject : initSigningJsonObjectList) {
            String signingName = PsiJsonFileUtil.getPsiJsonString((JsonObject)initSigningJsonObject, (String)"name");
            JsonObject viewMaterialJsonObject = PsiJsonFileUtil.getPsiJsonObject((JsonObject)initSigningJsonObject, (String)"material");
            if (StringUtil.isEmpty((String)signingName) || viewMaterialJsonObject == null) continue;
            JsonObject targetSigningJsonObject = targetSigningJsonObjectMap.get(signingName);
            if (targetSigningJsonObject == null) {
                PsiJsonFileUtil.addJsonElementToJsonArray((JsonArray)targetSigningJsonArray, (JsonElement)initSigningJsonObject, (Project)project);
                continue;
            }
            targetSigningJsonObject.replace((PsiElement)initSigningJsonObject);
            targetSigningJsonObjectMap.remove(signingName);
        }
    }

    public static void modifyHotReloadProducts(JsonObject targetAppJsonObject, Project project, String currentProductName, String signConfigName) {
        Optional<JsonArray> targetProjectsJsonArrayOp = ProjectStructureDialog.getTargetProductsJsonArray(targetAppJsonObject, project);
        if (targetProjectsJsonArrayOp.isEmpty()) {
            return;
        }
        for (JsonValue jsonValue : targetProjectsJsonArrayOp.get().getValueList()) {
            JsonObject jsonObject;
            String name;
            if (!(jsonValue instanceof JsonObject) || !StringUtil.isNotEmpty((String)(name = PsiJsonFileUtil.getPsiJsonString((JsonObject)(jsonObject = (JsonObject)jsonValue), (String)"name"))) || !name.equals(currentProductName)) continue;
            JsonProperty oriJsonProperty = jsonObject.findProperty(PRODUCTS_SIGNING_CONFIG);
            if (oriJsonProperty != null) {
                ProjectStructureDialog.replaceJsonProperty(jsonObject, PRODUCTS_SIGNING_CONFIG, project, signConfigName);
                break;
            }
            JsonObject newJsonObject = PsiJsonFileUtil.createPsiJson5Object((Project)project, (String)PRODUCTS_SIGNING_CONFIG, (String)String.format(Locale.ENGLISH, "{\"%1$s\":\"%2$s\"}", PRODUCTS_SIGNING_CONFIG, signConfigName));
            if (newJsonObject == null) {
                return;
            }
            JsonProperty newProperty = newJsonObject.findProperty(PRODUCTS_SIGNING_CONFIG);
            if (newProperty == null) {
                return;
            }
            JsonPsiUtil.addProperty((JsonObject)jsonObject, (JsonProperty)newProperty, (boolean)false);
            break;
        }
    }

    private static void generateDebugProfileFile(String bundleName, String configName, String signTemplatePath, String cerPath, String projectBaseName) throws SignException {
        if (!DebugSignConfigFuncUtil.validateGenDebugProfileFileParams(bundleName, configName, signTemplatePath, cerPath, projectBaseName)) {
            return;
        }
        SignConfigFuncUtil.writeProfileTemplateFile(bundleName, false, signTemplatePath + DEBUG_PROFILE_TEMPLATE, cerPath);
        String[] command = new String[]{AutoSignPathUtil.getJavaToolPath()};
        String[] params = OhosSignatureMgmtBundle.message("generate.debug.profile", new Object[0]).split(" ");
        ArrayList<String> paramsList = new ArrayList<String>(Arrays.asList(params));
        paramsList.add(DEBUG_DEFAULT_ALIAS);
        paramsList.add(PROFILE_OUTFILE);
        paramsList.add(AutoSignPathUtil.compatiblePathSpaces(DebugSignPathUtil.getDebugProfilePath(configName, bundleName, projectBaseName)));
        ArrayList<String> commandList = new ArrayList<String>(Arrays.asList(command));
        commandList.addAll(paramsList);
        ProcessBuilder processBuilder = new ProcessBuilder(commandList);
        processBuilder.directory(new File(signTemplatePath));
        LOG.info("AutoSign_generateDebugProfileFile");
        List<String> result = SignConfigFuncUtil.executeCommand(params, processBuilder);
        SignConfigFuncUtil.setErrorMessage(result);
        SignFilePermissionUtil.changeFilePermission(DebugSignPathUtil.getDebugProfilePath(configName, bundleName, projectBaseName));
    }

    private static boolean validateGenDebugProfileFileParams(String bundleName, String configName, String signTemplatePath, String cerPath, String projectBaseName) throws SignException {
        AutoSignPathUtil.validateBundleName(bundleName);
        AutoSignPathUtil.validateConfigName(configName);
        if (!AutoSignPathUtil.validateProjectBaseName(projectBaseName)) {
            return false;
        }
        if (!AutoSignPathUtil.validateFilePath(signTemplatePath)) {
            return false;
        }
        return AutoSignPathUtil.validateFilePath(cerPath);
    }

    public static void modifyDebugProfileTemplate(JSONObject tempJsonObject, boolean isRelease) throws SignException {
        if (isRelease) {
            return;
        }
        JSONObject jsonDebugInfo = tempJsonObject.getJSONObject("debug-info");
        if (jsonDebugInfo == null) {
            throw new SignException(1104, "");
        }
        JSONArray deviceIdsArray = jsonDebugInfo.getJSONArray("device-ids");
        List<String> udidList = DebugSignConfigFuncUtil.getOhosDevice();
        ArrayList<String> deviceList = JSONArray.parseArray((String)deviceIdsArray.toJSONString(new JSONWriter.Feature[0]), String.class);
        if (deviceIdsArray.size() >= 100) {
            deviceList = new ArrayList<String>();
            LOG.info(String.format(Locale.ROOT, "A maximum of 100 devices can be added, clear historical device-ids data in UnsgnedDebugProfileTemplate.json.", new Object[0]));
        }
        deviceList.addAll(udidList);
        deviceIdsArray.clear();
        deviceIdsArray.addAll((Collection)deviceList.stream().distinct().collect(Collectors.toList()));
    }

    public static List<JsonObject> findInitialSigningJsonObjectList(JsonArray targetSigningJsonArray) {
        ArrayList<JsonObject> viewSigningJsonObjectList = new ArrayList<JsonObject>();
        for (JsonValue jsonValue : targetSigningJsonArray.getValueList()) {
            if (!(jsonValue instanceof JsonObject)) continue;
            JsonObject jsonObject = (JsonObject)jsonValue;
            PsiJsonFileUtil.deleteJsonPsiElement((JsonElement)jsonObject.findProperty("bundleName"));
            viewSigningJsonObjectList.add(jsonObject);
        }
        return viewSigningJsonObjectList;
    }

    private static List<String> getOhosDevice() throws SignException {
        String sdkPath = DebugSignPathUtil.getHdcFile();
        return DebugSignConfigFuncUtil.getOhosDeviceUdid(DebugSignConfigFuncUtil.checkOhosDevice(sdkPath), sdkPath);
    }

    private static List<String> checkOhosDevice(String sdkPath) throws SignException {
        if (!AutoSignPathUtil.validateFilePath(sdkPath)) {
            return Collections.emptyList();
        }
        String[] command = new String[]{sdkPath};
        String[] params = OhosSignatureMgmtBundle.message("std_hdc.list.targets", new Object[0]).split(" ");
        ArrayList<String> commandList = new ArrayList<String>(Arrays.asList(command));
        commandList.addAll(Arrays.asList(params));
        ProcessBuilder processBuilder = new ProcessBuilder(commandList);
        LOG.info("AutoSign_checkOhosDevice");
        List<String> deviceList = SignConfigFuncUtil.executeCommand(new String[commandList.size()], processBuilder);
        if (deviceList.isEmpty() || deviceList.toString().contains("Empty")) {
            throw new SignException(1105, "");
        }
        return deviceList;
    }

    private static List<String> getOhosDeviceUdid(List<String> deviceList, String sdkPath) throws SignException {
        String[] command = new String[]{sdkPath};
        ArrayList<String> udidList = new ArrayList<String>();
        for (String deviceId : deviceList) {
            if (!AutoSignPathUtil.validateDeviceId(deviceId)) {
                LOG.warn(String.format(Locale.ENGLISH, "Invalid deviceId: %s", deviceId));
                continue;
            }
            String[] params = OhosSignatureMgmtBundle.message("std_hdc.get.udid", deviceId).split(" ");
            ArrayList<String> commandList = new ArrayList<String>(Arrays.asList(command));
            commandList.addAll(Arrays.asList(params));
            ProcessBuilder processBuilder = new ProcessBuilder(commandList);
            LOG.info("AutoSign_getOhosDeviceUdid");
            List<String> result = SignConfigFuncUtil.executeCommand(params, processBuilder);
            int udidIndex = result.indexOf(GET_UDID_SUCCESS_INFO);
            if (result.isEmpty() || udidIndex < 0 || result.size() <= udidIndex + 1) continue;
            udidList.add(result.get(udidIndex + 1));
        }
        if (udidList.isEmpty()) {
            throw new SignException(1105, "");
        }
        return udidList;
    }

    public static boolean checkCerFingerprint(String storeFile, String storePass, String keyPass, String alias) {
        String storePassword = SignConfigFuncUtil.getDecryptStorePassword(storeFile, storePass);
        if (StringUtils.isEmpty((CharSequence)storePassword) || StringUtils.isEmpty((CharSequence)SignConfigFuncUtil.getDecryptStorePassword(storeFile, keyPass))) {
            return true;
        }
        return DebugSignConfigFuncUtil.executeCerFingerprint(storeFile, storePassword, alias);
    }

    public static boolean executeCerFingerprint(String storeFile, String storePassword, String alias) {
        if (!AutoSignPathUtil.validateFilePath(storeFile) || !AutoSignPathUtil.validatePassword(storePassword)) {
            return true;
        }
        ProcessBuilder processBuilder = new ProcessBuilder(AutoSignPathUtil.getKeyToolPath(), "-list", "-v", "-keystore", SignConfigFuncUtil.convertAbsolutePath(storeFile), "-storepass", storePassword);
        List<String> result = SignConfigFuncUtil.executeCommand(new String[0], processBuilder);
        return result.isEmpty() || result.toString().contains("Exception") || !result.toString().contains(alias.toLowerCase(Locale.ENGLISH));
    }
}

