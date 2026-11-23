/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.common.privacy.AgreementEventListener
 *  com.huawei.deveco.common.privacy.Constants
 *  com.huawei.deveco.common.privacy.PrivacyUtil
 *  com.huawei.deveco.common.privacy.SignatureInfo
 *  com.huawei.deveco.common.privacy.UserAgreement
 *  com.huawei.deveco.common.privacy.UserAgreement$Document
 *  com.intellij.ide.Prefs
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  org.apache.http.HttpResponse
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.hos.login.util;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.common.privacy.AgreementEventListener;
import com.huawei.deveco.common.privacy.Constants;
import com.huawei.deveco.common.privacy.PrivacyUtil;
import com.huawei.deveco.common.privacy.SignatureInfo;
import com.huawei.deveco.common.privacy.UserAgreement;
import com.huawei.deveco.hos.login.DevEcoOutput;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.hos.login.model.UserSignatureStatus;
import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.RefreshTokenService;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.util.hikeyutils.TimeUtil;
import com.intellij.ide.Prefs;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;
import javax.swing.SwingUtilities;
import org.apache.http.HttpResponse;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.jetbrains.annotations.Nullable;

public class TmsUtils {
    private static final Logger LOG = Logger.getInstance(TmsUtils.class);
    private static volatile TmsUtils instance;
    private final Project project;
    private UserSignatureStatus userSignatureStatus;
    private String acceptedVersion;

    private TmsUtils(Project project) {
        this.project = project;
    }

    public static synchronized TmsUtils getInstance(Project project) {
        if (instance == null) {
            instance = new TmsUtils(project);
        }
        return instance;
    }

    public void handlePrivacyAgreement(Project myProject) {
        if (!PrivacyUtil.getCivilVersion().equals(Prefs.get((String)"Huawei.privacy_policy.hmos_regional_location", null))) {
            LOG.info("showPrivateDialog for HMOS_REGIONAL_LOCATION");
            this.showPrivateDialog();
            return;
        }
        this.acceptedVersion = Prefs.get((String)this.getAcceptedVersionKey("hmos_accepted_version"), (String)"");
        String usageSelect = Prefs.get((String)Constants.DATA_SELECT, null);
        if (CommonUtils.isEmpty(this.acceptedVersion) || CommonUtils.isEmpty(usageSelect)) {
            LOG.info("showPrivateDialog for empty acceptedVersion or usageSelect");
            this.showPrivateDialog();
            return;
        }
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            UserAgreement userAgreement = new UserAgreement();
            int latestPrivacyStatementVersion = userAgreement.getLatestPrivacyStatementVersion();
            String lastedVersion = String.valueOf(latestPrivacyStatementVersion);
            if (!UserAgreement.getLatestDocument().isAccepted() && CommonUtils.compareVersion(lastedVersion, this.acceptedVersion)) {
                LOG.info("showPrivateDialog for unsigned");
                ApplicationManager.getApplication().invokeLater(this::showPrivateDialog);
                return;
            }
            this.acceptedVersion = lastedVersion;
            String userid = Prefs.get((String)this.getAcceptedVersionKey("hmos_user_id"), (String)"");
            if (CommonUtils.isEmpty(userid)) {
                this.uploadLocalProtocol();
                this.signAgreement();
                return;
            }
            try {
                this.checkSign(myProject, userid);
            }
            catch (JSONException e) {
                LOG.warn("json error,check sign fail.");
            }
        });
    }

    private void checkSign(Project myProject, String userid) {
        JSONArray signInfo;
        String responseString = this.checkSignHistory();
        if (CommonUtils.isEmpty(responseString)) {
            this.uploadLocalProtocol();
            return;
        }
        try {
            JSONObject resultJO = JSONObject.parseObject((String)responseString);
            if ("session timeout".endsWith(String.valueOf(resultJO.get("error")))) {
                RefreshTokenService.getInstance().refresh(myProject);
                responseString = this.checkSignHistory();
                resultJO = JSONObject.parseObject((String)responseString);
            }
            if ("access forbidden".equals(resultJO.getString("error"))) {
                this.outWarningText(this.project, I18nBundle.message("CHECK_SIGN_ACCESS_FORBIDDEN", new Object[0]));
                return;
            }
            if ("session timeout".endsWith(String.valueOf(resultJO.get("error")))) {
                this.outWarningText(this.project, I18nBundle.message("CHECK_SIGN_SESSION_TIMEOUT", new Object[0]));
                return;
            }
            if (resultJO.getInteger("errorCode") != 0) {
                return;
            }
            signInfo = resultJO.getJSONArray("signInfo");
        }
        catch (JSONException e) {
            LOG.warn("json parser error,check sign fail.");
            return;
        }
        if (userid.equals(LoginAccount.getInstance().getUserId())) {
            if (!this.userSigned(signInfo)) {
                this.uploadLocalProtocol();
                this.signAgreement();
            } else {
                this.signStatus(signInfo, true);
            }
        } else if (!this.userSigned(signInfo)) {
            ApplicationManager.getApplication().invokeLater(this::showPrivateDialog);
        } else {
            this.signStatus(signInfo, false);
        }
    }

    private void outWarningText(@Nullable Project project, String content) {
        if (project == null) {
            LOG.info(content);
        } else {
            DevEcoOutput.outWarningTextToDevEcoOutput(project, content);
        }
    }

    private boolean userSigned(JSONArray signInfo) {
        if (signInfo != null && signInfo.size() > 0) {
            for (int i = 0; i < signInfo.size(); ++i) {
                boolean isAgree = signInfo.getJSONObject(i).getBooleanValue("isAgree");
                if (!isAgree) continue;
                return true;
            }
        }
        return false;
    }

    private void signStatus(JSONArray signInfo, boolean isSelf) {
        for (int i = 0; i < signInfo.size(); ++i) {
            Integer agrType = signInfo.getJSONObject(i).getInteger("agrType");
            if ((long)agrType.intValue() != 10612L) continue;
            ClassLoader backup = Thread.currentThread().getContextClassLoader();
            Thread.currentThread().setContextClassLoader(UserSignatureStatus.class.getClassLoader());
            JSONObject jsonObject = signInfo.getJSONObject(i);
            this.userSignatureStatus = (UserSignatureStatus)jsonObject.toJavaObject(UserSignatureStatus.class, new JSONReader.Feature[0]);
            Thread.currentThread().setContextClassLoader(backup);
            break;
        }
        if (this.userSignatureStatus != null) {
            this.dealVersion(this.acceptedVersion, this.userSignatureStatus, isSelf);
        }
    }

    private void dealVersion(String localSignedVersion, UserSignatureStatus userSignatureStatus, boolean isSelf) {
        if (CommonUtils.compareVersion(localSignedVersion, String.valueOf(userSignatureStatus.getVersion()))) {
            this.uploadLocalProtocol();
            if (isSelf) {
                this.signAgreement();
            } else {
                this.uploadLocalProtocol();
            }
        } else if (isSelf) {
            LoginAccount.getInstance().setAgree(true);
        } else {
            this.uploadLocalProtocol(userSignatureStatus.getSignTime());
            LoginAccount.getInstance().setAgree(true);
        }
    }

    private String checkSignHistory() {
        String agreementUrl = IdeProperties.getTmsUrl("user.url");
        try {
            HashMap<String, Object> map = new HashMap<String, Object>();
            map.put("nsp_svc", "as.user.query");
            map.put("request", CommonUtils.getAgrParams().toString());
            map.put("access_token", LoginAccount.getInstance().getAccessToken());
            CloseableHttpResponse closeableHttpResponse = HttpClient.getInstance().doPost(agreementUrl, null, map, HttpClient.getInstance().getRequestConfig(false, agreementUrl));
            return HttpClient.getInstance().getString((HttpResponse)closeableHttpResponse);
        }
        catch (IOException e) {
            return "";
        }
    }

    private void signAgreement() {
        SignatureInfo signatureInfo = new SignatureInfo();
        signatureInfo.setAgree(Boolean.valueOf(true));
        signatureInfo.setBranchId(Integer.valueOf(0));
        signatureInfo.setAgrType(Short.valueOf((short)10612));
        signatureInfo.setCountry(UserAgreement.getCountryCode());
        signatureInfo.setLanguage("en_gb");
        ArrayList<SignatureInfo> signatureInfos = new ArrayList<SignatureInfo>();
        signatureInfos.add(signatureInfo);
        JSONArray signInfoArray = new JSONArray();
        for (SignatureInfo signatureInfo1 : signatureInfos) {
            Short agrType = signatureInfo1.getAgrType();
            String country = signatureInfo1.getCountry();
            Integer branchId = signatureInfo1.getBranchId();
            String language = signatureInfo1.getLanguage();
            Boolean isAgree = signatureInfo1.getAgree();
            JSONObject jsonObject1 = new JSONObject();
            jsonObject1.put((Object)"agrType", (Object)agrType);
            jsonObject1.put((Object)"country", (Object)country);
            jsonObject1.put((Object)"branchId", (Object)branchId);
            jsonObject1.put((Object)"language", (Object)language);
            jsonObject1.put((Object)"isAgree", (Object)isAgree);
            signInfoArray.add((Object)jsonObject1);
        }
        JSONObject signInfoObj = new JSONObject();
        signInfoObj.put((Object)"signInfo", (Object)signInfoArray);
        HashMap<String, Object> map = new HashMap<String, Object>();
        map.put("nsp_svc", "as.user.sign");
        map.put("request", signInfoObj.toString());
        map.put("access_token", LoginAccount.getInstance().getAccessToken());
        this.signAgreementTask(map);
    }

    private void signAgreementTask(Map<String, Object> map) {
        String agreementUrl = IdeProperties.getTmsUrl("user.url");
        try (CloseableHttpResponse closeableHttpResponse = HttpClient.getInstance().doPost(agreementUrl, null, map, HttpClient.getInstance().getRequestConfig(false, agreementUrl));){
            String string = HttpClient.getInstance().getString((HttpResponse)closeableHttpResponse);
            JSONObject parseObject = JSONObject.parseObject((String)string);
            Integer errorCode = parseObject.getInteger("errorCode");
            if (errorCode != null && errorCode == 0) {
                LOG.info("Agreement signed successfully");
                LoginAccount.getInstance().setAgree(true);
            } else {
                LOG.warn("Agreement signed Failed");
                LoginAccount.getInstance().setAgree(true);
            }
        }
        catch (JSONException | IOException e) {
            LOG.warn(e.getMessage());
            if (this.project != null) {
                DevEcoOutput.outWarningTextToDevEcoOutput(this.project, I18nBundle.message("SIGN_AGREEMENT_WARNING_TEXT", new Object[0]));
            }
            LoginAccount.getInstance().setAgree(true);
        }
    }

    private void uploadLocalProtocol(Long acceptedTime) {
        this.uploadLocalProtocol();
        if (acceptedTime != null) {
            String signTime = TimeUtil.formatTimeStamp(acceptedTime);
            Prefs.put((String)this.getAcceptedVersionKey("hmos_accepted_time"), (String)signTime);
            Prefs.put((String)this.getAcceptedVersionKey("useragreement_hmos_accepted_time"), (String)signTime);
        }
    }

    private void uploadLocalProtocol() {
        UserAgreement userAgreement = new UserAgreement();
        int latestPrivacyStatementVersion = userAgreement.getLatestPrivacyStatementVersion();
        String latestUserAgreementVersion = UserAgreement.getLatestUserAgreementDocument().getVersion().toString();
        Prefs.put((String)this.getAcceptedVersionKey("hmos_accepted_version"), (String)String.valueOf(latestPrivacyStatementVersion));
        Prefs.put((String)this.getAcceptedVersionKey("hmos_user_id"), (String)LoginAccount.getInstance().getUserId());
        Prefs.put((String)this.getAcceptedVersionKey("useragreement_hmos_accepted_version"), (String)latestUserAgreementVersion);
        Prefs.put((String)"Huawei.privacy_policy.hmos_regional_location", (String)PrivacyUtil.getCivilVersion());
    }

    public void showPrivateDialog() {
        if ("CN".equals(PrivacyUtil.getCivilVersion())) {
            UserAgreement.updateCachedContentToLatestBundledVersion();
            UserAgreement.Document agreement = UserAgreement.getLatestDocument();
            PrivacyUtil.showEndUserAgreementText((String)agreement.getText(), (boolean)agreement.isPrivacyPolicy(), (boolean)true, (AgreementEventListener)this.getAgreementEventListener());
        } else if ("EU".equals(PrivacyUtil.getCivilVersion())) {
            UserAgreement.Document agreement = UserAgreement.getOverseasDocument((String)"EU");
            this.showDialogContent(agreement);
        } else {
            UserAgreement.Document agreement = UserAgreement.getOverseasDocument((String)"HK");
            this.showDialogContent(agreement);
        }
    }

    private void showDialogContent(final UserAgreement.Document agreement) {
        SwingUtilities.invokeLater(new Runnable(){

            @Override
            public void run() {
                PrivacyUtil.showOverseasEndUserAgreementText((String)agreement.getText(), (boolean)agreement.isPrivacyPolicy(), (boolean)true, (AgreementEventListener)TmsUtils.this.getAgreementEventListener());
            }
        });
    }

    private AgreementEventListener getAgreementEventListener() {
        return new AgreementEventListener(){

            public void agree() {
                ApplicationManager.getApplication().executeOnPooledThread(() -> {
                    TmsUtils.this.uploadLocalProtocol(System.currentTimeMillis());
                    TmsUtils.this.signAgreement();
                });
            }

            public void disagree() {
                LoginAccount.getInstance().setAgree(false);
            }

            public String getAccessToken() {
                return LoginAccount.getInstance().getAccessToken();
            }
        };
    }

    private String getAcceptedVersionKey(String category) {
        return "Huawei.privacy_policy." + category;
    }
}

