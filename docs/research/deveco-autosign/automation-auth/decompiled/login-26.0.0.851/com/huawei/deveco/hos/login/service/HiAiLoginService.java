/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.common.country.setting.CountryRegionSetting
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.progress.ProgressIndicator
 *  com.intellij.openapi.progress.ProgressManager
 *  com.intellij.openapi.progress.Task
 *  com.intellij.openapi.progress.Task$Modal
 *  com.intellij.openapi.project.Project
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.hos.login.service;

import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.common.country.setting.CountryRegionSetting;
import com.huawei.deveco.hos.login.DevEcoOutput;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.LogSubject;
import com.huawei.deveco.hos.login.extension.LoginActivity;
import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.hos.login.http.HttpHelpDeveco;
import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.CancellableServerReceiver;
import com.huawei.deveco.hos.login.thread.DefaultThreadPool;
import com.huawei.deveco.hos.login.ui.LoginCancelDialog;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.util.TeamUtils;
import com.huawei.deveco.hos.login.util.TmsUtils;
import com.huawei.deveco.hos.login.util.TokenStorageUtil;
import com.huawei.deveco.hos.login.util.TraceUploadUtil;
import com.huawei.deveco.hos.login.util.VersionUtil;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.progress.ProgressIndicator;
import com.intellij.openapi.progress.ProgressManager;
import com.intellij.openapi.progress.Task;
import com.intellij.openapi.project.Project;
import java.io.IOException;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import java.util.concurrent.Future;
import javax.swing.JComponent;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class HiAiLoginService {
    private static final Logger LOG = Logger.getInstance(HiAiLoginService.class);
    private static final int ARK_APP_ID = 1007;
    private static final int BUFFER_SIZE = 4096;
    private static final int SO_TIMEOUT = 10000;
    private static final int BODY_LENGTH = 1043;
    private static final int BODY_MAX_LENGTH = 102400;
    private static final String POST_BODY_SEPARATE = "\r\n";
    private static final String QUIT_LOGIN = "quit";
    private static final String CALL_BACK_METHOD = "post";
    private static final HiAiLoginService HI_AI_LOGIN_SERVICE = new HiAiLoginService();
    private static boolean hasLoginFlag = false;
    private static boolean isCancel = false;
    private static Project myProject;
    private static HttpClient httpClient;
    private int localLoginPort = 10101;
    private String clientSecret;

    private HiAiLoginService() {
    }

    public static HiAiLoginService getInstance(Project project) {
        myProject = project;
        return HI_AI_LOGIN_SERVICE;
    }

    public static void setHttpClient(HttpClient httpClient) {
        HiAiLoginService.httpClient = httpClient;
    }

    public static Boolean getLoginFlag() {
        return hasLoginFlag;
    }

    public static void setLoginFlag(Boolean hasLoginFlag) {
        HiAiLoginService.hasLoginFlag = hasLoginFlag;
    }

    public static Boolean getCancel() {
        return isCancel;
    }

    public static void setCancel(Boolean isCancel) {
        HiAiLoginService.isCancel = isCancel;
    }

    private static String getBodyTempToken(String requestStr) {
        if (StringUtils.isBlank((CharSequence)requestStr)) {
            return "";
        }
        if (requestStr.startsWith(QUIT_LOGIN)) {
            return QUIT_LOGIN;
        }
        if (requestStr.length() != 1043) {
            return QUIT_LOGIN;
        }
        return requestStr.substring(10);
    }

    private static String getUrlTempToken(String requestStr) {
        if (StringUtils.isBlank((CharSequence)requestStr)) {
            return "";
        }
        String[] request = requestStr.split(" ");
        if (request.length < 2) {
            return QUIT_LOGIN;
        }
        String[] url = request[1].split("\\?");
        if (url.length < 2) {
            return QUIT_LOGIN;
        }
        if (url[1].startsWith(QUIT_LOGIN)) {
            return QUIT_LOGIN;
        }
        if (url[1].length() != 1043) {
            return QUIT_LOGIN;
        }
        return url[1].substring(10);
    }

    public static void initVmall() {
        HttpClient instance = HttpClient.getInstance();
        HiAiLoginService.setHttpClient(instance);
    }

    public void vmallLogin() {
        LoginTask modal = new LoginTask(myProject, null);
        ProgressManager manager = ProgressManager.getInstance();
        manager.run((Task)modal);
    }

    public void vmallLoginWithParentComponentThread(JComponent parentComponent) {
        ApplicationManager.getApplication().executeOnPooledThread(() -> this.vmallLoginWithParentComponent(parentComponent));
    }

    public void vmallLoginWithParentComponent(JComponent parentComponent) {
        LoginTask modal = new LoginTask(myProject, parentComponent);
        ProgressManager manager = ProgressManager.getInstance();
        manager.run((Task)modal);
    }

    private void openLoginPage() {
        CommonUtils.openURL(IdeProperties.getLoginWebDevecoASync("new.deveco.auth.url") + "?port=" + this.localLoginPort + "&appid=1007&code=" + this.clientSecret);
    }

    public static LoginResult loginSuccess(String jwtToken) {
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("refresh", "false");
        header.put("jwtToken", jwtToken);
        JSONObject tokenInfo = CommonUtils.getHttpHelp().checkNewToken(header).orElse(null);
        if (tokenInfo == null) {
            return new LoginResult(false, 206);
        }
        JSONObject userInfo = null;
        if (tokenInfo.getBoolean("status") == null || !tokenInfo.getBoolean("status").booleanValue()) {
            return new LoginResult(false, 207);
        }
        userInfo = tokenInfo.getJSONObject("userInfo");
        LoginAccount.getInstance().setAccessToken(userInfo.getString("accessToken"));
        HttpHeader.getInstance().getHeaders().put("accessToken", userInfo.getString("accessToken"));
        LoginAccount.getInstance().setRefreshToken(userInfo.getString("refreshToken"));
        LoginAccount.getInstance().setCountryCode(userInfo.getString("nationalCode"));
        LoginAccount.getInstance().setRealName(Boolean.valueOf(userInfo.getString("realName")).booleanValue());
        LoginAccount.getInstance().setToken(jwtToken);
        HttpHeader.getInstance().getHeaders().put("jwtToken", LoginAccount.getInstance().getToken());
        HiAiLoginService.setLoginFlag(true);
        String userName = userInfo.getString("name");
        String userId = userInfo.getString("userId");
        LoginAccount.getInstance().setHdxhdxwv(userName);
        LoginAccount.getInstance().setUserId(userId);
        HttpHeader.getInstance().getHeaders().put("xuid", userId);
        if (LoginAccount.getInstance().isRealName()) {
            Map<String, String> teamList = TeamUtils.getUserTeamList();
            LoginAccount.getInstance().setTeamList(teamList);
            LoginAccount.getInstance().setCurrentTeamId(userId);
        } else {
            LoginAccount.getInstance().setTeamList(null);
            LoginAccount.getInstance().setCurrentTeamId(null);
        }
        return new LoginResult(true, 0);
    }

    private class LoginTask
    extends Task.Modal {
        private final Random random;
        private String originCountryCode;
        private int errorCode;
        private HttpHelpDeveco httpHelpDeveco;
        private boolean isLoginSuccessed;
        private CancellableServerReceiver serverSocket;
        private int createTimes;

        public LoginTask(@Nullable Project project, JComponent parentComponent) {
            super(project, parentComponent, I18nBundle.message("AI_LOGIN_PROCESS_TITLE", new Object[0]), true);
            this.random = new Random();
            this.isLoginSuccessed = false;
            this.createTimes = 3;
        }

        private void createServerSocketHandler() {
            try {
                HiAiLoginService.this.clientSecret = UUID.randomUUID().toString().replace("-", "");
                this.serverSocket = new CancellableServerReceiver(HiAiLoginService.this.localLoginPort, HiAiLoginService.this.clientSecret);
                this.serverSocket.startServer();
                this.createTimes = 0;
            }
            catch (Exception e) {
                --this.createTimes;
                this.serverSocket = null;
                HiAiLoginService.this.localLoginPort = this.random.nextInt(100) + 20000;
                LOG.warn("can not create socket");
            }
        }

        private void createServerSocket() {
            while (this.createTimes > 0) {
                this.createServerSocketHandler();
            }
        }

        public void onCancel() {
            LoginCancelDialog loggedDialog = new LoginCancelDialog(this.myProject);
            loggedDialog.show();
            if (this.myProject != null) {
                DevEcoOutput.showWarningActivateDevEcoOutput(this.myProject, I18nBundle.message("LOGIN_CANCEL", new Object[0]));
            }
            CountryRegionSetting.getInstance().setUserCountryRegion(this.originCountryCode);
            try {
                this.serverSocket.stop();
            }
            catch (IOException e) {
                LOG.info("login socket stop error,status:cancel");
            }
        }

        public void onSuccess() {
            if (this.isLoginSuccessed) {
                ApplicationManager.getApplication().executeOnPooledThread(() -> LoginActivity.EP.forEachExtensionSafe(LoginActivity::postLoginSuccess));
                CountryRegionSetting.getInstance().setUserCountryRegion(LoginAccount.getInstance().getCountryCode());
                if (this.myProject != null) {
                    DevEcoOutput.outTextToDevEcoOutput(this.myProject, I18nBundle.message("LOGIN_SUCCESS", new Object[0]));
                }
                LogSubject.handleLoginSuccess(this.isLoginSuccessed);
                TmsUtils.getInstance(this.myProject).handlePrivacyAgreement(this.myProject);
            } else {
                CountryRegionSetting.getInstance().setUserCountryRegion(this.originCountryCode);
                if (this.myProject != null) {
                    DevEcoOutput.showWarningActivateDevEcoOutput(this.myProject, I18nBundle.message("LOGIN_FAILED", new Object[0]));
                }
            }
            try {
                this.serverSocket.stop();
            }
            catch (IOException e) {
                LOG.info("login socket stop error,status:success");
            }
        }

        public void run(@NotNull ProgressIndicator progressIndicator) {
            if (progressIndicator == null) {
                LoginTask.$$$reportNull$$$0(0);
            }
            try {
                this.createServerSocket();
                if (this.serverSocket == null) {
                    return;
                }
                progressIndicator.setText(I18nBundle.message("AI_LOGIN_PROCESS_TIP1", new Object[0]));
                progressIndicator.setText2(I18nBundle.message("AI_LOGIN_PROCESS_TIP2", new Object[0]));
                progressIndicator.setIndeterminate(true);
                this.runLogin(progressIndicator);
            }
            catch (Throwable e) {
                LOG.info("login error");
            }
            finally {
                try {
                    this.serverSocket.stop();
                }
                catch (IOException e) {
                    LOG.info("login socket stop error,status:cancel");
                }
            }
        }

        /*
         * WARNING - Removed try catching itself - possible behaviour change.
         */
        private void runLogin(@NotNull ProgressIndicator progressIndicator) {
            if (progressIndicator == null) {
                LoginTask.$$$reportNull$$$0(1);
            }
            this.originCountryCode = CountryRegionSetting.getInstance().getUserCountryRegion();
            long beginTime = System.currentTimeMillis();
            try {
                HiAiLoginService.this.openLoginPage();
                this.checkLoadingStatus(progressIndicator);
                String tempToken = this.serverSocket.waitForTempToken();
                if (StringUtils.isBlank((CharSequence)tempToken) || tempToken.length() > 102400) {
                    LOG.info("error request.");
                    return;
                }
                if (StringUtils.isBlank((CharSequence)tempToken)) {
                    LOG.info("tempToken is empty.");
                    return;
                }
                this.handleLoginStatus(tempToken);
            }
            catch (JSONException | IOException | ArrayIndexOutOfBoundsException e) {
                this.errorCode = 203;
                LOG.info("user login channel cancelled or closed");
            }
            finally {
                TraceUploadUtil.uploadLoginLog("DevEcoLogin", TraceUploadUtil.getTraceDetailData(LoginAccount.getInstance().getUserId(), this.errorCode, beginTime, this.isLoginSuccessed));
            }
        }

        private String getTempToken(StringBuilder builder) {
            String tempToken;
            String[] splits = builder.toString().split(HiAiLoginService.POST_BODY_SEPARATE);
            if (splits.length < 2) {
                return "";
            }
            int index = 0;
            if (!splits[index].toLowerCase(Locale.ENGLISH).startsWith(HiAiLoginService.CALL_BACK_METHOD)) {
                tempToken = HiAiLoginService.getUrlTempToken(splits[index]);
            } else {
                ++index;
                while (splits[index].length() > 0) {
                    ++index;
                }
                String body = splits[index + 1];
                tempToken = HiAiLoginService.getBodyTempToken(body);
            }
            return tempToken;
        }

        private void handleLoginStatus(String tempToken) throws IOException {
            HiAiLoginService.initVmall();
            this.httpHelpDeveco = CommonUtils.getHttpHelp();
            Map<String, String> params = this.getLoginParams(tempToken);
            String jwtToken = this.httpHelpDeveco.authNewDeveco(params);
            if (StringUtils.isNotEmpty((CharSequence)jwtToken) && jwtToken.split("\\.").length == 3) {
                LoginResult loginResult = HiAiLoginService.loginSuccess(jwtToken);
                this.errorCode = loginResult.errorCode();
                this.isLoginSuccessed = loginResult.success();
                if (loginResult.success()) {
                    TokenStorageUtil.saveToken(jwtToken);
                }
            } else {
                this.loginFail(205);
                this.isLoginSuccessed = false;
            }
        }

        private void loginFail(int resultCode) {
            this.errorCode = resultCode;
        }

        private Map<String, String> getLoginParams(String tempToken) {
            HashMap<String, String> params = new HashMap<String, String>();
            if (tempToken.contains("&")) {
                params.put("tempToken", tempToken.substring(0, tempToken.indexOf("&")));
            } else {
                params.put("tempToken", tempToken);
            }
            String siteId = "";
            if (!CommonUtils.isEmpty(tempToken)) {
                siteId = tempToken.substring(tempToken.length() - 1);
            }
            LoginAccount.getInstance().setSiteId(siteId);
            switch (siteId) {
                case "1": {
                    LoginAccount.getInstance().setCountryCode("CN");
                    LoginAccount.getInstance().setCountryLanguage("zh_CN");
                    break;
                }
                case "5": {
                    LoginAccount.getInstance().setCountryCode("SG");
                    LoginAccount.getInstance().setCountryLanguage("zh_CN");
                    break;
                }
                case "7": {
                    LoginAccount.getInstance().setCountryCode("DE");
                    LoginAccount.getInstance().setCountryLanguage("de_DE");
                    break;
                }
                case "8": {
                    LoginAccount.getInstance().setCountryCode("RU");
                    LoginAccount.getInstance().setCountryLanguage("ru_RU");
                    break;
                }
            }
            String countryCode = LoginAccount.getInstance().getCountryCode();
            params.put("site", countryCode);
            params.put("version", VersionUtil.getCurrentVersion());
            params.put("appid", String.valueOf(1007));
            CountryRegionSetting.getInstance().setUserCountryRegion(countryCode);
            return params;
        }

        private void checkLoadingStatus(@NotNull ProgressIndicator progressIndicator) {
            Future<?> future;
            if (progressIndicator == null) {
                LoginTask.$$$reportNull$$$0(2);
            }
            if ((future = DefaultThreadPool.getExecutorService().submit(() -> this.executeCancelTask(progressIndicator))) == null) {
                LOG.info("Canceled executeTask failed");
            }
        }

        private void executeCancelTask(ProgressIndicator progressIndicator) {
            while (true) {
                boolean isCanceled = progressIndicator.isCanceled();
                try {
                    if (isCanceled) {
                        this.serverSocket.stop();
                        CommonUtils.threadInterrupt(Thread.currentThread());
                        break;
                    }
                    CommonUtils.threadSleep(100L);
                }
                catch (IOException e) {
                    LOG.error("ServerSocket close error!");
                    break;
                }
            }
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2 = new Object[3];
            objectArray2[0] = "progressIndicator";
            objectArray2[1] = "com/huawei/deveco/hos/login/service/HiAiLoginService$LoginTask";
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[2] = "run";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[2] = "runLogin";
                    break;
                }
                case 2: {
                    objectArray = objectArray2;
                    objectArray2[2] = "checkLoadingStatus";
                    break;
                }
            }
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public record LoginResult(boolean success, int errorCode) {
    }
}

