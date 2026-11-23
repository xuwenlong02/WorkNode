/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.SignException
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.project.ProjectManager
 *  com.intellij.openapi.util.io.FileUtil
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.client.methods.CloseableHttpResponse
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.resources.SignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.project.ProjectManager;
import com.intellij.openapi.util.io.FileUtil;
import java.io.File;
import java.io.IOException;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.methods.CloseableHttpResponse;

public class SigningConfigsUtil {
    private static final Logger LOGGER = Logger.getInstance(SigningConfigsUtil.class);
    private static final String STORE_FILE_SUFFIX = ".p12";
    private static final String KRY_ALIAS = SignatureMgmtBundle.message("debug.keyAlias", new Object[0]);
    private static final String DEFAULT_VALIDITY = "25";
    private static final String NAME = "CN=DebugKey,OU=,O=,L=,ST=,C=";
    private static final String ALIAS_PARAMETER = "-alias";
    private static final String DNAME_PARAMETER = "-dname";
    private static final String KEY_STORE_PARAMETER = "-keystore";
    private static final String STORE_PASS_PARAMETER = "-storepass";
    private static final String FILE_PARAMETER = "-file";
    private static final String KEY_PASS_PARAMETER = "-keypass";
    private static final String KEY_ALG_PARAMETER = "-keyalg";
    private static final String SIG_ALG_PARAMETER = "-sigalg";
    private static final String GROUP_NAME_PARAMETER = "-groupname";
    private static final String VALIDITY_PARAMETER = "-validity";
    private static final String KEY_ALG = "EC";
    private static final String SIG_ALG = "SHA256withECDSA";
    private static final String GROUP_NAME = "secp256r1";
    private static final int CHECK_PACKAGE_NAME_RESPONSE_RESULT_CONFLICT = 1;
    private static final String KEY_RESULT = "result";
    private static final String KEY_APP_INFOS = "appInfos";

    public static Map<String, String> getAutoGenerateKeyCommand() {
        String configPath = CommonUtil.checkAutoFilePath();
        if (!new File(configPath).exists()) {
            File file = new File(configPath);
            try {
                if (!file.mkdirs() && !file.createNewFile()) {
                    LOGGER.info("Failed to create the file directory.");
                }
            }
            catch (IOException e) {
                LOGGER.info(String.format(Locale.ROOT, "Failed to create the file directory:%s", e.getMessage()));
            }
        } else {
            File debugFile = new File(CommonUtil.getAutoSignFilePath() + STORE_FILE_SUFFIX);
            if (debugFile.exists() && !FileUtil.delete((File)debugFile)) {
                LOGGER.info("Failed to create the file directory.");
            }
        }
        HashMap<String, String> command = new HashMap<String, String>();
        String path = CommonUtil.getAutoSignFilePath() + STORE_FILE_SUFFIX;
        String keyPassValue = CommonUtil.getStoreKey();
        command.put(ALIAS_PARAMETER, KRY_ALIAS);
        command.put(KEY_ALG_PARAMETER, KEY_ALG);
        command.put(SIG_ALG_PARAMETER, SIG_ALG);
        command.put(GROUP_NAME_PARAMETER, GROUP_NAME);
        command.put(KEY_PASS_PARAMETER, keyPassValue);
        command.put(KEY_STORE_PARAMETER, path);
        command.put(STORE_PASS_PARAMETER, keyPassValue);
        command.put(VALIDITY_PARAMETER, DEFAULT_VALIDITY);
        command.put(DNAME_PARAMETER, NAME);
        return command;
    }

    public static Map<String, String> getAutoCSRCommand() {
        File debugFile = new File(CommonUtil.getAutoSignFilePath() + ".csr");
        if (debugFile.exists() && !FileUtil.delete((File)debugFile)) {
            LOGGER.info("Failed to delete the csr file.");
        }
        HashMap<String, String> command = new HashMap<String, String>();
        String path = CommonUtil.getAutoSignFilePath() + STORE_FILE_SUFFIX;
        String keyPassValue = CommonUtil.getStoreKey();
        command.put(ALIAS_PARAMETER, KRY_ALIAS);
        command.put(SIG_ALG_PARAMETER, SIG_ALG);
        command.put(DNAME_PARAMETER, NAME);
        command.put(KEY_STORE_PARAMETER, path);
        command.put(STORE_PASS_PARAMETER, keyPassValue);
        command.put(FILE_PARAMETER, CommonUtil.getAutoSignFilePath() + ".csr");
        command.put(KEY_PASS_PARAMETER, keyPassValue);
        return command;
    }

    public static void checkIsPackageNameValid(ResultInfo resultInfo, String teamId, String packageName, Project project, AutoSigningConfigsService service) {
        ProjectModel projectModel = ProjectModelManager.getInstance().getTargetProjectModel(project);
        boolean isAtomicService = ProjectUtil.isAtomicService((ProjectModel)projectModel);
        if (isAtomicService && !AutoSigningConfigsService.ATOMIC_SERVICE_BUNDLE_NAME_REG.matcher(packageName).find()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ATOMIC_SERVICE_BUNDLE_NAME_INVALID_FORMAT, new Object[0]);
            return;
        }
        try {
            AutoSignPathUtil.validateBundleName((String)packageName);
        }
        catch (SignException e) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.APPLICATION_BUNDLE_NAME_VALIDATE_ERROR, new Object[0]);
            resultInfo.setResultContent(e.getErrorMessage());
            return;
        }
        Optional<SignatureCodeInfo> checkResultOptional = SigningConfigsUtil.getCheckBundleNameResultIfError(teamId, packageName, service, projectModel);
        if (checkResultOptional.isEmpty()) {
            return;
        }
        SignatureCodeInfo signatureCodeInfo = checkResultOptional.get();
        SignatureCodeInfo.setCodeMessage(resultInfo, signatureCodeInfo, packageName);
    }

    public static Optional<Integer> getCheckPackageNameResult(String teamId, String packageName, AutoSigningConfigsService service) {
        String url = CommonUtil.getAgcUpsRequestUrl("agc.check.package.name");
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("teamId", teamId);
        JSONObject params = new JSONObject();
        params.put((Object)"teamId", (Object)teamId);
        params.put((Object)"packageName", (Object)packageName);
        Optional<CloseableHttpResponse> responseResult = Optional.ofNullable(RequestAdapter.getInstance().doPost(url, header, params));
        if (responseResult.isEmpty()) {
            LOGGER.warn("response result is empty");
            return Optional.empty();
        }
        CloseableHttpResponse response = responseResult.get();
        String responseContent = service.buildGetResponseContent(response, ProjectManager.getInstance().getDefaultProject(), url, header);
        if (403 == response.getStatusLine().getStatusCode()) {
            return Optional.of(403);
        }
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.warn("check package name valid responseContent is null");
            return Optional.empty();
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty() || jsonObject.getInteger(KEY_RESULT) == null) {
            LOGGER.warn("failed to get result in check package name response");
            return Optional.empty();
        }
        return Optional.of(jsonObject.getInteger(KEY_RESULT));
    }

    public static boolean isPackageNameUnderCurrentTeam(String teamId, String packageName, AutoSigningConfigsService service) {
        String url = CommonUtil.getCloudRequestUrl("app.info");
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("teamId", teamId);
        Map<String, String> params = Map.of("teamId", teamId, "packageNames", packageName);
        Optional<CloseableHttpResponse> responseResult = Optional.ofNullable(RequestAdapter.getInstance().doGet(url, header, params));
        if (responseResult.isEmpty()) {
            return false;
        }
        String responseContent = service.buildGetResponseContent(responseResult.get(), ProjectManager.getInstance().getDefaultProject(), url, header);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.warn("responseContent is null, in isBundleNameUnderCurrentTeam");
            return false;
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty() || jsonObject.getJSONArray(KEY_APP_INFOS) == null) {
            return false;
        }
        return !jsonObject.getJSONArray(KEY_APP_INFOS).isEmpty();
    }

    public static Optional<SignatureCodeInfo> getCheckBundleNameResultIfError(String teamId, String bundleName, AutoSigningConfigsService service, ProjectModel projectModel) {
        Optional<Integer> checkResultOptional = SigningConfigsUtil.getCheckPackageNameResult(teamId, bundleName, service);
        if (checkResultOptional.isEmpty()) {
            return Optional.of(SignatureCodeInfo.CHECK_BUNDLE_NAME_FAIL);
        }
        if (checkResultOptional.get() == 403) {
            return Optional.of(SignatureCodeInfo.NO_AGC_PERMISSION);
        }
        boolean isAtomicService = ProjectUtil.isAtomicService((ProjectModel)projectModel);
        if (checkResultOptional.get() != 1) {
            return isAtomicService ? Optional.of(SignatureCodeInfo.ATOMIC_SERVICE_BUNDLE_NAME_NOT_EXIST) : Optional.of(SignatureCodeInfo.APP_BUNDLE_NAME_NOT_EXIST);
        }
        if (!SigningConfigsUtil.isPackageNameUnderCurrentTeam(teamId, bundleName, service)) {
            return isAtomicService ? Optional.of(SignatureCodeInfo.ATOMIC_SERVICE_BUNDLE_NAME_CONFLICT) : Optional.of(SignatureCodeInfo.APP_BUNDLE_NAME_CONFLICT);
        }
        return Optional.empty();
    }
}

