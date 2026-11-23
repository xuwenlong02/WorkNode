/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.common.url.bundle.UrlPathBundle
 *  com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl
 *  com.huawei.deveco.hos.login.IdeProperties
 *  com.huawei.deveco.hos.login.service.HiAiLoginService
 *  com.huawei.deveco.hos.login.util.CommonUtils
 *  com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtBundle
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.SignException
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AclPermissionConfig
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ModuleModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosModuleModel
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.ModalityState
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.messages.MessageBus
 *  org.apache.commons.lang3.StringUtils
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.common.url.bundle.UrlPathBundle;
import com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AutoSignParam;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.SigningConfigItem;
import com.huawei.deveco.projectmgmt.hos.signature.sign.resources.SignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningHandleService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.AgcAgreementUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.JsonUtil;
import com.huawei.deveco.projectmgmt.hos.utils.LoginStateChangeListener;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AclPermissionConfig;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmodel.ohos.model.ModuleModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosModuleModel;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.ModalityState;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.messages.MessageBus;
import java.awt.Component;
import java.util.Locale;
import java.util.Optional;
import javax.swing.JPanel;
import org.apache.commons.lang3.StringUtils;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class HosAutoSigningService {
    private static final Logger LOGGER = Logger.getInstance(HosAutoSigningService.class);
    public static final String DUPLICATE_ACL_PERMISSION_ACTION = HosProjectMgmtBundle.message("auto.sign.duplicate.permission.link", new Object[0]);
    public static final String CERTIFICATE_EXCEED_LIMIT = HosProjectMgmtBundle.message("auto.sign.error.bar.button.cert.exceeds.limit", new Object[0]);
    public static final String DEVICE_EXCEED_LIMIT = HosProjectMgmtBundle.message("auto.sign.error.bar.button.manage.device", new Object[0]);
    public static final String APP_ID_INVALID = HosProjectMgmtBundle.message("auto.sign.error.bar.button.help", new Object[0]);
    public static final String SIGN_ERROR_ACTION_VIEW_MORE = HosProjectMgmtBundle.message("auto.sign.invalid.atomic.service.bundle.name", new Object[0]);
    public static final String PROVISION_NAME_REPEAT = "AppGallery Connect Profile";
    protected static final String HTTP_PROXY_SETTINGS = HosProjectMgmtBundle.message("auto.sign.error.bar.button.http.proxy.settings", new Object[0]);
    private static final AutoSigningHandleService SERVICE = new AutoSigningHandleService();
    private static final String STORE_FILE_SUFFIX = ".p12";
    private static final String CERT_SUFFIX = ".cer";
    private static final String PROFILE_SUFFIX = ".p7b";
    private static final String OPERATION_GUIDE = "View the operation guide";
    private static final String AGC = "AppGallery Connect";
    private static final String PROFILE_LIMIT_HELP = "FAQ";
    private static final String CN = "CN";

    public static String checkLogin() {
        return HosAutoSigningService.setResultResponds("");
    }

    public static void signIn(CefQueryCallback callback, JPanel rootPanel) {
        Project project = SignManager.getInstance().getProject();
        if (!HiAiLoginService.getLoginFlag().booleanValue()) {
            ApplicationManager.getApplication().invokeLater(() -> {
                MessageBus messageBus = ApplicationManager.getApplication().getMessageBus();
                ((LoginStateChangeListener)messageBus.syncPublisher(LoginStateChangeListener.LOGIN_STATE_CHANGE_TOPIC)).onLoginStart();
                CommonUtils.judgmentLogicContinue((Project)project);
                String result2 = HosAutoSigningService.setResultResponds(HosProjectMgmtBundle.message("auto.sign.login.fail", new Object[0]));
                ((LoginStateChangeListener)messageBus.syncPublisher(LoginStateChangeListener.LOGIN_STATE_CHANGE_TOPIC)).onLoginEnd();
                callback.success(result2);
                LOGGER.info(String.format(Locale.ENGLISH, "SignInHandler_end: %s", JSON.toJSONString((Object)result2)));
            }, ModalityState.stateForComponent((Component)rootPanel));
        } else {
            callback.success(HosAutoSigningService.setResultResponds(HosProjectMgmtBundle.message("auto.sign.login.fail", new Object[0])));
        }
    }

    public static String signUnrealUserAgreement(Project project, @NotNull ModalityState modalityState) {
        ResultInfo resultInfo;
        if (modalityState == null) {
            HosAutoSigningService.$$$reportNull$$$0(0);
        }
        String resultMessage = "";
        if (!LoginAccount.getInstance().isRealName() && !(resultInfo = AgcAgreementUtil.judgmentAgreementSign(project, modalityState)).isSuccess()) {
            resultMessage = resultInfo.getResultContent();
        }
        return resultMessage;
    }

    private static String setResultResponds(String resultMessage) {
        JSONObject configObject = new JSONObject();
        configObject.put((Object)"isLogin", (Object)HiAiLoginService.getLoginFlag());
        configObject.put((Object)"resultMessage", (Object)resultMessage);
        if (!HiAiLoginService.getLoginFlag().booleanValue()) {
            configObject.put((Object)"errorAction", (Object)HTTP_PROXY_SETTINGS);
        }
        return JSON.toJSONString((Object)configObject);
    }

    public static ResultInfo getHosLoadSignConfigData(String data, Project targetProject) throws SignException {
        if (targetProject != null) {
            ProjectModel projectModel = ProjectModelManager.getInstance().getTargetProjectModel(targetProject);
            SignManager.getInstance().setProjectModel(projectModel);
            if (projectModel instanceof HvigorProjectModelV2) {
                HvigorProjectModelV2 hvigorProjectModelV2 = (HvigorProjectModelV2)projectModel;
                SignConfigManager.getInstance().setProjectModel(hvigorProjectModelV2);
            }
            SignManager.getInstance().setProject(targetProject);
        }
        try {
            AutoSignParam autoSignParam = JsonUtil.fromJson(data, AutoSignParam.class);
            AutoSignParam.getInstance().copyFrom(autoSignParam);
        }
        catch (JSONException e) {
            return SignatureCodeInfo.setCodeMessage(new ResultInfo(), SignatureCodeInfo.INTERNAL_ERR, new Object[0]);
        }
        boolean isInstallFree = HosAutoSigningService.getInstallFree();
        SignManager.getInstance().setInstallFree(isInstallFree);
        if (StringUtils.isNotBlank((CharSequence)AutoSignParam.getInstance().getPath())) {
            AutoSignParam.getInstance().setConfigName("default");
        }
        AutoSignPathUtil.validateConfigName((String)AutoSignParam.getInstance().getConfigName());
        Project project = SignManager.getInstance().getProject();
        SERVICE.clear();
        ResultInfo configResult = SERVICE.autoDebugSign(AutoSignParam.getInstance().getTeamId(), project);
        if (!configResult.isSuccess()) {
            return configResult;
        }
        JSONObject signConfigsObjects = HosAutoSigningService.generateSignConfigs(configResult);
        if (StringUtils.isBlank((CharSequence)AutoSignParam.getInstance().getPath())) {
            LOGGER.info("AutoSignHos_getLoadSignConfigData");
        }
        configResult.setResultContent(JSON.toJSONString((Object)signConfigsObjects));
        if (!AutoSignParam.getInstance().isFromSigningView()) {
            AclPermissionConfig.dispose((ProjectModel)ProjectModelManager.getInstance().getTargetProjectModel(project));
        }
        return configResult;
    }

    private static boolean getInstallFree() {
        for (ModuleModel moduleModel : SignManager.getInstance().getProjectModel().getModuleModelList()) {
            if (!(moduleModel instanceof OhosModuleModel)) continue;
            OhosModuleModel ohosModuleModel = (OhosModuleModel)moduleModel;
            return ohosModuleModel.getInstallationFree();
        }
        return true;
    }

    private static JSONObject generateSignConfigs(ResultInfo configResult) {
        JSONObject configObject = new JSONObject();
        configObject.put((Object)"name", (Object)AutoSignParam.getInstance().getConfigName());
        configObject.put((Object)"bundleName", (Object)AutoSignParam.getInstance().getBundleName());
        if (StringUtils.isEmpty((CharSequence)configResult.getResultContent())) {
            if (!configResult.getTeamMap().isEmpty()) {
                JSONArray teamArray = new JSONArray();
                for (String key : configResult.getTeamMap().keySet()) {
                    JSONObject teamObject = new JSONObject();
                    teamObject.put((Object)"teamName", (Object)configResult.getTeamMap().get(key));
                    teamObject.put((Object)"teamId", (Object)key);
                    teamArray.add((Object)teamObject);
                }
                configObject.put((Object)"team", (Object)teamArray);
            }
            String storeFile = CommonUtil.getAutoSignFilePath() + STORE_FILE_SUFFIX;
            String password = CommonUtil.getStoreKey();
            SignManager.getInstance().setRepeatKey("");
            String profile = CommonUtil.getAutoSignFilePath() + PROFILE_SUFFIX;
            String cerFile = CommonUtil.getAutoSignFilePath() + CERT_SUFFIX;
            SigningConfigItem material = new SigningConfigItem(storeFile, password, SignatureMgmtBundle.message("debug.keyAlias", new Object[0]), profile, cerFile, password);
            configObject.put((Object)"material", JSON.toJSON((Object)material));
        }
        return configObject;
    }

    private static ResultInfo setResultMessage(boolean isSuccess, String result2) {
        ResultInfo configResult = new ResultInfo();
        configResult.setSuccess(isSuccess);
        configResult.setResultContent(result2);
        return configResult;
    }

    public static String getHelpMessage(String message, int errorCode) {
        Optional<String> actionByErrorCode;
        String errorAction = "";
        if (HosProjectMgmtBundle.message(SignatureCodeInfo.ERROR_WHILE_DOWNLOAD_CER.getMessageKey(), new Object[0]).equals(message) || HosProjectMgmtBundle.message(SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO.getMessageKey(), new Object[0]).equals(message) || HosProjectMgmtBundle.message(SignatureCodeInfo.QUERY_ACL_EXCEPTION.getMessageKey(), new Object[0]).equals(message) || HosProjectMgmtBundle.message(SignatureCodeInfo.SEARCH_CAPABILITIES_ERROR.getMessageKey(), new Object[0]).equals(message)) {
            errorAction = HTTP_PROXY_SETTINGS;
        }
        if (HosProjectMgmtBundle.message(SignatureCodeInfo.CERTIFICATES_EXCEEDS_LIMIT.getMessageKey(), new Object[0]).equals(message)) {
            errorAction = CERTIFICATE_EXCEED_LIMIT;
        }
        if (HosProjectMgmtBundle.message(SignatureCodeInfo.DEVICE_LIMIT_REACHED.getMessageKey(), new Object[0]).equals(message)) {
            errorAction = DEVICE_EXCEED_LIMIT;
        }
        if (HosProjectMgmtBundle.message(SignatureCodeInfo.TEST_PROVISION_EXCEEDS_LIMIT.getMessageKey(), new Object[0]).equals(message)) {
            errorAction = PROFILE_LIMIT_HELP;
        }
        if (HosProjectMgmtBundle.message(SignatureCodeInfo.MODULE_HAS_DUPLICATE_PERMISSION.getMessageKey(), new Object[0]).equals(message)) {
            errorAction = DUPLICATE_ACL_PERMISSION_ACTION;
        }
        if (HosProjectMgmtBundle.message(SignatureCodeInfo.INVALID_APPID.getMessageKey(), new Object[0]).equals(message)) {
            errorAction = APP_ID_INVALID;
        }
        if (ProjectMgmtBundle.message((String)"sign.atomic.service.validate.error", (Object[])new Object[0]).equals(message)) {
            errorAction = SIGN_ERROR_ACTION_VIEW_MORE;
        }
        if (message.contains(HosProjectMgmtBundle.message("auto.sign.agc.provision", new Object[0]))) {
            errorAction = PROVISION_NAME_REPEAT;
        }
        if (HosProjectMgmtBundle.message(SignatureCodeInfo.CHECK_BUNDLE_NAME_FAIL.getMessageKey(), new Object[0]).equals(message)) {
            errorAction = HTTP_PROXY_SETTINGS;
        }
        if ((actionByErrorCode = HosAutoSigningService.getActionByErrorCode(errorCode)).isPresent()) {
            errorAction = actionByErrorCode.get();
        }
        return errorAction;
    }

    private static Optional<String> getActionByErrorCode(int errorCode) {
        if (SignatureCodeInfo.CERTIFICATE_HAS_EXPIRED.getErrorCode() == errorCode) {
            return Optional.of(SIGN_ERROR_ACTION_VIEW_MORE);
        }
        if (SignatureCodeInfo.ERROR_CODES_SHOULD_ADD_APP_ID.contains(errorCode)) {
            return Optional.of(HosProjectMgmtBundle.message("button.add.app.id", new Object[0]));
        }
        if (SignatureCodeInfo.ALL_ACL_NOT_SUBMIT.getErrorCode() == errorCode || SignatureCodeInfo.HAVE_ACL_NOT_SUBMIT.getErrorCode() == errorCode) {
            return Optional.of(HosProjectMgmtBundle.message("actin.open.acl.configuration", new Object[0]));
        }
        return Optional.empty();
    }

    public static String getLastSelectedTeamId(Project project) {
        return SERVICE.getLastSelectedTeamByProject(project.getBasePath());
    }

    public static String getHelpUrl(String data) {
        if (StringUtil.isEmpty((String)data)) {
            return HosAutoSigningService.viewOperationGuide();
        }
        if (data.equals(HTTP_PROXY_SETTINGS)) {
            return HosAutoSigningService.getSettingHelpsUrl();
        }
        if (data.equals(PROFILE_LIMIT_HELP)) {
            return HosAutoSigningService.getProfileLimitHelp();
        }
        if (data.equals(AGC)) {
            return HosAutoSigningService.getHelpDetailsUrl();
        }
        if (data.equals(CERTIFICATE_EXCEED_LIMIT)) {
            return HosAutoSigningService.getCertificateCheckUrl();
        }
        if (data.equals(DEVICE_EXCEED_LIMIT)) {
            return HosAutoSigningService.getDeviceCheckUrl();
        }
        if (data.equals(PROVISION_NAME_REPEAT)) {
            return HosAutoSigningService.getProvisionManagerUrl();
        }
        return HosAutoSigningService.viewOperationGuide();
    }

    public static String getHelpDetailsUrl() {
        return IdeProperties.getAgcUrl((String)LoginAccount.getInstance().getCountryCode());
    }

    public static String getCertificateCheckUrl() {
        return HosProjectMgmtBundle.message("agc.certificate.mgmt", new Object[0]);
    }

    public static String getDeviceCheckUrl() {
        return HosProjectMgmtBundle.message("agc.device.mgmt", new Object[0]);
    }

    public static String getProvisionManagerUrl() {
        return HosProjectMgmtBundle.message("agc.provision.mgmt", new Object[0]);
    }

    public static String getFagHeHlp() {
        return UrlPathBundle.message((String)"auto.sign.provision.exceed.limit.url", (Object[])new Object[0]);
    }

    public static String getProfileLimitHelp() {
        return HelpUrlPathServiceImpl.getInstance().getDevelopUrl("auto.sign.provision.exceed.limit.url");
    }

    public static String viewOperationGuide() {
        return HelpUrlPathServiceImpl.getInstance().getDevelopUrl("auto.sign.help.details.url");
    }

    public static String getSettingHelpsUrl() {
        return HelpUrlPathServiceImpl.getInstance().getDevelopUrl("auto.sign.setting.help.url");
    }

    public static String getAppIdInvalidHelpUrl() {
        return HelpUrlPathServiceImpl.getInstance().getDevelopUrl("auto.sign.app.id.invalid");
    }

    public static String getBundleNameConflictHelpUrl() {
        return HelpUrlPathServiceImpl.getInstance().getDevelopUrl("auto.sign.bundle.name.conflict");
    }

    public static String getBundleNameContainsSensitiveWordsHelpUrl() {
        return HelpUrlPathServiceImpl.getInstance().getDevelopUrl("bundle.name.contains.sensitive.words.help");
    }

    public static String getSigningAddAppIdHelpUrl() {
        return HelpUrlPathServiceImpl.getInstance().getDevelopUrl("signing.new.app.id.help");
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "modalityState", "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/HosAutoSigningService", "signUnrealUserAgreement"));
    }
}

