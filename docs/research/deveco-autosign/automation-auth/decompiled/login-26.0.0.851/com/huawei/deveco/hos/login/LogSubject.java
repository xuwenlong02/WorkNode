/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.common.message.infocenter.LoginChangeListener
 *  com.huawei.deveco.common.message.infocenter.LoginChangeTopic
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.progress.util.BackgroundTaskUtil
 *  com.intellij.openapi.project.Project
 *  com.intellij.util.messages.Topic
 */
package com.huawei.deveco.hos.login;

import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.common.message.infocenter.LoginChangeListener;
import com.huawei.deveco.common.message.infocenter.LoginChangeTopic;
import com.huawei.deveco.hos.login.DevEcoOutput;
import com.huawei.deveco.hos.login.LoginList;
import com.huawei.deveco.hos.login.LoginObserver;
import com.huawei.deveco.hos.login.LogoutObserver;
import com.huawei.deveco.hos.login.extension.LoginActivity;
import com.huawei.deveco.hos.login.extension.LogoutActivity;
import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.util.TokenStorageUtil;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.progress.util.BackgroundTaskUtil;
import com.intellij.openapi.project.Project;
import com.intellij.util.messages.Topic;
import java.util.ArrayList;
import java.util.List;

public interface LogSubject {
    public static void addLoginObserver(LoginObserver loginObserver, Project project) {
        List<LoginObserver> value = LoginList.getLoginMap().get(project);
        if (value == null) {
            value = new ArrayList<LoginObserver>();
            value.add(loginObserver);
            LoginList.getLoginMap().put(project, value);
        } else {
            value.add(loginObserver);
            LoginList.getLoginMap().put(project, value);
        }
        loginObserver.loginSuccess(HiAiLoginService.getLoginFlag());
    }

    public static void clear(Project project) {
        LoginList.getRemoveMap().remove(project);
        LoginList.getLoginMap().remove(project);
        LoginList.getLogoutMap().remove(project);
    }

    public static void removeLoginObserver(LoginObserver loginObserver, Project project) {
        List<LoginObserver> value = LoginList.getRemoveMap().get(project);
        if (value == null) {
            value = new ArrayList<LoginObserver>();
            value.add(loginObserver);
            LoginList.getRemoveMap().put(project, value);
        } else {
            value.add(loginObserver);
            LoginList.getRemoveMap().put(project, value);
        }
    }

    public static void addLogoutObserver(LogoutObserver logoutObserver, Project project) {
        List<LogoutObserver> value = LoginList.getLogoutMap().get(project);
        if (value == null) {
            value = new ArrayList<LogoutObserver>();
            value.add(logoutObserver);
            LoginList.getLogoutMap().put(project, value);
        } else {
            value.add(logoutObserver);
            LoginList.getLogoutMap().put(project, value);
        }
    }

    public static void removeObserver() {
        LoginList.getRemoveMap().forEach((project, removeObservers) -> {
            if (removeObservers != null && project != null && !project.isDisposed()) {
                for (LoginObserver loginObserver : removeObservers) {
                    LoginList.getLoginMap().get(project).remove(loginObserver);
                }
            }
        });
    }

    public static void handleLoginSuccess(boolean hasLoginState) {
        LoginList.getLoginMap().forEach((project, loginObservers) -> {
            if (loginObservers != null && project != null && !project.isDisposed()) {
                for (LoginObserver observer : loginObservers) {
                    observer.loginSuccess(hasLoginState);
                }
            }
        });
        LoginChangeListener topic = (LoginChangeListener)BackgroundTaskUtil.syncPublisher((Topic)LoginChangeTopic.LOGIN_CHANGE_TOPIC);
        if (topic != null) {
            topic.loginState(hasLoginState);
        }
        ApplicationManager.getApplication().executeOnPooledThread(() -> LoginActivity.EP.forEachExtensionSafe(LoginActivity::postLoginSuccess));
    }

    public static void handleLogout(Project myProject) {
        LogSubject.signOut();
        DevEcoOutput.outTextToDevEcoOutput(myProject, I18nBundle.message("LOGIN_OUT_SUCCESS", new Object[0]));
        ApplicationManager.getApplication().executeOnPooledThread(() -> LogoutActivity.EP.forEachExtensionSafe(LogoutActivity::postLogoutSuccess));
    }

    public static void signOut() {
        LoginList.getLogoutMap().forEach((project, logoutObservers) -> {
            if (logoutObservers != null && project != null && !project.isDisposed()) {
                for (LogoutObserver observer : logoutObservers) {
                    observer.logout();
                }
            }
        });
        LoginAccount account = LoginAccount.getInstance();
        account.setToken("");
        account.setAccessToken("");
        account.setRefreshToken("");
        account.setUserId("");
        account.setSiteId("");
        account.setCountryLanguage("");
        account.setAgree(false);
        account.setRealName(false);
        account.setCountryCode("");
        account.setHdxhdxwv("");
        HttpHeader httpHeader = HttpHeader.getInstance();
        httpHeader.getHeaders().put("jwtToken", "");
        httpHeader.getHeaders().put("xuid", "");
        httpHeader.getHeaders().put("accessToken", "");
        HiAiLoginService.setLoginFlag(false);
        TokenStorageUtil.clearToken();
    }
}

