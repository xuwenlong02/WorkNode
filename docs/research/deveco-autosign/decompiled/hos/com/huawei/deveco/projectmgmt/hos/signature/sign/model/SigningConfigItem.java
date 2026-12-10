/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.constants.CommonConstants;

public class SigningConfigItem {
    private String storeFile;
    private String storePassword;
    private String keyAlias;
    private String keyPassword;
    private String signAlg;
    private String profile;
    private String certpath;

    public SigningConfigItem(String storeFile, String storePassword, String keyAlias, String profile, String certpath, String keyPassword) {
        this.storeFile = storeFile;
        this.storePassword = storePassword;
        this.keyAlias = keyAlias;
        this.signAlg = CommonConstants.SIGN_ALG;
        this.profile = profile;
        this.certpath = certpath;
        this.keyPassword = keyPassword;
    }

    public String getStoreFile() {
        return this.storeFile;
    }

    public void setStoreFile(String storeFile) {
        this.storeFile = storeFile;
    }

    public String getStorePassword() {
        return this.storePassword;
    }

    public void setStorePassword(String storePassword) {
        this.storePassword = storePassword;
    }

    public String getKeyAlias() {
        return this.keyAlias;
    }

    public void setKeyAlias(String keyAlias) {
        this.keyAlias = keyAlias;
    }

    public String getKeyPassword() {
        return this.keyPassword;
    }

    public void setKeyPassword(String keyPassword) {
        this.keyPassword = keyPassword;
    }

    public String getSignAlg() {
        return this.signAlg;
    }

    public void setSignAlg(String signAlg) {
        this.signAlg = signAlg;
    }

    public String getProfile() {
        return this.profile;
    }

    public void setProfile(String profile) {
        this.profile = profile;
    }

    public String getCertpath() {
        return this.certpath;
    }

    public void setCertpath(String certpath) {
        this.certpath = certpath;
    }
}

