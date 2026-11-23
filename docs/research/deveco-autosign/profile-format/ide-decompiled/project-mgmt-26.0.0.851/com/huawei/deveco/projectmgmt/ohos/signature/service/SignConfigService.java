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
 *  com.google.gson.Gson
 *  com.huawei.ace.language.psi.JavaScriptKey
 *  com.huawei.ace.language.psi.JavaScriptObjectKeyValue
 *  com.huawei.ace.language.psi.JavaScriptPropertyDefinition
 *  com.huawei.ace.language.psi.impl.JavaScriptExportDefaultAssignmentImpl
 *  com.huawei.ace.language.psi.impl.JavaScriptObjectLiteralImpl
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.util.PsiJsonFileUtil
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.json.psi.JsonObject
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.DataKey
 *  com.intellij.openapi.application.ReadAction
 *  com.intellij.openapi.command.WriteCommandAction
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.fileEditor.FileDocumentManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.util.text.Strings
 *  com.intellij.openapi.vfs.VfsUtil
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.psi.PsiElement
 *  com.intellij.psi.PsiFile
 *  com.intellij.psi.PsiManager
 *  org.apache.commons.lang3.StringUtils
 *  org.cef.callback.CefQueryCallback
 */
package com.huawei.deveco.projectmgmt.ohos.signature.service;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.alibaba.fastjson2.JSONWriter;
import com.google.gson.Gson;
import com.huawei.ace.language.psi.JavaScriptKey;
import com.huawei.ace.language.psi.JavaScriptObjectKeyValue;
import com.huawei.ace.language.psi.JavaScriptPropertyDefinition;
import com.huawei.ace.language.psi.impl.JavaScriptExportDefaultAssignmentImpl;
import com.huawei.ace.language.psi.impl.JavaScriptObjectLiteralImpl;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.model.SigningConfigItem;
import com.huawei.deveco.projectmgmt.ohos.signature.model.SigningConfigsReq;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.DebugSignConfigFuncUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignTraceUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SigningConfigsReqConvertUtil;
import com.huawei.deveco.projectmgmt.ohos.utils.StringNormalizer;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.huawei.deveco.projectmodel.ohos.util.PsiJsonFileUtil;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.json.psi.JsonObject;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.DataKey;
import com.intellij.openapi.application.ReadAction;
import com.intellij.openapi.command.WriteCommandAction;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.fileEditor.FileDocumentManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.util.text.Strings;
import com.intellij.openapi.vfs.VfsUtil;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.psi.PsiElement;
import com.intellij.psi.PsiFile;
import com.intellij.psi.PsiManager;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.OpenOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.security.NoSuchAlgorithmException;
import java.security.PublicKey;
import java.security.cert.Certificate;
import java.security.cert.CertificateException;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.apache.commons.lang3.StringUtils;
import org.cef.callback.CefQueryCallback;

public class SignConfigService {
    private static final Logger LOG = Logger.getInstance(SignConfigService.class);
    private static final Pattern CERTIFICATE_PATTERN = Pattern.compile("-----BEGIN CERTIFICATE-----[\\s\\S]*?-----END CERTIFICATE-----");
    private static final Pattern BUNDLENAME_PATTERN = Pattern.compile("\"bundle-name\"\\s*:\\s*\"([^\"]+)\"");
    private static final String KEY_PROJECT = "project";
    private static final String KEY_APP = "app";
    private static final String KEY_CONFIG_NAMES = "configNames";
    private static final String KEY_ERROR_MESSAGE = "errorMessage";
    private static final String KEY_IS_AUTO_SIGN = "isAutoSign";
    private static final int ERROR_CODE_ORIGINAL_CONFIG_INVALID = 2;
    private static final int ERROR_CODE_NEW_CONFIG_INVALID = 3;

    public static JSONObject getSigningConfigsInfo(HvigorProjectModelV2<?> projectModel) {
        JSONObject signingConfigsInfo = new JSONObject();
        signingConfigsInfo.put((Object)"signingConfigs", SignConfigService.getConfigTableList(projectModel));
        signingConfigsInfo.put((Object)"changedNames", new ArrayList());
        return signingConfigsInfo;
    }

    public static List<SigningConfigsReq> getConfigTableList(HvigorProjectModelV2<?> projectModel) {
        ArrayList<SigningConfigsReq> signingConfigsReqList = new ArrayList<SigningConfigsReq>();
        SignConfigManager.getInstance().getRepeatKey().clear();
        if (!projectModel.getSigningConfigList().isEmpty()) {
            HashSet<String> configNameList = new HashSet<String>();
            for (OhosSigningConfig config : projectModel.getSigningConfigList()) {
                SigningConfigsReq signingConfigsReq;
                if (!configNameList.isEmpty() && configNameList.contains(config.getName()) || (signingConfigsReq = SigningConfigsReqConvertUtil.toSigningConfigsReq(config, projectModel.getBundleName())) == null) continue;
                configNameList.add(config.getName());
                signingConfigsReqList.add(signingConfigsReq);
            }
        }
        LOG.info("AutoSign_getConfigTableList");
        return signingConfigsReqList;
    }

    public static String getLoadSignConfigData(String data) throws SignException {
        JSONObject loadObject = SignConfigService.parseProcess(data);
        if (loadObject == null || loadObject.isEmpty()) {
            LOG.warn("Failed to parse data.");
            return "";
        }
        String bundleName = SignConfigService.getPageBundleName(data);
        if (StringUtil.isEmpty((String)bundleName)) {
            throw new SignException(1103, "");
        }
        Object configNameObject = loadObject.get("configName");
        String configName = configNameObject != null ? configNameObject.toString() : "";
        SignConfigFuncUtil.generateSigningConfigs(bundleName, configName);
        String storePath = AutoSignPathUtil.getKeyStorePath(configName);
        String key = SignConfigFuncUtil.getKey(storePath);
        SigningConfigItem item = new SigningConfigItem(storePath, key, "debugKey", AutoSignPathUtil.getReleaseProfilePath(configName), AutoSignPathUtil.getCertPath(configName), key);
        JSONObject configObject = new JSONObject();
        configObject.put((Object)"name", (Object)configName);
        configObject.put((Object)"bundleName", (Object)bundleName);
        configObject.put((Object)"material", JSON.toJSON((Object)item));
        LOG.info(String.format(Locale.ENGLISH, "AutoSign_getLoadSignConfigData", new Object[0]));
        return JSON.toJSONString((Object)configObject);
    }

    public static String checkHvigorFileContainSigningConfig(ProjectModel projectModel) {
        PsiElement[] tsFileChildRens;
        VirtualFile hvigorTsfile = VfsUtil.findFile((Path)Path.of(ProjectUtil.getProjectPath((ProjectModel)projectModel), "hvigorfile.ts"), (boolean)true);
        if (hvigorTsfile == null) {
            return "false";
        }
        PsiFile hvigorPsiFile = (PsiFile)ReadAction.compute(() -> PsiManager.getInstance((Project)projectModel.getProject()).findFile(hvigorTsfile));
        if (hvigorPsiFile == null) {
            return "false";
        }
        for (PsiElement tsFileChild : tsFileChildRens = (PsiElement[])ReadAction.compute(() -> ((PsiFile)hvigorPsiFile).getChildren())) {
            PsiElement fileChildNode = (PsiElement)ReadAction.compute(() -> ((PsiElement)tsFileChild).getLastChild());
            if (!(fileChildNode instanceof JavaScriptExportDefaultAssignmentImpl)) continue;
            JavaScriptExportDefaultAssignmentImpl tsDefaultContent = (JavaScriptExportDefaultAssignmentImpl)fileChildNode;
            PsiElement underExportDefaultNode = (PsiElement)ReadAction.compute(() -> ((JavaScriptExportDefaultAssignmentImpl)tsDefaultContent).getLastChild());
            PsiElement underConfigNode = SignConfigService.searchJSNodeExistAndGetChildrenNode(underExportDefaultNode, "config");
            PsiElement underOhosNode = SignConfigService.searchJSNodeExistAndGetChildrenNode(underConfigNode, "ohos");
            PsiElement underOverridesNode = SignConfigService.searchJSNodeExistAndGetChildrenNode(underOhosNode, "overrides");
            PsiElement underSigningConfigNode = SignConfigService.searchJSNodeExistAndGetChildrenNode(underOverridesNode, "signingConfig");
            if (underSigningConfigNode == null) continue;
            return "true";
        }
        return "false";
    }

    private static PsiElement searchJSNodeExistAndGetChildrenNode(PsiElement node, String content) {
        if (node == null) {
            return null;
        }
        if (!(node instanceof JavaScriptObjectLiteralImpl)) {
            return null;
        }
        JavaScriptObjectLiteralImpl jsObjectNode = (JavaScriptObjectLiteralImpl)node;
        for (JavaScriptPropertyDefinition childNode : jsObjectNode.getPropertyDefinitionList()) {
            PsiElement targetNode = SignConfigService.searchTextNode(childNode, content);
            if (targetNode == null) continue;
            return targetNode;
        }
        return null;
    }

    private static PsiElement searchTextNode(JavaScriptPropertyDefinition child, String content) {
        if (child == null || child.getObjectKeyValue() == null) {
            return null;
        }
        JavaScriptObjectKeyValue nodeKeyValue = child.getObjectKeyValue();
        String childContent = (String)ReadAction.compute(() -> ((JavaScriptKey)child.getObjectKeyValue().getKey()).getText());
        if (childContent == null || !childContent.equals(content)) {
            return null;
        }
        return (PsiElement)ReadAction.compute(() -> ((JavaScriptObjectKeyValue)nodeKeyValue).getLastChild());
    }

    public static String getPageBundleName(String data) {
        JSONObject loadObject = SignConfigService.parseProcess(data);
        if (loadObject == null || loadObject.isEmpty() || loadObject.get("bundleName") == null) {
            return "";
        }
        return loadObject.get("bundleName").toString();
    }

    private static JSONObject buildVerifySignConfigsFailureResponse(List<SignConfigVerifyFailureResult> results) {
        ArrayList<String> existsEmptyConfigNames = new ArrayList<String>();
        SignConfigVerifyFailureResult fallback = null;
        for (SignConfigVerifyFailureResult result : results) {
            if (result.failureType == SignConfigVerifyFailureResult.FailureType.EXISTS_EMPTY_ITEM) {
                existsEmptyConfigNames.add(result.configName);
                continue;
            }
            if (fallback != null) continue;
            fallback = result;
        }
        JSONObject response = new JSONObject();
        JSONArray configNameJSONArray = new JSONArray();
        if (!existsEmptyConfigNames.isEmpty()) {
            configNameJSONArray.addAll(existsEmptyConfigNames);
            response.put((Object)KEY_CONFIG_NAMES, (Object)configNameJSONArray);
            response.put((Object)KEY_ERROR_MESSAGE, (Object)ProjectMgmtBundle.message("auto.sign.verify.items", new Object[0]));
            return response;
        }
        if (fallback != null) {
            configNameJSONArray.add((Object)fallback.configName);
            response.put((Object)KEY_CONFIG_NAMES, (Object)configNameJSONArray);
            response.put((Object)KEY_ERROR_MESSAGE, (Object)fallback.errorMessage);
            if (fallback.field != null) {
                response.put((Object)"field", (Object)fallback.field);
            }
            return response;
        }
        return null;
    }

    public static boolean verifySignConfigItems(String data, CefQueryCallback callback) {
        JSONObject signConfigObject = SignConfigService.parseProcess(data);
        if (signConfigObject.isEmpty() || signConfigObject.getJSONObject(KEY_PROJECT) == null) {
            callback.failure(1, ProjectMgmtBundle.message("store.file.exist.error", "default"));
            return true;
        }
        JSONArray contentJson = Optional.ofNullable(signConfigObject.getJSONObject(KEY_PROJECT)).map(projectObject -> projectObject.getJSONObject("signingConfigsInfo")).map(configInfoObject -> configInfoObject.getJSONArray("signingConfigs")).orElse(new JSONArray());
        List changedNames = Optional.ofNullable(signConfigObject.getJSONObject(KEY_PROJECT)).map(projectObject -> projectObject.getJSONObject("signingConfigsInfo")).map(configInfoObject -> configInfoObject.getJSONArray("changedNames")).map(changedNamesArray -> changedNamesArray.toJavaList(String.class, new JSONReader.Feature[0])).orElse(new ArrayList());
        ArrayList<SignConfigVerifyFailureResult> originalCheckResults = new ArrayList<SignConfigVerifyFailureResult>();
        ArrayList<SignConfigVerifyFailureResult> newCheckResults = new ArrayList<SignConfigVerifyFailureResult>();
        contentJson.stream().filter(item -> item instanceof JSONObject).map(item -> (JSONObject)item).filter(itemObject -> changedNames.contains(itemObject.getString("name"))).forEach(itemObject -> SignConfigService.checkSigningItem(itemObject, originalCheckResults, newCheckResults));
        JSONObject originalResponse = SignConfigService.buildVerifySignConfigsFailureResponse(originalCheckResults);
        if (originalResponse != null) {
            callback.failure(2, originalResponse.toJSONString(new JSONWriter.Feature[0]));
            return true;
        }
        JSONObject newResponse = SignConfigService.buildVerifySignConfigsFailureResponse(newCheckResults);
        if (newResponse != null) {
            callback.failure(3, newResponse.toJSONString(new JSONWriter.Feature[0]));
            return true;
        }
        callback.success("");
        return false;
    }

    private static void checkSigningItem(JSONObject itemObject, List<SignConfigVerifyFailureResult> originalCheckResults, List<SignConfigVerifyFailureResult> newCheckResults) {
        String checkMessage;
        String configName;
        if (itemObject.get("material") == null) {
            return;
        }
        SigningConfigItem signingConfigItem = (SigningConfigItem)new Gson().fromJson(itemObject.get("material").toString(), SigningConfigItem.class);
        int checkResult = SignConfigService.checkSignEmpty(signingConfigItem);
        String string = configName = itemObject.get("name") == null ? "" : itemObject.get("name").toString();
        if (2 == checkResult) {
            originalCheckResults.add(new SignConfigVerifyFailureResult(SignConfigVerifyFailureResult.FailureType.EXISTS_EMPTY_ITEM, configName, null));
        }
        if (0 != checkResult && StringUtil.isNotEmpty((String)(checkMessage = SignConfigService.checkIsExistsPath(signingConfigItem)))) {
            originalCheckResults.add(new SignConfigVerifyFailureResult(SignConfigVerifyFailureResult.FailureType.PATH_NOT_EXISTS, configName, checkMessage));
        }
        if (1 == checkResult) {
            boolean isAutoSign;
            SignConfigVerifyFailureResult failureResult = SignConfigService.checkEncryptPassword(signingConfigItem, configName);
            if (failureResult != null) {
                originalCheckResults.add(failureResult);
            }
            if (!(isAutoSign = Optional.ofNullable(itemObject.getBoolean(KEY_IS_AUTO_SIGN)).orElse(false).booleanValue())) {
                SignConfigService.validateSigningConfigFiles(signingConfigItem, configName, newCheckResults);
                String bundleName = itemObject.getString("bundleName");
                SignConfigService.validateProfileBundleNameMatch(signingConfigItem.getProfile(), bundleName, configName, newCheckResults);
            }
        }
    }

    private static SignConfigVerifyFailureResult checkEncryptPassword(SigningConfigItem item, String configName) {
        String encryptStorePassword = SignConfigFuncUtil.getEncryptPassword(item.getStoreFile(), item.getStorePassword());
        String encryptKeyPassword = SignConfigFuncUtil.getEncryptPassword(item.getStoreFile(), item.getKeyPassword());
        if (StringUtil.isNotEmpty((String)encryptStorePassword) && StringUtil.isNotEmpty((String)encryptKeyPassword)) {
            return null;
        }
        return new SignConfigVerifyFailureResult(SignConfigVerifyFailureResult.FailureType.PASS_WORD_ENCRYPT_FAILED, configName, ProjectMgmtBundle.message("sign.password.encrypt.fail.tooltip", new Object[0]));
    }

    public static String getCerFingerprint(String data) {
        JSONObject loadObject = SignConfigService.parseProcess(data);
        if (loadObject == null || loadObject.isEmpty() || loadObject.get("storeFile") == null || loadObject.get("storePassword") == null) {
            return "";
        }
        String storeFile = loadObject.get("storeFile").toString();
        String storePassword = loadObject.get("storePassword").toString();
        String keyAlias = loadObject.get("keyAlias").toString();
        if (!AutoSignPathUtil.validateFilePath(storeFile) || !AutoSignPathUtil.validatePassword(storePassword)) {
            return "";
        }
        ProcessBuilder processBuilder = new ProcessBuilder(AutoSignPathUtil.getKeyToolPath(), "-list", "-v", "-keystore", SignConfigFuncUtil.convertAbsolutePath(storeFile), "-storepass", storePassword);
        List<String> result = SignConfigFuncUtil.executeCommand(new String[0], processBuilder);
        if (!result.isEmpty() && !result.toString().contains("Exception")) {
            boolean isFind = false;
            for (String content : result) {
                if (content.contains(keyAlias.toLowerCase(Locale.ENGLISH))) {
                    isFind = true;
                }
                if (!isFind || !content.contains("SHA256:")) continue;
                return content.substring(content.indexOf(":") + 1).trim();
            }
        }
        return "";
    }

    public static String chooseDirRespond(String data, String path) {
        HashMap<String, String> jsonObject = new HashMap<String, String>();
        jsonObject.put(data, path);
        return JSON.toJSONString(jsonObject);
    }

    public static int checkSignEmpty(SigningConfigItem signingConfigItem) {
        boolean hasValue;
        boolean isEmpty = StringUtil.isEmpty((String)signingConfigItem.getStoreFile()) && StringUtil.isEmpty((String)signingConfigItem.getStorePassword()) && StringUtil.isEmpty((String)signingConfigItem.getKeyAlias());
        boolean bl = hasValue = StringUtil.isNotEmpty((String)signingConfigItem.getStoreFile()) && StringUtil.isNotEmpty((String)signingConfigItem.getStorePassword()) && StringUtil.isNotEmpty((String)signingConfigItem.getKeyAlias());
        if (isEmpty && StringUtil.isEmpty((String)signingConfigItem.getProfile()) && StringUtil.isEmpty((String)signingConfigItem.getCertpath()) && StringUtil.isEmpty((String)signingConfigItem.getKeyPassword())) {
            return 0;
        }
        if (hasValue && StringUtil.isNotEmpty((String)signingConfigItem.getProfile()) && StringUtil.isNotEmpty((String)signingConfigItem.getCertpath()) && StringUtil.isNotEmpty((String)signingConfigItem.getKeyPassword())) {
            return 1;
        }
        return 2;
    }

    private static String checkIsExistsPath(SigningConfigItem signingConfigItem) {
        String storeFileMessage = SignConfigService.checkPath(signingConfigItem.getStoreFile(), ProjectMgmtBundle.message("store.file.exist.error", new Object[0]));
        if (StringUtil.isNotEmpty((String)storeFileMessage)) {
            return storeFileMessage;
        }
        String profileFileMessage = SignConfigService.checkPath(signingConfigItem.getProfile(), ProjectMgmtBundle.message("profile.file.exist.error", new Object[0]));
        if (StringUtil.isNotEmpty((String)profileFileMessage)) {
            return profileFileMessage;
        }
        String certPathMessage = SignConfigService.checkPath(signingConfigItem.getCertpath(), ProjectMgmtBundle.message("certpath.file.exist.error", new Object[0]));
        if (StringUtil.isNotEmpty((String)certPathMessage)) {
            return certPathMessage;
        }
        return "";
    }

    private static String checkPath(String keyStorePath, String message) {
        String normalizesPath = StringNormalizer.normalize(keyStorePath);
        File keyStoreFile = new File(SignConfigFuncUtil.convertAbsolutePath(normalizesPath));
        if (!keyStoreFile.exists()) {
            return message;
        }
        return "";
    }

    private static JSONObject parseProcess(String jsonContent) {
        try {
            return JSONObject.parseObject((String)jsonContent);
        }
        catch (JSONException e) {
            LOG.info("Failed to parse data.");
            return new JSONObject();
        }
    }

    public static void setShowSigningConfigs(AnActionEvent anActionEvent) {
        Object target = anActionEvent.getData(DataKey.create((String)"target"));
        if ("SIGNATURE".equals(target)) {
            SignConfigManager.getInstance().setShowSigningConfigs(true);
        }
    }

    public static boolean isDebugSigningExists(Project currentProject, String bundleName, String signingConfig) {
        if (StringUtils.isEmpty((CharSequence)bundleName) || StringUtils.isEmpty((CharSequence)signingConfig)) {
            return false;
        }
        if (!DebugSignConfigFuncUtil.genProjectModel(currentProject) || SignConfigManager.getInstance().getProjectModel() == null) {
            return false;
        }
        for (OhosSigningConfig config : SignConfigManager.getInstance().getProjectModel().getSigningConfigList()) {
            if (config.getMaterial() == null || config.getName() == null || !signingConfig.equals(config.getName()) || StringUtils.isNotEmpty((CharSequence)config.getBundleName()) && !bundleName.equals(config.getBundleName())) continue;
            try {
                if (DebugSignConfigFuncUtil.reGenerateSign(bundleName, config)) continue;
                return true;
            }
            catch (SignException e) {
                LOG.info(String.format(Locale.ENGLISH, "Failed to check the debug signature.: %s", e.getErrorMessage()));
                return false;
            }
        }
        return false;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static String generateDebugSigningConfigs(Project currentProject, String bundleName, String currentProductName) {
        if (Strings.isEmpty((String)currentProductName) || Strings.isEmpty((String)bundleName) || !DebugSignConfigFuncUtil.genProjectModel(currentProject)) {
            return ProjectMgmtBundle.message("auto.debug.sign.invalid.input", new Object[0]);
        }
        String configName = AutoSignPathUtil.base64EncodedHashValue("debug_" + currentProductName).replace("=", "").replace("-", "").replace("_", "");
        String errorMessage = "";
        long startTime = System.currentTimeMillis();
        try {
            DebugSignConfigFuncUtil.generateDebugSigning(configName, bundleName, AutoSignPathUtil.getProjectBaseName());
        }
        catch (SignException e) {
            LOG.info(String.format(Locale.ENGLISH, "Failed to generate the debug signature.: %s", e.getErrorMessage()));
            errorMessage = e.getErrorMessage();
            String string = e.getErrorMessage();
            return string;
        }
        finally {
            SignTraceUtil.debugSignTrace(errorMessage, System.currentTimeMillis() - startTime, currentProject);
        }
        WriteCommandAction.runWriteCommandAction((Project)currentProject, () -> {
            JsonObject targetBuildProfileJsonObject = PsiJsonFileUtil.findPsiFileJsonObject((Project)currentProject, (Path)Paths.get(ProjectUtil.getProjectPath((Project)currentProject), "build-profile.json5"));
            if (targetBuildProfileJsonObject == null) {
                return;
            }
            JsonObject buildProfileJson5Object = PsiJsonFileUtil.getPsiJsonObject((JsonObject)targetBuildProfileJsonObject, (String)KEY_APP);
            DebugSignConfigFuncUtil.modifyHotReloadSigningCft(buildProfileJson5Object, currentProject, configName, bundleName);
            DebugSignConfigFuncUtil.modifyHotReloadProducts(buildProfileJson5Object, currentProject, currentProductName, configName);
            FileDocumentManager.getInstance().saveAllDocuments();
        });
        return "";
    }

    private static void validateSigningConfigFiles(SigningConfigItem signingConfigItem, String configName, List<SignConfigVerifyFailureResult> checkResults) {
        String storeFile = SignConfigFuncUtil.convertAbsolutePath(signingConfigItem.getStoreFile());
        String storePassword = signingConfigItem.getStorePassword();
        String keyAlias = signingConfigItem.getKeyAlias();
        String keyPassword = signingConfigItem.getKeyPassword();
        String certPath = SignConfigFuncUtil.convertAbsolutePath(signingConfigItem.getCertpath());
        String profilePath = SignConfigFuncUtil.convertAbsolutePath(signingConfigItem.getProfile());
        if (StringUtil.isEmpty((String)storeFile) || StringUtil.isEmpty((String)storePassword) || StringUtil.isEmpty((String)keyAlias) || StringUtil.isEmpty((String)keyPassword) || StringUtil.isEmpty((String)certPath) || StringUtil.isEmpty((String)profilePath)) {
            return;
        }
        boolean certExists = new File(certPath).exists();
        boolean profileExists = new File(profilePath).exists();
        if (!certExists || !profileExists) {
            LOG.warn("Signing config file not found: certPath=" + certPath + ", exists=" + certExists + ", profilePath=" + profilePath + ", exists=" + profileExists);
            return;
        }
        SignConfigService.validateP12PasswordMatch(new P12PasswordMatchParams(storeFile, storePassword, keyAlias, keyPassword, configName, checkResults));
        SignConfigService.validateCertAndP12Match(new CertP12MatchParams(certPath, storeFile, storePassword, keyAlias, configName, checkResults));
        SignConfigService.validateProfileAndCertMatch(profilePath, certPath, configName, checkResults);
    }

    private static void validateP12PasswordMatch(P12PasswordMatchParams params) {
        File p12File = new File(SignConfigFuncUtil.convertAbsolutePath(params.storeFile()));
        if (!p12File.exists()) {
            LOG.warn(String.format(Locale.ENGLISH, "P12 file not found: %s", params.storeFile()));
            return;
        }
        if (!SignConfigFuncUtil.validateStorePassword(params.storeFile(), params.storePassword())) {
            params.checkResults().add(new SignConfigVerifyFailureResult(SignConfigVerifyFailureResult.FailureType.P12_PASSWORD_MISMATCH, params.configName(), ProjectMgmtBundle.message("sign.config.store.password.mismatch", new Object[0]), "material.storePassword"));
            return;
        }
        if (!SignConfigFuncUtil.validateAlias(params.storeFile(), params.storePassword(), params.keyAlias())) {
            params.checkResults().add(new SignConfigVerifyFailureResult(SignConfigVerifyFailureResult.FailureType.P12_PASSWORD_MISMATCH, params.configName(), ProjectMgmtBundle.message("sign.config.alias.not.exist", params.keyAlias()), "material.keyAlias"));
            return;
        }
        if (!SignConfigFuncUtil.validateAliasPassword(params.storeFile(), params.storePassword(), params.keyAlias(), params.keyPassword())) {
            params.checkResults().add(new SignConfigVerifyFailureResult(SignConfigVerifyFailureResult.FailureType.P12_PASSWORD_MISMATCH, params.configName(), ProjectMgmtBundle.message("sign.config.key.password.mismatch", new Object[0]), "material.keyPassword"));
        }
    }

    public static void validateCertAndP12Match(CertP12MatchParams params) {
        String certPath = params.certPath;
        File cerFile = new File(SignConfigFuncUtil.convertAbsolutePath(certPath));
        if (!cerFile.exists()) {
            LOG.warn(String.format(Locale.ENGLISH, "Certificate file not found: %s", certPath));
            return;
        }
        try {
            KeyStore keyStore = SignConfigFuncUtil.loadKeyStore(params.storeFile, params.storePassword);
            Certificate p12Cert = keyStore.getCertificate(params.keyAlias);
            if (p12Cert == null) {
                LOG.warn(String.format(Locale.ENGLISH, "Certificate not found for alias: %s in store: %s", params.keyAlias(), params.storeFile()));
                return;
            }
            PublicKey p12PublicKey = p12Cert.getPublicKey();
            if (p12PublicKey == null) {
                LOG.warn(String.format(Locale.ENGLISH, "PublicKey is null for alias: %s in store: %s", params.keyAlias(), params.storeFile()));
                return;
            }
            String cerFileContent = SignConfigService.getLocalFileContent(SignConfigFuncUtil.convertAbsolutePath(certPath));
            Matcher matcher = CERTIFICATE_PATTERN.matcher(cerFileContent);
            ArrayList<X509Certificate> x509CertificateChain = new ArrayList<X509Certificate>();
            while (matcher.find()) {
                X509Certificate certificate = SignConfigFuncUtil.decodeBase64ToX509Certificate(matcher.group());
                x509CertificateChain.add(certificate);
            }
            X509Certificate matchedCert = x509CertificateChain.stream().filter(cer -> cer.getPublicKey().equals(p12PublicKey)).findFirst().orElse(null);
            if (matchedCert == null) {
                SignConfigService.addFail(params.checkResults, params.configName);
            }
        }
        catch (IOException | IllegalStateException | KeyStoreException | NoSuchAlgorithmException | CertificateException exception) {
            LOG.warn("Failed to validate cert and p12 match", (Throwable)exception);
            SignConfigService.addFail(params.checkResults, params.configName);
        }
    }

    private static void addFail(List<SignConfigVerifyFailureResult> checkResults, String configName) {
        checkResults.add(new SignConfigVerifyFailureResult(SignConfigVerifyFailureResult.FailureType.CERT_P12_MISMATCH, configName, ProjectMgmtBundle.message("sign.config.cert.p12.mismatch", new Object[0]), "material.certpath"));
    }

    private static void validateProfileAndCertMatch(String profilePath, String certPath, String configName, List<SignConfigVerifyFailureResult> checkResults) {
        File profileFile = new File(SignConfigFuncUtil.convertAbsolutePath(profilePath));
        File certFile = new File(SignConfigFuncUtil.convertAbsolutePath(certPath));
        if (!profileFile.exists() || !certFile.exists()) {
            return;
        }
        boolean isMatch = SignConfigService.isCertInP7B(profilePath, certPath);
        if (!isMatch) {
            checkResults.add(new SignConfigVerifyFailureResult(SignConfigVerifyFailureResult.FailureType.PROFILE_CERT_MISMATCH, configName, ProjectMgmtBundle.message("sign.config.profile.cert.mismatch", new Object[0]), "material.profile"));
        }
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private static boolean isCertInP7B(String p7bPath, String cerPath) {
        try (FileInputStream cerStream = new FileInputStream(cerPath);){
            CertificateFactory factory = CertificateFactory.getInstance("X.509");
            Collection<? extends Certificate> certs = factory.generateCertificates(cerStream);
            String p7bContent = SignConfigService.getLocalFileContent(p7bPath);
            Matcher matcher = CERTIFICATE_PATTERN.matcher(p7bContent);
            while (matcher.find()) {
                X509Certificate certificate = SignConfigFuncUtil.decodeBase64ToX509Certificate(matcher.group().replace("\\n", "\n"));
                if (!certs.contains(certificate)) continue;
                boolean bl = true;
                return bl;
            }
            boolean bl = false;
            return bl;
        }
        catch (CertificateException exception) {
            LOG.warn("Failed to parse cert: " + exception.getMessage());
            return false;
        }
        catch (IOException exception) {
            LOG.warn("Failed to read file: " + exception.getMessage());
        }
        return false;
    }

    /*
     * Enabled aggressive exception aggregation
     */
    public static String getLocalFileContent(String filePath) {
        File file = new File(filePath);
        if (!file.exists()) {
            return "";
        }
        try (InputStreamReader reader = new InputStreamReader(Files.newInputStream(file.toPath(), new OpenOption[0]), StandardCharsets.UTF_8);){
            String string;
            try (BufferedReader bufferedReader = new BufferedReader(reader);){
                StringBuilder stringBuilder = new StringBuilder();
                String line = bufferedReader.readLine();
                while (line != null) {
                    stringBuilder.append(line).append(System.lineSeparator());
                    line = bufferedReader.readLine();
                }
                String result = stringBuilder.toString();
                if (!result.isEmpty() && result.endsWith(System.lineSeparator())) {
                    result = result.substring(0, result.length() - System.lineSeparator().length());
                }
                string = result;
            }
            return string;
        }
        catch (IOException exception) {
            LOG.warn("Failed to read file: " + exception.getMessage());
            throw new IllegalStateException("Failed to read file: " + filePath, exception);
        }
    }

    public static void validateProfileBundleNameMatch(String profilePath, String productBundleName, String configName, List<SignConfigVerifyFailureResult> checkResults) {
        if (StringUtil.isEmpty((String)profilePath) || StringUtil.isEmpty((String)productBundleName)) {
            return;
        }
        File profileFile = new File(SignConfigFuncUtil.convertAbsolutePath(profilePath));
        if (!profileFile.exists()) {
            return;
        }
        try {
            String profileBundleName = SignConfigService.extractBundleNameFromProfile(profilePath);
            if (StringUtil.isEmpty((String)profileBundleName)) {
                LOG.warn("Failed to extract bundleName from profile: " + profilePath);
                return;
            }
            if (!productBundleName.equals(profileBundleName)) {
                checkResults.add(new SignConfigVerifyFailureResult(SignConfigVerifyFailureResult.FailureType.PROFILE_BUNDLE_NAME_MISMATCH, configName, ProjectMgmtBundle.message("sign.config.profile.bundle.name.mismatch", profileBundleName, productBundleName), "material.profile"));
            }
        }
        catch (IOException | CertificateException exception) {
            LOG.error("Failed to validate profile bundleName", (Throwable)exception);
        }
    }

    private static String extractBundleNameFromProfile(String profilePath) throws CertificateException, IOException {
        File profileFile = new File(SignConfigFuncUtil.convertAbsolutePath(profilePath));
        byte[] profileData = Files.readAllBytes(profileFile.toPath());
        String content = new String(profileData, StandardCharsets.UTF_8);
        Matcher matcher = BUNDLENAME_PATTERN.matcher(content);
        if (matcher.find()) {
            return matcher.group(1);
        }
        throw new CertificateException("Profile format error");
    }

    private record SignConfigVerifyFailureResult(FailureType failureType, String configName, String errorMessage, String field) {
        SignConfigVerifyFailureResult(FailureType type, String configName, String errorMessage) {
            this(type, configName, errorMessage, null);
        }

        private static enum FailureType {
            EXISTS_EMPTY_ITEM,
            PATH_NOT_EXISTS,
            PASS_WORD_ENCRYPT_FAILED,
            P12_PASSWORD_MISMATCH,
            CERT_P12_MISMATCH,
            PROFILE_CERT_MISMATCH,
            PROFILE_BUNDLE_NAME_MISMATCH;

        }
    }

    private record P12PasswordMatchParams(String storeFile, String storePassword, String keyAlias, String keyPassword, String configName, List<SignConfigVerifyFailureResult> checkResults) {
    }

    private record CertP12MatchParams(String certPath, String storeFile, String storePassword, String keyAlias, String configName, List<SignConfigVerifyFailureResult> checkResults) {
    }
}

