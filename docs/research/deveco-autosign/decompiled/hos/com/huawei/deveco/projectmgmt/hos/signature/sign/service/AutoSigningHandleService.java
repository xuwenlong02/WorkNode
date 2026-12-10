/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.certificate.util.FilePermissionUtil
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.ParseProfileFileException
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.SignException
 *  com.huawei.deveco.projectmgmt.ohos.signature.model.ProfileInfo
 *  com.huawei.deveco.projectmgmt.ohos.signature.model.ProfileInfo$AclsInfo
 *  com.huawei.deveco.projectmgmt.ohos.signature.model.ProfileInfo$Capability
 *  com.huawei.deveco.projectmgmt.ohos.signature.model.ProfileInfo$KitsInfo
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.ParseProfileUtil
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosMaterial
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.service;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.certificate.util.FilePermissionUtil;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AutoSignParam;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityService;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.AppBriefInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DeviceInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DownloadUrlList;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.HarmonyCertInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.HarmonyCertListResp;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.resources.SignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.AutoGenerateKeyCSRUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.DeviceInfoUploadUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.LocalStoreUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.SigningConfigsUtil;
import com.huawei.deveco.projectmgmt.hos.signature.util.CapabilityUtil;
import com.huawei.deveco.projectmgmt.hos.signature.util.ConvertUtil;
import com.huawei.deveco.projectmgmt.hos.signature.util.PermissionUtil;
import com.huawei.deveco.projectmgmt.hos.utils.SignTraceUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.common.ParseProfileFileException;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.model.ProfileInfo;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.ParseProfileUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosMaterial;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;
import org.apache.commons.lang3.StringUtils;

public class AutoSigningHandleService {
    private static final Logger LOGGER = Logger.getInstance(AutoSigningHandleService.class);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private static final String GENERATE_KEY = "generateKey";
    private static final String GENERATE_CSR = "generateCSR";
    private static final int SLEEP_TIME = 10;
    private ResultInfo configResult = new ResultInfo();
    private Map<String, String> cacheTeamMap;
    private final Map<String, String> cacheLastSelectedTeams = new ConcurrentHashMap<String, String>();

    public void clear() {
        this.configResult = new ResultInfo();
    }

    public ResultInfo autoDebugSign(String currentTeamId, Project myProject) {
        if (StringUtils.isNotEmpty((CharSequence)currentTeamId)) {
            this.setConfigResultTeamMap(myProject);
            if (!this.configResult.isSuccess()) {
                return this.configResult;
            }
            AutoSignParam.getInstance().setTeamId(currentTeamId);
            this.cacheLastSelectedTeams.put(myProject.getBasePath(), currentTeamId);
            return this.generateAgcAutoSignFile(this.configResult, currentTeamId, myProject, null);
        }
        this.initCacheTeamMap(myProject);
        if (!this.configResult.isSuccess()) {
            return this.configResult;
        }
        String projectPath = myProject.getBasePath();
        String teamId = this.getSignTeamId(projectPath);
        AutoSignParam.getInstance().setTeamId(teamId);
        this.cacheLastSelectedTeams.put(projectPath, teamId);
        return this.generateAgcAutoSignFile(this.configResult, teamId, myProject, null);
    }

    public String getLastSelectedTeamByProject(String projectPath) {
        return this.cacheLastSelectedTeams.getOrDefault(projectPath, "");
    }

    private String getSignTeamId(String projectPath) {
        String signTeamId = this.getLastSelectedTeamByProject(projectPath);
        if (StringUtil.isEmpty((String)signTeamId) || !this.cacheTeamMap.containsKey(signTeamId)) {
            signTeamId = (String)this.cacheTeamMap.keySet().stream().findFirst().get();
        }
        return signTeamId;
    }

    private void initCacheTeamMap(Project project) {
        Map<String, String> teamMap = SERVICE.getUserTeamList(project);
        if (teamMap.isEmpty() && !LoginAccount.getInstance().isRealName()) {
            teamMap.put(LoginAccount.getInstance().getUserId(), LoginAccount.getInstance().getHdxhdxwv());
        }
        if (teamMap.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(this.configResult, SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO, new Object[0]);
            return;
        }
        this.configResult.setTeamMap(teamMap);
        this.cacheTeamMap = teamMap;
    }

    private void setConfigResultTeamMap(Project project) {
        if (this.cacheTeamMap == null) {
            this.initCacheTeamMap(project);
            return;
        }
        this.configResult.setTeamMap(this.cacheTeamMap);
    }

    public ResultInfo generateAgcAutoSignFile(ResultInfo resultInfo, String teamId, Project myProject, ResultInfo deviceResultInfo) {
        boolean hasApplyingInLocal;
        if (!this.handleRegisteredApp(resultInfo, teamId, myProject)) {
            return resultInfo;
        }
        Optional<List<DeviceInfo>> deviceInfoOp = SERVICE.getDeviceList(teamId, myProject);
        if (deviceInfoOp.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_ADD_DEVICE, new Object[0]);
            return resultInfo;
        }
        ResultInfo newResultInfo = deviceResultInfo == null ? SERVICE.getHarmonyDeviceInfo() : deviceResultInfo;
        List<DeviceInfo> deviceInfos = deviceInfoOp.get();
        if (deviceInfos.isEmpty() && !newResultInfo.isSuccess()) {
            return newResultInfo;
        }
        if (!this.getCheckPermissionResult(resultInfo)) {
            return resultInfo;
        }
        if (ProjectUtil.isAtomicService((ProjectModel)SignConfigManager.getInstance().getProjectModel()) && !this.validateASBundleName(resultInfo)) {
            return resultInfo;
        }
        if (!this.needRegenerateSignCommon(resultInfo, newResultInfo.getDeviceInfoMap(), teamId)) {
            return SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_NEED_RESIGN, new Object[0]);
        }
        SignManager.getInstance().setRepeatBundleName(AutoSignParam.getInstance().getBundleName());
        this.generateCertificate(resultInfo, teamId, myProject);
        if (!resultInfo.isSuccess()) {
            LOGGER.info(resultInfo.getResultContent());
            this.deleteLocalSignFiles();
            SignManager.getInstance().setRepeatBundleName("");
            return resultInfo;
        }
        this.registerDevice(teamId, resultInfo, newResultInfo, myProject);
        if (!resultInfo.isSuccess()) {
            return resultInfo;
        }
        this.generateTestProfileFile(teamId, resultInfo, myProject);
        if (!resultInfo.isSuccess()) {
            return resultInfo;
        }
        AutoSignParam autoSignParam = AutoSignParam.getInstance();
        Set<String> localAclPermissions = autoSignParam.getAclPermissionSet();
        Optional<Set<String>> applyingAclPermission = PermissionUtil.getAclPermissionSetFromUrl(CommonUtil.getCloudRequestUrl("user.permission.apply"));
        boolean bl = hasApplyingInLocal = applyingAclPermission.isPresent() && !Collections.disjoint(localAclPermissions, (Collection)applyingAclPermission.get());
        if (hasApplyingInLocal) {
            PermissionUtil.showTemporarilyProfileWarn(resultInfo, myProject);
        }
        return resultInfo;
    }

    private boolean getCheckPermissionResult(ResultInfo resultInfo) {
        ProjectModel projectModel = SignManager.getInstance().getProjectModel();
        Set<String> projectReqPermissions = PermissionUtil.getAutoSignProjectReqPermissions(resultInfo, projectModel);
        if (!resultInfo.isSuccess()) {
            return false;
        }
        SignTraceUtil.traceACLPermission(projectReqPermissions, projectModel);
        this.doAclWarn(resultInfo, projectReqPermissions, projectModel);
        return resultInfo.isSuccess();
    }

    private boolean handleRegisteredApp(ResultInfo resultInfo, String teamId, Project myProject) {
        if (AutoSignParam.getInstance().isEnableCapability()) {
            this.autoSignWhenEnableCapability(resultInfo, teamId, myProject);
            return resultInfo.isSuccess();
        }
        return true;
    }

    private void autoSignWhenEnableCapability(ResultInfo resultInfo, String teamId, Project myProject) {
        String bundleName = AutoSignParam.getInstance().getBundleName();
        SigningConfigsUtil.checkIsPackageNameValid(resultInfo, teamId, bundleName, myProject, SERVICE);
        if (!resultInfo.getResultContent().isEmpty()) {
            return;
        }
        List<AppBriefInfo> appBriefInfoList = SERVICE.getAppBriefInfoList(myProject, teamId, AutoSignParam.getInstance().getBundleName());
        if (appBriefInfoList.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO, new Object[0]);
            return;
        }
        AppBriefInfo appBriefInfo = appBriefInfoList.get(0);
        if (appBriefInfo == null) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_GET_TEAM_INFO, new Object[0]);
            return;
        }
        if (1 != appBriefInfo.getPureFlag()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.APP_NOT_HARMONY_ERROR, new Object[0]);
            return;
        }
        AutoSignParam.getInstance().setAppId(appBriefInfo.getAppId());
        AutoSignParam.getInstance().setProjectId(appBriefInfo.getProjectId());
    }

    private boolean validateASBundleName(ResultInfo resultInfo) {
        try {
            AutoSignPathUtil.validateAtomicServiceBundleName((String)AutoSignParam.getInstance().getBundleName());
        }
        catch (SignException exception) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ATOMIC_BUNDLE_NAME_VALIDATE_ERROR, new Object[0]);
            resultInfo.setResultContent(exception.getErrorMessage());
            return false;
        }
        return true;
    }

    private void doAclWarn(ResultInfo resultInfo, Set<String> projectReqPermissions, ProjectModel projectModel) {
        if (StringUtils.isNotBlank((CharSequence)AutoSignParam.getInstance().getPath())) {
            return;
        }
        AutoSignParam.getInstance().setAclPermissionSet(projectReqPermissions);
        if (!AutoSignParam.getInstance().isEnableCapability()) {
            PermissionUtil.aclPermissionsUsingWarn(resultInfo, projectReqPermissions, projectModel);
        } else {
            PermissionUtil.checkAclPermissionWithCapability(resultInfo, projectReqPermissions, projectModel);
        }
    }

    private void deleteLocalSignFiles() {
        String autoSignFilePathPrefix = CommonUtil.getAutoSignFilePath();
        CommonUtil.deleteFile(autoSignFilePathPrefix + ".p12");
        CommonUtil.deleteFile(autoSignFilePathPrefix + ".cer");
        CommonUtil.deleteFile(autoSignFilePathPrefix + ".csr");
        CommonUtil.deleteFile(autoSignFilePathPrefix + ".p7b");
    }

    private void generateCertificate(ResultInfo resultInfo, String teamId, Project myProject) {
        this.deleteLocalSignFiles();
        AutoSigningHandleService.deleteRemoteSignData(resultInfo, teamId, myProject);
        this.autoGenerateKeyAndCSR(resultInfo);
        if (!resultInfo.isSuccess()) {
            return;
        }
        String certificateContent = AutoSigningConfigsService.getLocalFileContent(CommonUtil.getAutoSignFilePath() + ".csr");
        SERVICE.addCertificate(teamId, resultInfo, myProject, certificateContent, "1");
        if (!resultInfo.isSuccess()) {
            return;
        }
        Optional<HarmonyCertListResp> harmonyCertListResp = SERVICE.getCertificateList(teamId, myProject);
        if (harmonyCertListResp.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_DOWNLOAD_CER, new Object[0]);
            return;
        }
        for (HarmonyCertInfo harmonyCertInfo : harmonyCertListResp.get().getCertList()) {
            if (!harmonyCertInfo.getCertName().equals(CommonUtil.getAutoSignCerFileName(teamId, ".cer"))) continue;
            boolean[] hasPermission = new boolean[]{true};
            String filePath = CommonUtil.getAutoSignFilePath() + ".cer";
            Optional<DownloadUrlList> downloadUrlList = SERVICE.getDownLoadList(teamId, harmonyCertInfo.getCertObjectId(), myProject, hasPermission);
            if (!SERVICE.download(downloadUrlList, filePath, resultInfo)) {
                if (!hasPermission[0]) {
                    SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_AGC_PERMISSION, new Object[0]);
                    return;
                }
                if (StringUtils.isEmpty((CharSequence)resultInfo.getResultContent()) && hasPermission[0]) {
                    SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_DOWNLOAD_CER, new Object[0]);
                    return;
                }
                return;
            }
            if (!SERVICE.checkCertificateValidate()) {
                LOGGER.info(HosProjectMgmtBundle.message("auto.sign.file.error", new Object[0]));
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CER_OR_PROFILE_INVALID, new Object[0]);
                return;
            }
            resultInfo.getCertList().add(harmonyCertInfo.getId());
            break;
        }
        if (resultInfo.getCertList().isEmpty()) {
            resultInfo.setSuccess(false);
        }
    }

    private static void deleteRemoteSignData(ResultInfo resultInfo, String teamId, Project myProject) {
        Optional<HarmonyCertListResp> harmonyCertListResp = SERVICE.getCertificateList(teamId, myProject);
        if (harmonyCertListResp.isEmpty()) {
            return;
        }
        String autoSignCerFileName = CommonUtil.getAutoSignCerFileName(teamId, ".cer");
        Optional<HarmonyCertInfo> harmonyCertInfo = harmonyCertListResp.get().getCertList().stream().filter(certInfo -> Objects.equals(certInfo.getCertName(), autoSignCerFileName)).findFirst();
        if (harmonyCertInfo.isEmpty()) {
            return;
        }
        if (!SERVICE.deleteCertificate(teamId, harmonyCertInfo.get().getId(), myProject)) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_DOWNLOAD_CER, new Object[0]);
        }
    }

    private void autoGenerateKeyAndCSR(ResultInfo resultInfo) {
        if (StringUtils.isEmpty((CharSequence)CommonUtil.getUserHome())) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_HOME_PATH_INVALID, new Object[0]);
            return;
        }
        this.autoGenerateKeyForCSR(resultInfo);
        if (!resultInfo.isSuccess()) {
            return;
        }
        this.autoPrepareGenerateCSR(resultInfo);
    }

    private void autoGenerateKeyForCSR(ResultInfo resultInfo) {
        try {
            boolean isSuccess = AutoGenerateKeyCSRUtil.generateKeyOrCSR(SigningConfigsUtil.getAutoGenerateKeyCommand(), GENERATE_KEY);
            if (!isSuccess) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_GENERATE_KEY, new Object[0]);
                return;
            }
            String keyStorePath = CommonUtil.getAutoSignFilePath() + ".p12";
            FilePermissionUtil.changeFilePermission((String)keyStorePath);
        }
        catch (IOException | InterruptedException e) {
            LOGGER.info(e.getMessage());
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_GENERATE_KEY, new Object[0]);
        }
    }

    private void autoPrepareGenerateCSR(ResultInfo resultInfo) {
        try {
            boolean isSuccess = AutoGenerateKeyCSRUtil.generateKeyOrCSR(SigningConfigsUtil.getAutoCSRCommand(), GENERATE_CSR);
            if (!isSuccess) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_GENERATE_CSR, new Object[0]);
                return;
            }
            String csrPath = CommonUtil.getAutoSignFilePath() + ".p12";
            FilePermissionUtil.changeFilePermission((String)csrPath);
        }
        catch (IOException | InterruptedException e) {
            LOGGER.info(e.getMessage());
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_GENERATE_CSR, new Object[0]);
        }
    }

    private void generateTestProfileFile(String teamId, ResultInfo resultInfo, Project project) {
        LocalStoreUtil.store(project, "auto_debug_device_list", ConvertUtil.convertList2Str(resultInfo.getDeviceList()));
        LocalStoreUtil.store(project, "auto_debug_cert_list", ConvertUtil.convertList2Str(resultInfo.getCertList()));
        String url = AutoSignParam.getInstance().isEnableCapability() ? CommonUtil.getCloudRequestUrl("add.real.provision") : CommonUtil.getCloudRequestUrl("add.test.provision");
        SERVICE.addProvision(url, teamId, project, resultInfo, AutoSignParam.getInstance().getBundleName());
        if (StringUtils.isEmpty((CharSequence)resultInfo.getResultContent()) && !resultInfo.getResult().isEmpty()) {
            String filePath = CommonUtil.getAutoSignFilePath() + ".p7b";
            boolean[] hasPermission = new boolean[]{true};
            Optional<DownloadUrlList> downloadUrlList = SERVICE.getDownLoadList(teamId, resultInfo.getResult().getFirst(), project, hasPermission);
            if (!SERVICE.download(downloadUrlList, filePath, resultInfo)) {
                if (!hasPermission[0]) {
                    SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_AGC_PERMISSION, new Object[0]);
                    return;
                }
                if (StringUtils.isEmpty((CharSequence)resultInfo.getResultContent()) && hasPermission[0]) {
                    SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_DOWNLOAD_PROFILE, new Object[0]);
                    return;
                }
                this.deleteProvision(teamId, resultInfo);
                return;
            }
            this.deleteProvision(teamId, resultInfo);
            String cerFile = CommonUtil.getAutoSignFilePath() + ".cer";
            String certificateContent = AutoSigningConfigsService.getLocalFileContent(cerFile);
            String profileFilePath = CommonUtil.getAutoSignFilePath() + ".p7b";
            String profileContent = AutoSigningConfigsService.getLocalFileContent(profileFilePath);
            String storeFile = CommonUtil.getAutoSignFilePath() + ".p12";
            SERVICE.checkCertificateInProfile(resultInfo, profileContent, certificateContent, storeFile);
            if (!resultInfo.isSuccess() || !this.showProfileCorrectWarn(profileFilePath, resultInfo)) {
                this.deleteLocalSignFiles();
            }
        }
    }

    private void deleteProvision(String teamId, ResultInfo resultInfo) {
        boolean result2 = SERVICE.deleteProvision(teamId, resultInfo.getProvisionId());
        if (!result2) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.PROFILE_NAME_REPEAT, resultInfo.getProvisionName(), HosProjectMgmtBundle.message("auto.sign.agc.provision", new Object[0]));
        }
    }

    private boolean showProfileCorrectWarn(String profileFilePath, ResultInfo checkResult) {
        if (!AutoSignParam.getInstance().isEnableCapability()) {
            return true;
        }
        ProjectModel projectModel = SignManager.getInstance().getProjectModel();
        ProfileInfo profileInfo = this.parseProfileInfo(projectModel, profileFilePath);
        if (profileInfo == null) {
            return true;
        }
        Set<String> profileCapabilitiesList = profileInfo.getKitsInfo().getP7bKits().stream().map(ProfileInfo.Capability::getCapability).collect(Collectors.toSet());
        boolean result2 = PermissionUtil.showShouNotUseAutoSignWarn(projectModel.getProject(), profileCapabilitiesList, projectModel.getFullCompatibleSdkVersion());
        SignatureCodeInfo.setCodeMessage(checkResult, result2 ? SignatureCodeInfo.ACCOUNT_KIT_CONTINUE : SignatureCodeInfo.ACCOUNT_KIT_ABORT, new Object[0]);
        return result2;
    }

    private void registerDevice(String teamId, ResultInfo resultInfo, ResultInfo deviceResultInfo, Project project) {
        Optional<List<DeviceInfo>> afterAddDeviceInfoOp;
        resultInfo.setDeviceInfoMap(deviceResultInfo.getDeviceInfoMap());
        Map<String, String> deviceMap = resultInfo.getDeviceInfoMap();
        Optional<List<DeviceInfo>> deviceInfoOp = SERVICE.getDeviceList(teamId, project);
        if (deviceInfoOp.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_ADD_DEVICE, new Object[0]);
            return;
        }
        List<DeviceInfo> deviceInfos = deviceInfoOp.get();
        if (deviceInfos.isEmpty()) {
            for (Map.Entry<String, String> entry : deviceMap.entrySet()) {
                SERVICE.addDevice(resultInfo, teamId, entry.getKey(), entry.getValue(), project);
                if (resultInfo.isSuccess()) continue;
                return;
            }
        } else {
            for (Map.Entry<String, String> entry : deviceMap.entrySet()) {
                this.batchAddDevice(deviceInfos, entry, teamId, resultInfo, project);
                if (resultInfo.isSuccess()) continue;
                return;
            }
        }
        if ((afterAddDeviceInfoOp = SERVICE.getDeviceList(teamId, project)).isPresent()) {
            for (DeviceInfo deviceInfo : afterAddDeviceInfoOp.get()) {
                resultInfo.getDeviceList().add(deviceInfo.getId());
            }
        }
        if (resultInfo.getDeviceList().isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_ADD_DEVICE, new Object[0]);
        }
        DeviceInfoUploadUtil.uploadDeviceInfoList(deviceResultInfo, SERVICE);
    }

    private void batchAddDevice(List<DeviceInfo> deviceList, Map.Entry<String, String> entry, String teamId, ResultInfo resultInfo, Project project) {
        for (int i = 0; i < deviceList.size() && !entry.getKey().equals(deviceList.get(i).getUdid()); ++i) {
            if (i != deviceList.size() - 1) continue;
            SERVICE.addDevice(resultInfo, teamId, entry.getKey(), entry.getValue(), project);
            if (resultInfo.isSuccess()) continue;
            return;
        }
    }

    private boolean needRegenerateSignCommon(ResultInfo resultInfo, Map<String, String> deviceInfoMap, String teamId) {
        String storeFile = CommonUtil.getAutoSignFilePath() + ".p12";
        String csrFile = CommonUtil.getAutoSignFilePath() + ".csr";
        String cerFile = CommonUtil.getAutoSignFilePath() + ".cer";
        String profileFile = CommonUtil.getAutoSignFilePath() + ".p7b";
        if (!(new File(storeFile).exists() && new File(csrFile).exists() && new File(cerFile).exists() && new File(profileFile).exists() || !this.isFileExists(storeFile, csrFile, cerFile, profileFile))) {
            return true;
        }
        if (this.shouldRegenerateWithProfileContent(profileFile, deviceInfoMap, teamId)) {
            return true;
        }
        String profileContent = AutoSigningConfigsService.getLocalFileContent(profileFile);
        String certificateContent = AutoSigningConfigsService.getLocalFileContent(cerFile);
        SERVICE.containCerInProfile(resultInfo, profileContent, certificateContent);
        if (!resultInfo.isSuccess()) {
            return true;
        }
        if (!this.checkWhetherGenerateSign(resultInfo, storeFile, cerFile, profileFile, certificateContent)) {
            return false;
        }
        String result2 = SERVICE.getCerFingerprint(storeFile, CommonUtil.getStoreKey(), SignatureMgmtBundle.message("debug.keyAlias", new Object[0]));
        return StringUtils.isEmpty((CharSequence)result2);
    }

    private boolean shouldRegenerateWithProfileContent(String profileFile, Map<String, String> deviceInfoMap, String teamId) {
        ProfileInfo profileInfo = this.parseProfileInfo(SignManager.getInstance().getProjectModel(), profileFile);
        if (profileInfo == null) {
            return true;
        }
        if (profileInfo.getDateInfo().isExpired()) {
            return true;
        }
        if (!profileInfo.getBundleNameInfo().isMatched()) {
            return true;
        }
        if (!teamId.equals(profileInfo.getBundleNameInfo().getDevelopId())) {
            LOGGER.warn("develop id mismatch");
            return true;
        }
        List deviceIds = profileInfo.getDeviceIds();
        if (deviceIds == null) {
            LOGGER.warn("deviceIds is null");
            return true;
        }
        for (String key : deviceInfoMap.keySet()) {
            if (deviceIds.contains(key)) continue;
            LOGGER.warn("deviceIds do not contain current device");
            return true;
        }
        if (this.isAclPermissionChanged(profileInfo.getAclsInfo())) {
            return true;
        }
        return AutoSignParam.getInstance().isEnableCapability() && this.isCapabilitiesChanged(profileInfo.getKitsInfo());
    }

    private ProfileInfo parseProfileInfo(ProjectModel projectModel, String profileFile) {
        ProfileInfo profileInfo = null;
        if (!(projectModel instanceof HvigorProjectModelV2)) {
            return profileInfo;
        }
        HvigorProjectModelV2 hvigorProjectModelV2 = (HvigorProjectModelV2)projectModel;
        JSONObject parseProfileParam = new JSONObject();
        parseProfileParam.put((Object)"isAutoSign", (Object)true);
        parseProfileParam.put((Object)"p7bPath", (Object)profileFile);
        parseProfileParam.put((Object)"bundleName", (Object)AutoSignParam.getInstance().getBundleName());
        try {
            profileInfo = ParseProfileUtil.parseProfileInfo((HvigorProjectModelV2)hvigorProjectModelV2, (JSONObject)parseProfileParam);
        }
        catch (ParseProfileFileException e) {
            LOGGER.warn("profile info is null");
        }
        return profileInfo;
    }

    private boolean isAclPermissionChanged(ProfileInfo.AclsInfo aclsInfo) {
        List localAcls;
        if (aclsInfo == null) {
            LOGGER.warn("aclsInfo is null");
            return true;
        }
        List p7bAcls = aclsInfo.getP7bAcls();
        return !Objects.equals(p7bAcls, localAcls = aclsInfo.getLocalAcls());
    }

    private boolean isCapabilitiesChanged(ProfileInfo.KitsInfo kitsInfo) {
        if (kitsInfo == null) {
            LOGGER.warn("kitsInfo is null");
            return true;
        }
        List p7bKits = kitsInfo.getP7bKits();
        if (p7bKits == null) {
            LOGGER.warn("p7bkitsInfo is null");
            return true;
        }
        Set p7bCapabilitiesList = p7bKits.stream().map(ProfileInfo.Capability::getCapability).collect(Collectors.toSet());
        JSONObject jsonObject = new JSONObject();
        jsonObject.put((Object)"bundleName", (Object)AutoSignParam.getInstance().getBundleName());
        jsonObject.put((Object)"teamId", (Object)AutoSignParam.getInstance().getTeamId());
        List<CapabilityService.Service> services = CapabilityUtil.filterCapabilityServiceInfo(CapabilityUtil.search(jsonObject, SignManager.getInstance().getProjectModel()), true);
        if (services == null) {
            return true;
        }
        HashSet<String> localCapabilitiesList = new HashSet<String>();
        this.addCapabilities(localCapabilitiesList, AutoSignParam.getInstance().getCapabilities());
        this.addCapabilities(localCapabilitiesList, services);
        return !Objects.equals(p7bCapabilitiesList, localCapabilitiesList);
    }

    private void addCapabilities(Set<String> localCapabilitiesList, List<CapabilityService.Service> capabilities) {
        capabilities.forEach(currentCapability -> localCapabilitiesList.add(currentCapability.getCapabilityKey()));
    }

    private boolean isFileExists(String storeFile, String csrFile, String cerFile, String profileFile) {
        String repeatBundleName = SignManager.getInstance().getRepeatBundleName();
        if (StringUtils.isNotEmpty((CharSequence)repeatBundleName) && repeatBundleName.equals(AutoSignParam.getInstance().getBundleName())) {
            try {
                TimeUnit.SECONDS.sleep(10L);
            }
            catch (InterruptedException e) {
                LOGGER.info("Pausing failed.");
            }
            return !new File(storeFile).exists() || !new File(csrFile).exists() || !new File(cerFile).exists() || !new File(profileFile).exists();
        }
        return true;
    }

    private boolean checkWhetherGenerateSign(ResultInfo resultInfo, String storeFile, String certPath, String profilePath, String certificateContent) {
        ProjectModel projectModel = SignManager.getInstance().getProjectModel();
        List signingConfigs = new ArrayList();
        if (projectModel instanceof HvigorProjectModelV2) {
            HvigorProjectModelV2 projectModelV2 = (HvigorProjectModelV2)projectModel;
            if (projectModelV2.getSigningConfigList() != null) {
                signingConfigs = projectModelV2.getSigningConfigList();
            }
        } else {
            LOGGER.error("load project structure error, cause:projectModel is null");
        }
        for (OhosSigningConfig signingConfig : signingConfigs) {
            OhosMaterial material;
            if (signingConfig.getMaterial() == null || signingConfig.getName() == null || !AutoSignParam.getInstance().getBundleName().equals(signingConfig.getBundleName()) || !storeFile.equals((material = signingConfig.getMaterial()).getStoreFile()) || !certPath.equals(material.getCertpath()) || !profilePath.equals(material.getProfile()) || !SignatureMgmtBundle.message("debug.keyAlias", new Object[0]).equals(signingConfig.getMaterial().getKeyAlias()) || AutoSigningHandleService.checkExitSign(resultInfo, signingConfig, storeFile, certificateContent)) continue;
            return false;
        }
        boolean isConsistent = AutoSigningHandleService.checkCerFingerprint(storeFile, CommonUtil.getStoreKey(), CommonUtil.getStoreKey(), "debugKey");
        if (!isConsistent) {
            SERVICE.checkCertificateInValidityPeriod(resultInfo, certificateContent, storeFile, CommonUtil.getStoreKey());
            if (resultInfo.isSuccess()) {
                LOGGER.info("The signature already exists and does not need to be regenerated.");
                return false;
            }
        }
        return true;
    }

    private static boolean checkExitSign(ResultInfo resultInfo, OhosSigningConfig signingConfig, String storeFile, String certificateContent) {
        boolean isConsistent = AutoSigningHandleService.checkCerFingerprint(storeFile, signingConfig.getMaterial().getStorePassword(), signingConfig.getMaterial().getKeyPassword(), "debugKey");
        if (!isConsistent) {
            SERVICE.checkCertificateInValidityPeriod(resultInfo, certificateContent, storeFile, SignManager.getInstance().getRepeatKey());
            if (resultInfo.isSuccess()) {
                LOGGER.info("The signature already exists and does not need to be regenerated.");
                return false;
            }
        }
        return true;
    }

    public static boolean checkCerFingerprint(String storeFile, String storePass, String keyPass, String alias) {
        String storePassword = SignConfigFuncUtil.getDecryptStorePassword((String)storeFile, (String)storePass);
        if (StringUtils.isEmpty((CharSequence)storePassword) || StringUtils.isEmpty((CharSequence)SignConfigFuncUtil.getDecryptStorePassword((String)storeFile, (String)keyPass))) {
            return true;
        }
        SignManager.getInstance().setRepeatKey(storePassword);
        return StringUtils.isEmpty((CharSequence)SERVICE.getCerFingerprint(storeFile, storePassword, alias));
    }
}

