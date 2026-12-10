/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 */
package com.huawei.deveco.common.bean;

import com.intellij.openapi.project.Project;
import java.util.Map;

public class LoginAccount {
    private static final LoginAccount INSTANCE = new LoginAccount();
    private String hdxHdxwv;
    private String token;
    private String accessToken;
    private String refreshToken;
    private String userId;
    private String countryCode;
    private String siteId;
    private boolean isAgree;
    private String countryLanguage;
    private boolean isFirstOpen;
    private boolean isRealName;
    private boolean isWhitelistLogin;
    private Map<String, String> teamList;
    private String currentTeamId;

    private LoginAccount() {
    }

    public static LoginAccount getInstance() {
        return INSTANCE;
    }

    public static LoginAccount getInstance(Project project) {
        return INSTANCE;
    }

    public String getUserId() {
        return this.userId;
    }

    public void setUserId(String userId) {
        this.userId = userId;
    }

    public String getHdxhdxwv() {
        return this.hdxHdxwv;
    }

    public void setHdxhdxwv(String hdxHdxwv) {
        this.hdxHdxwv = hdxHdxwv;
    }

    public String getToken() {
        return this.token;
    }

    public void setToken(String token) {
        this.token = token;
    }

    public String getAccessToken() {
        return this.accessToken;
    }

    public void setAccessToken(String accessToken) {
        this.accessToken = accessToken;
    }

    public String getRefreshToken() {
        return this.refreshToken;
    }

    public void setRefreshToken(String refreshToken) {
        this.refreshToken = refreshToken;
    }

    public String getCountryCode() {
        return this.countryCode;
    }

    public void setCountryCode(String countryCode) {
        this.countryCode = countryCode;
    }

    public boolean isAgree() {
        return this.isAgree;
    }

    public void setAgree(boolean isAgree) {
        this.isAgree = isAgree;
    }

    public String getCountryLanguage() {
        return this.countryLanguage;
    }

    public void setCountryLanguage(String countryLanguage) {
        this.countryLanguage = countryLanguage;
    }

    public boolean isFirstOpen() {
        return this.isFirstOpen;
    }

    public void setFirstOpen(boolean isFirstOpen) {
        this.isFirstOpen = isFirstOpen;
    }

    public boolean isWhitelistLogin() {
        return this.isWhitelistLogin;
    }

    public void setWhitelistLogin(boolean isWhitelistLogin) {
        this.isWhitelistLogin = isWhitelistLogin;
    }

    public boolean isRealName() {
        return this.isRealName;
    }

    public void setRealName(boolean isRealName) {
        this.isRealName = isRealName;
    }

    public String getSiteId() {
        return this.siteId;
    }

    public void setSiteId(String siteId) {
        this.siteId = siteId;
    }

    public Map<String, String> getTeamList() {
        return this.teamList;
    }

    public void setTeamList(Map<String, String> teamList) {
        this.teamList = teamList;
    }

    public String getCurrentTeamId() {
        return this.currentTeamId;
    }

    public void setCurrentTeamId(String currentTeamId) {
        this.currentTeamId = currentTeamId;
    }
}

