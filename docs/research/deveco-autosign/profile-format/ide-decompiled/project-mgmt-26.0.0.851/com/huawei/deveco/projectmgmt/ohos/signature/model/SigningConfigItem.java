/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.util.PathUtil
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

import com.huawei.deveco.projectmgmt.ohos.signature.common.ConfigConstant;
import com.intellij.util.PathUtil;

public class SigningConfigItem {
    private String bundleName;
    private String storeFile;
    private String storePassword;
    private String keyAlias;
    private String keyPassword;
    private String signAlg;
    private String profile;
    private String certpath;
    private String type;

    public SigningConfigItem(Object storeFile, Object storePassword, Object keyAlias, Object profile, Object certPath, Object keyPassword) {
        String empty = "";
        this.storeFile = storeFile == null ? empty : PathUtil.toSystemIndependentName((String)storeFile.toString());
        this.storePassword = storePassword == null ? empty : storePassword.toString();
        this.keyAlias = keyAlias == null ? empty : keyAlias.toString();
        this.signAlg = ConfigConstant.SIGN_ALG;
        this.profile = profile == null ? empty : PathUtil.toSystemIndependentName((String)profile.toString());
        this.certpath = certPath == null ? empty : PathUtil.toSystemIndependentName((String)certPath.toString());
        this.keyPassword = keyPassword == null ? empty : keyPassword.toString();
    }

    public String getBundleName() {
        return this.bundleName;
    }

    public void setBundleName(String bundleName) {
        this.bundleName = bundleName;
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

    public String getType() {
        return this.type;
    }

    public void setType(String type) {
        this.type = type;
    }
}

