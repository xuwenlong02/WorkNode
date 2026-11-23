/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtConfigBundle
 *  com.huawei.deveco.projectmgmt.ohos.signature.model.AclPermissionInfo
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AclPermissionConfig
 *  com.huawei.deveco.projectmgmt.ohos.template.utils.TemplateConstant
 *  com.huawei.deveco.projectmodel.ohos.model.ModuleModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.util.PsiJsonFileUtil
 *  com.huawei.deveco.sdkmanager.core.domain.ApiVersion
 *  com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil
 *  com.intellij.execution.ExecutionBundle
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.json.psi.JsonArray
 *  com.intellij.json.psi.JsonObject
 *  com.intellij.json.psi.JsonValue
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.ModalityState
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.project.ProjectManager
 *  com.intellij.openapi.ui.DialogWrapper$DoNotAskOption
 *  com.intellij.openapi.ui.DoNotAskOption
 *  com.intellij.openapi.ui.DoNotAskOption$Adapter
 *  com.intellij.openapi.ui.MessageDialogBuilder
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.ui.OkCancelDialogBuilder
 *  com.intellij.openapi.util.NlsContexts$Checkbox
 *  com.intellij.openapi.util.text.HtmlChunk
 *  com.intellij.openapi.util.text.HtmlChunk$Element
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.containers.ContainerUtil
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.projectmgmt.hos.signature.util;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.dialog.HosProjectStructureDialog;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AutoSignParam;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtConfigBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.model.AclPermissionInfo;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AclPermissionConfig;
import com.huawei.deveco.projectmgmt.ohos.template.utils.TemplateConstant;
import com.huawei.deveco.projectmodel.ohos.model.ModuleModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.util.PsiJsonFileUtil;
import com.huawei.deveco.sdkmanager.core.domain.ApiVersion;
import com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil;
import com.intellij.execution.ExecutionBundle;
import com.intellij.ide.BrowserUtil;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.json.psi.JsonArray;
import com.intellij.json.psi.JsonObject;
import com.intellij.json.psi.JsonValue;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.ModalityState;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.project.ProjectManager;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.ui.DoNotAskOption;
import com.intellij.openapi.ui.MessageDialogBuilder;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.ui.OkCancelDialogBuilder;
import com.intellij.openapi.util.NlsContexts;
import com.intellij.openapi.util.text.HtmlChunk;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.containers.ContainerUtil;
import java.awt.Component;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.stream.Collectors;
import javax.swing.Icon;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class PermissionUtil {
    private static final Logger LOGGER = Logger.getInstance(PermissionUtil.class);
    private static Set<String> projectAclPermissions = new HashSet<String>();
    private static final String ACL_PERMISSIONS_WARN = "acl.Permissions.Warn";
    private static final String ACL_TEMPORARILY_PROFILE_WARN = "acl.temporarily.profile.Warn";
    private static final String ACCOUNT_MANUAL_WARN = "accountKit.manual.Warn";
    private static final String NOTICE_TITLE = HosProjectMgmtBundle.message("auto.sign.notice.dialog.title", new Object[0]);
    private static final String BR_TAG = "<br>";
    private static final String SPACE_TAG = "&nbsp;";
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private static final Set<String> ACCOUNT_KIT_SET = Set.of("com.huawei.service.account.phone", "com.huawei.service.account.quick_login_phone", "com.huawei.service.account.address");
    private static final int MAX_SHOW_NOT_REQUEST_ACL_NAMES = 3;

    public static Set<String> getAutoSignProjectReqPermissions(ResultInfo resultInfo, ProjectModel projectModel) {
        HashSet<String> allPermissions = new HashSet<String>();
        HashSet<String> duplicatePermissionModules = new HashSet<String>();
        if (!AutoSignParam.getInstance().isFromSigningView()) {
            HosProjectStructureDialog.handleSpecificAclPermissions();
            AclPermissionConfig.initAclPermission((ProjectModel)projectModel);
        }
        for (ModuleModel moduleModel : projectModel.getModuleModelList()) {
            Set<String> reqPermissionsFromMain = PermissionUtil.getReqPermissions(moduleModel, duplicatePermissionModules, Path.of("src", "main"));
            allPermissions.addAll(reqPermissionsFromMain);
            Set<String> reqPermissionsFromTest = PermissionUtil.getReqPermissions(moduleModel, duplicatePermissionModules, Path.of("src", "ohosTest"));
            allPermissions.addAll(reqPermissionsFromTest);
        }
        PermissionUtil.checkWrongPermissions(resultInfo, duplicatePermissionModules);
        return allPermissions;
    }

    public static boolean isShowAclPermissionsWarn(Set<String> allPermissions, ProjectModel projectModel) {
        if (!allPermissions.equals(projectAclPermissions)) {
            projectAclPermissions = allPermissions;
            PropertiesComponent.getInstance((Project)projectModel.getProject()).setValue(ACL_PERMISSIONS_WARN, true, true);
        }
        return PropertiesComponent.getInstance((Project)projectModel.getProject()).getBoolean(ACL_PERMISSIONS_WARN, true);
    }

    public static void aclPermissionsUsingWarn(ResultInfo resultInfo, Set<String> allPermissions, ProjectModel projectModel) {
        if (allPermissions.isEmpty() || !PermissionUtil.isShowAclPermissionsWarn(allPermissions, projectModel)) {
            return;
        }
        Set usedAclPermissionsInfo = AclPermissionConfig.getAclPermissionInfos((ProjectModel)projectModel).stream().filter(aclPermissionInfo -> allPermissions.contains(aclPermissionInfo.getPermissionName())).collect(Collectors.toSet());
        for (AclPermissionInfo aclPermissionInfo2 : usedAclPermissionsInfo) {
            String permissionHelpUrlKey = aclPermissionInfo2.getPermissionHelpUrlKey();
            if (permissionHelpUrlKey == null || HelpUrlPathServiceImpl.getInstance().getDevelopUrl(permissionHelpUrlKey) == null) continue;
            aclPermissionInfo2.setPermissionHelpUrl(HelpUrlPathServiceImpl.getInstance().getDevelopUrl(permissionHelpUrlKey));
        }
        Set<String> displayAclPermissions = usedAclPermissionsInfo.stream().map(AclPermissionInfo::getPermissionDisplayName).collect(Collectors.toSet());
        Set aclPermissionsHelpUrl = usedAclPermissionsInfo.stream().filter(usedAclPermission -> usedAclPermission.getPermissionHelpUrl() != null).map(aclPermissionInfo -> "<a href=\"" + aclPermissionInfo.getPermissionHelpUrl() + "\">" + aclPermissionInfo.getPermissionInsteadName() + "</a>").collect(Collectors.toSet());
        String aclPermissionsCanApplyHelpUrl = "<a href=\"" + HelpUrlPathServiceImpl.getInstance().getDevelopUrl("acl.can.apply.url") + "\">" + HosProjectMgmtBundle.message("acl.can.apply.text", new Object[0]) + "</a>";
        String noticeContent = HosProjectMgmtBundle.message("acl.permissions.warn", PermissionUtil.getContentWithSeparator(displayAclPermissions), aclPermissionsHelpUrl.isEmpty() ? "" : String.join((CharSequence)", ", aclPermissionsHelpUrl) + ".", aclPermissionsCanApplyHelpUrl);
        if (!PermissionUtil.showCommonWarning(projectModel.getProject(), noticeContent, HosProjectMgmtBundle.message("acl.permission.agree", new Object[0]), HosProjectMgmtBundle.message("acl.permission.disagree", new Object[0]), ACL_PERMISSIONS_WARN)) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.TEST_PROVISION_CANCEL_ACL_APPLY, new Object[0]);
            return;
        }
        SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.TEST_PROVISION_ACL_CONTINUE, new Object[0]);
    }

    private static String getContentWithSeparator(Set<String> hashSet) {
        String newLine = BR_TAG + SPACE_TAG.repeat(4);
        return newLine + String.join((CharSequence)newLine, hashSet).replace("ohos.permission.", "") + BR_TAG;
    }

    private static boolean showCommonWarning(final Project project, String noticeContent, String yesText, String noText, final String rememberKey) {
        AtomicBoolean confirmed = new AtomicBoolean(false);
        ApplicationManager.getApplication().invokeAndWait(() -> confirmed.set(((OkCancelDialogBuilder)((OkCancelDialogBuilder)((OkCancelDialogBuilder)((OkCancelDialogBuilder)MessageDialogBuilder.okCancel((String)NOTICE_TITLE, (String)noticeContent).asWarning()).yesText(yesText)).noText(noText)).doNotAsk((DoNotAskOption)new DoNotAskOption.Adapter(){

            public void rememberChoice(boolean isSelected, int exitCode) {
                PropertiesComponent.getInstance((Project)project).setValue(rememberKey, !isSelected, true);
            }

            @NotNull
            public String getDoNotShowMessage() {
                String string = ExecutionBundle.message((String)"don.t.ask.again", (Object[])new Object[0]);
                if (string == null) {
                    1.$$$reportNull$$$0(0);
                }
                return string;
            }

            public boolean shouldSaveOptionsOnCancel() {
                return true;
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/deveco/projectmgmt/hos/signature/util/PermissionUtil$1", "getDoNotShowMessage"));
            }
        })).ask(project)), ModalityState.stateForComponent((Component)SignManager.getInstance().getRootPanel()));
        return confirmed.get();
    }

    @NotNull
    private static Set<String> getReqPermissions(ModuleModel moduleModel, Set<String> duplicatePermissionModules, Path configFileRelativePath) {
        ProjectModel projectModel = moduleModel.getProjectModel();
        Project project = projectModel.getProject();
        JsonArray reqPermissionJsonArray = PermissionUtil.findReqPermissionsFromFile(project, moduleModel, configFileRelativePath);
        if (reqPermissionJsonArray == null) {
            Set<String> set = Collections.emptySet();
            if (set == null) {
                PermissionUtil.$$$reportNull$$$0(0);
            }
            return set;
        }
        ArrayList<String> permissionList = new ArrayList<String>();
        for (JsonValue jsonValue : reqPermissionJsonArray.getValueList()) {
            if (!(jsonValue instanceof JsonObject)) continue;
            JsonObject jsonObject = (JsonObject)jsonValue;
            String permissionStr2 = StringUtil.trim((String)PsiJsonFileUtil.getPsiJsonString((JsonObject)jsonObject, (String)"name"));
            permissionList.add(permissionStr2);
        }
        HashSet<String> distinctPermissions = new HashSet<String>(permissionList);
        if (distinctPermissions.size() != permissionList.size()) {
            duplicatePermissionModules.add(moduleModel.getModuleName());
        }
        ApiVersion compileSdkVersion = projectModel.getFullCompileSdkVersion();
        List<String> permissionWhitelist = AclPermissionConfig.getAclPermissionInfos((ProjectModel)projectModel).stream().filter(it -> ComponentVersionUtil.compareApiVersion((ApiVersion)new ApiVersion(it.getMinSupportApiLevel()), (ApiVersion)compileSdkVersion) <= 0).map(AclPermissionInfo::getPermissionName).toList();
        distinctPermissions.removeIf(permissionStr -> !permissionWhitelist.contains(permissionStr));
        HashSet<String> hashSet = distinctPermissions;
        if (hashSet == null) {
            PermissionUtil.$$$reportNull$$$0(1);
        }
        return hashSet;
    }

    @Nullable
    private static JsonArray findReqPermissionsFromFile(Project project, ModuleModel moduleModel, Path configFileRelativePath) {
        String configFileName = "faMode".equals(moduleModel.getApiType()) ? "config.json" : "module.json5";
        Path configFilePath = Path.of(moduleModel.getModulePath(), new String[0]).resolve(configFileRelativePath).resolve(configFileName);
        JsonObject rootJsonObject = PsiJsonFileUtil.findPsiFileJsonObject((Project)project, (Path)configFilePath);
        if (rootJsonObject == null) {
            LOGGER.warn(String.format(Locale.ENGLISH, "cannot find file %s in %s.", configFileName, moduleModel.getModuleName()));
            return null;
        }
        JsonObject moduleJsonObject = PsiJsonFileUtil.getPsiJsonObject((JsonObject)rootJsonObject, (String)"module");
        if (moduleJsonObject == null) {
            LOGGER.warn("cannot find moduleJsonObject in " + moduleModel.getModuleName());
            return null;
        }
        String permissionKey = "faMode".equals(moduleModel.getApiType()) ? "reqPermissions" : "requestPermissions";
        JsonArray reqPermissionPsiJsonArray = PsiJsonFileUtil.getPsiJsonArray((JsonObject)moduleJsonObject, (String)permissionKey);
        if (reqPermissionPsiJsonArray == null) {
            LOGGER.info(String.format(Locale.ENGLISH, "reqPermissionPsiJsonArray is empty in module %s", moduleModel.getModuleName()));
            return null;
        }
        return reqPermissionPsiJsonArray;
    }

    private static void checkWrongPermissions(ResultInfo resultInfo, Set<String> duplicatePermissionModules) {
        if (!duplicatePermissionModules.isEmpty()) {
            SignManager.getInstance().setDuplicatePermissionModules(duplicatePermissionModules);
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.MODULE_HAS_DUPLICATE_PERMISSION, new Object[0]);
            return;
        }
        SignManager.getInstance().setDuplicatePermissionModules(null);
    }

    public static String assembleFaultyModulesDialogMessage(String title, Set<String> moduleNames) {
        if (ContainerUtil.isEmpty(moduleNames)) {
            LOGGER.warn("assembleHtmlMessage: moduleNames is empty");
            return "";
        }
        HtmlChunk.Element body = HtmlChunk.body();
        body = body.child((HtmlChunk)HtmlChunk.p().addRaw(title));
        HtmlChunk.Element ul = HtmlChunk.ul();
        for (String moduleName : moduleNames) {
            ul = ul.child((HtmlChunk)HtmlChunk.li().addRaw(moduleName));
        }
        body = body.child((HtmlChunk)ul);
        return HtmlChunk.html().child((HtmlChunk)body).toString();
    }

    public static void checkAclPermissionWithCapability(ResultInfo resultInfo, Set<String> allPermissions, ProjectModel projectModel) {
        Set<String> notAppliedPermission;
        if (allPermissions == null || allPermissions.isEmpty()) {
            return;
        }
        HashSet canSubscribeAclPermissions = new HashSet();
        String appliedUrl = CommonUtil.getCloudRequestUrl("user.permission");
        String applyingUrl = CommonUtil.getCloudRequestUrl("user.permission.apply");
        Optional<Set<String>> applyingAclPermission = PermissionUtil.checkAclPermissionWithCapability(resultInfo, applyingUrl);
        Optional<Set<String>> appliedAclPermission = PermissionUtil.checkAclPermissionWithCapability(resultInfo, appliedUrl);
        if (applyingAclPermission.isEmpty() || appliedAclPermission.isEmpty()) {
            return;
        }
        canSubscribeAclPermissions.addAll(appliedAclPermission.get());
        canSubscribeAclPermissions.addAll(applyingAclPermission.get());
        if (!applyingAclPermission.get().isEmpty()) {
            AutoSignParam.getInstance().setContainsApplyingAclPermission(true);
        }
        if ((notAppliedPermission = allPermissions.stream().filter(permission -> !canSubscribeAclPermissions.contains(permission)).collect(Collectors.toSet())).isEmpty()) {
            return;
        }
        if (notAppliedPermission.size() == allPermissions.size()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ALL_ACL_NOT_SUBMIT, PermissionUtil.getShowPermissionNames(notAppliedPermission));
        } else {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.HAVE_ACL_NOT_SUBMIT, PermissionUtil.getShowPermissionNames(notAppliedPermission));
        }
    }

    private static String getShowPermissionNames(Set<String> notAppliedPermission) {
        ArrayList<String> permissionList = new ArrayList<String>(notAppliedPermission);
        int limit = Math.min(3, permissionList.size());
        CharSequence[] permissions = new String[limit];
        for (int i = 0; i < limit; ++i) {
            permissions[i] = ((String)permissionList.get(i)).replace("ohos.permission.", "");
        }
        return String.join((CharSequence)",  ", permissions);
    }

    public static Optional<Set<String>> getAclPermissionSetFromUrl(String url) {
        String aclPermissionListString;
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("uid", LoginAccount.getInstance().getUserId());
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("teamId", AutoSignParam.getInstance().getTeamId());
        header.put("appId", AutoSignParam.getInstance().getAppId());
        Map<String, String> params = Map.of();
        Optional<CloseableHttpResponse> responseResult = Optional.ofNullable(RequestAdapter.getInstance().doGet(url, header, params));
        if (responseResult.isEmpty()) {
            return Optional.empty();
        }
        String responseContent = SERVICE.buildGetResponseContent(responseResult.get(), ProjectManager.getInstance().getDefaultProject(), url, header);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            return Optional.empty();
        }
        JSONObject jsonObject = JSONObject.parseObject((String)responseContent);
        if (jsonObject == null) {
            return Optional.empty();
        }
        if (jsonObject.containsKey("userPermission")) {
            jsonObject = jsonObject.getJSONObject("userPermission");
        }
        if ((aclPermissionListString = jsonObject.getString("aclPermissionList")) == null || StringUtils.isBlank((CharSequence)aclPermissionListString)) {
            return Optional.of(new HashSet());
        }
        return Optional.of(Arrays.stream(aclPermissionListString.split(",")).map(String::trim).filter(s -> !s.isEmpty()).collect(Collectors.toSet()));
    }

    public static Optional<Set<String>> checkAclPermissionWithCapability(ResultInfo resultInfo, String url) {
        String aclPermissionListString;
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("uid", LoginAccount.getInstance().getUserId());
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("teamId", AutoSignParam.getInstance().getTeamId());
        header.put("appId", AutoSignParam.getInstance().getAppId());
        Map<String, String> params = Map.of();
        Optional<CloseableHttpResponse> responseResult = Optional.ofNullable(RequestAdapter.getInstance().doGet(url, header, params));
        if (responseResult.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.QUERY_ACL_EXCEPTION, new Object[0]);
            return Optional.empty();
        }
        String responseContent = SERVICE.buildGetResponseContent(responseResult.get(), ProjectManager.getInstance().getDefaultProject(), url, header);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.QUERY_ACL_EXCEPTION, new Object[0]);
            return Optional.empty();
        }
        JSONObject jsonObject = JSONObject.parseObject((String)responseContent);
        if (jsonObject == null) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.QUERY_ACL_EXCEPTION, new Object[0]);
            return Optional.empty();
        }
        if (jsonObject.containsKey("userPermission")) {
            jsonObject = jsonObject.getJSONObject("userPermission");
        }
        if ((aclPermissionListString = jsonObject.getString("aclPermissionList")) == null || StringUtils.isBlank((CharSequence)aclPermissionListString)) {
            return Optional.of(new HashSet());
        }
        return Optional.of(Arrays.stream(aclPermissionListString.split(",")).map(String::trim).filter(s -> !s.isEmpty()).collect(Collectors.toSet()));
    }

    private static void aclRealPermissionsUsingError(Set<String> notAppliedPermission, ProjectModel projectModel) {
        String aclPermissionsSubscribeHelpUrl = HosProjectMgmtBundle.message("agc.apply.acl.url", AutoSignParam.getInstance().getProjectId(), AutoSignParam.getInstance().getAppId(), "&projectSettingTab=aclPermission");
        String aclPermissionsSubscribeHelpBody = "<a href=\"" + aclPermissionsSubscribeHelpUrl + "\">" + HosProjectMgmtBundle.message("acl.real.subscribe.text", new Object[0]) + "</a>";
        String aclPermissionsCanApplyHelpUrl = "<a href=\"" + HelpUrlPathServiceImpl.getInstance().getDevelopUrl("auto.sign.help.details.url") + "\">" + HosProjectMgmtBundle.message("acl.real.learn.more.text", new Object[0]) + "</a>";
        String noticeContent = HosProjectMgmtBundle.message("acl.real.permissions.warn", PermissionUtil.getContentWithSeparator(notAppliedPermission), aclPermissionsSubscribeHelpBody, aclPermissionsCanApplyHelpUrl);
        PermissionUtil.showRealAclPermissionError(noticeContent, aclPermissionsSubscribeHelpUrl, projectModel);
    }

    private static void showRealAclPermissionError(String noticeContent, String defaultUrl, ProjectModel projectModel) {
        AtomicBoolean confirmed = new AtomicBoolean(false);
        ApplicationManager.getApplication().invokeAndWait(() -> confirmed.set(((OkCancelDialogBuilder)((OkCancelDialogBuilder)((OkCancelDialogBuilder)MessageDialogBuilder.okCancel((String)NOTICE_TITLE, (String)noticeContent).icon(Messages.getErrorIcon())).yesText(HosProjectMgmtBundle.message("acl.real.permission.submit", new Object[0]))).noText(HosProjectMgmtBundle.message("acl.real.permission.cancel", new Object[0]))).ask(projectModel.getProject())), ModalityState.stateForComponent((Component)SignManager.getInstance().getRootPanel()));
        if (confirmed.get()) {
            BrowserUtil.browse((String)defaultUrl);
        }
    }

    public static void showTemporarilyProfileWarn(ResultInfo resultInfo, final Project project) {
        String noticeContent = HosProjectMgmtBundle.message("acl.temporarily.profile.warn.text", new Object[0]);
        if (!PropertiesComponent.getInstance((Project)project).getBoolean(ACL_TEMPORARILY_PROFILE_WARN, true)) {
            return;
        }
        ApplicationManager.getApplication().invokeAndWait(() -> Messages.showDialog((Project)project, (String)noticeContent, (String)NOTICE_TITLE, (String[])new String[]{"OK"}, (int)0, (Icon)Messages.getWarningIcon(), (DialogWrapper.DoNotAskOption)new DialogWrapper.DoNotAskOption(){

            public boolean isToBeShown() {
                return PropertiesComponent.getInstance((Project)project).getBoolean(PermissionUtil.ACL_TEMPORARILY_PROFILE_WARN, true);
            }

            public void setToBeShown(boolean toBeShown, int exitCode) {
                PropertiesComponent.getInstance((Project)project).setValue(PermissionUtil.ACL_TEMPORARILY_PROFILE_WARN, "" + toBeShown);
            }

            public boolean canBeHidden() {
                return PropertiesComponent.getInstance((Project)project).getBoolean(PermissionUtil.ACL_TEMPORARILY_PROFILE_WARN, true);
            }

            public boolean shouldSaveOptionsOnCancel() {
                return true;
            }

            @NlsContexts.Checkbox
            @NotNull
            public String getDoNotShowMessage() {
                String string = ExecutionBundle.message((String)"don.t.ask.again", (Object[])new Object[0]);
                if (string == null) {
                    2.$$$reportNull$$$0(0);
                }
                return string;
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/deveco/projectmgmt/hos/signature/util/PermissionUtil$2", "getDoNotShowMessage"));
            }
        }), ModalityState.stateForComponent((Component)SignManager.getInstance().getRootPanel()));
        SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.TEMPORARILY_CER, new Object[0]);
    }

    public static boolean showShouNotUseAutoSignWarn(Project project, Set<String> profileCapabilitiesList, ApiVersion apiVersion) {
        if (apiVersion.compareTo(TemplateConstant.FULL_API_VERSION_20) >= 0) {
            return true;
        }
        if (!PropertiesComponent.getInstance((Project)project).getBoolean(ACCOUNT_MANUAL_WARN, true)) {
            return true;
        }
        Set<String> capabilityWithAccount = profileCapabilitiesList.stream().filter(ACCOUNT_KIT_SET::contains).map(capability -> ProjectMgmtConfigBundle.getBundleConfig((String)("capability." + capability), (Object[])new Object[0])).collect(Collectors.toSet());
        if (capabilityWithAccount.isEmpty()) {
            return true;
        }
        String accountKitManualSignUrl = HelpUrlPathServiceImpl.getInstance().getDevelopUrl("account.manual.sign.url");
        String accountKitManualSignBody = "<a href=\"" + accountKitManualSignUrl + "\">" + HosProjectMgmtBundle.message("capabilities.manual.sign.text", new Object[0]) + "</a>";
        String noticeContent = HosProjectMgmtBundle.message("capability.use.manual.sign.warn.text", PermissionUtil.getContentWithSeparator(capabilityWithAccount), accountKitManualSignBody);
        boolean confirmed = PermissionUtil.showCommonWarning(project, noticeContent, HosProjectMgmtBundle.message("capabilities.manual.continue.text", new Object[0]), HosProjectMgmtBundle.message("capabilities.manual.cancel.text", new Object[0]), ACCOUNT_MANUAL_WARN);
        if (confirmed) {
            BrowserUtil.browse((String)accountKitManualSignUrl);
        }
        return confirmed;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/deveco/projectmgmt/hos/signature/util/PermissionUtil", "getReqPermissions"));
    }
}

