/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

public class LocalSignConfig {
    private String keyAlias;
    private String profileFile;
    private String inFile;
    private String originalFileForNaming;
    private String appCertFile;
    private String keystoreFile;
    private String keyPwd;
    private String keystorePwd;

    public static Builder builder() {
        return new Builder();
    }

    public String getKeyAlias() {
        return this.keyAlias;
    }

    public void setKeyAlias(String keyAlias) {
        this.keyAlias = keyAlias;
    }

    public String getProfileFile() {
        return this.profileFile;
    }

    public void setProfileFile(String profileFile) {
        this.profileFile = profileFile;
    }

    public String getInFile() {
        return this.inFile;
    }

    public void setInFile(String inFile) {
        this.inFile = inFile;
    }

    public String getOriginalFileForNaming() {
        return this.originalFileForNaming != null ? this.originalFileForNaming : this.inFile;
    }

    public void setOriginalFileForNaming(String originalFileForNaming) {
        this.originalFileForNaming = originalFileForNaming;
    }

    public String getAppCertFile() {
        return this.appCertFile;
    }

    public void setAppCertFile(String appCertFile) {
        this.appCertFile = appCertFile;
    }

    public String getKeystoreFile() {
        return this.keystoreFile;
    }

    public void setKeystoreFile(String keystoreFile) {
        this.keystoreFile = keystoreFile;
    }

    public String getKeyPwd() {
        return this.keyPwd;
    }

    public void setKeyPwd(String keyPwd) {
        this.keyPwd = keyPwd;
    }

    public String getKeystorePwd() {
        return this.keystorePwd;
    }

    public void setKeystorePwd(String keystorePwd) {
        this.keystorePwd = keystorePwd;
    }

    public void validate() {
        if (this.keyAlias == null || this.keyAlias.isEmpty()) {
            throw new IllegalArgumentException("keyAlias cannot be empty");
        }
        if (this.profileFile == null || this.profileFile.isEmpty()) {
            throw new IllegalArgumentException("profileFile cannot be empty");
        }
        if (this.inFile == null || this.inFile.isEmpty()) {
            throw new IllegalArgumentException("inFile cannot be empty");
        }
        if (this.appCertFile == null || this.appCertFile.isEmpty()) {
            throw new IllegalArgumentException("appCertFile cannot be empty");
        }
        if (this.keystoreFile == null || this.keystoreFile.isEmpty()) {
            throw new IllegalArgumentException("keystoreFile cannot be empty");
        }
        if (this.keyPwd == null || this.keyPwd.isEmpty()) {
            throw new IllegalArgumentException("keyPwd cannot be empty");
        }
        if (this.keystorePwd == null || this.keystorePwd.isEmpty()) {
            throw new IllegalArgumentException("keystorePwd cannot be empty");
        }
    }

    public static class Builder {
        private final LocalSignConfig config = new LocalSignConfig();

        public Builder keyAlias(String keyAlias) {
            this.config.setKeyAlias(keyAlias);
            return this;
        }

        public Builder profileFile(String profileFile) {
            this.config.setProfileFile(profileFile);
            return this;
        }

        public Builder inFile(String inFile) {
            this.config.setInFile(inFile);
            return this;
        }

        public Builder originalFileForNaming(String originalFileForNaming) {
            this.config.setOriginalFileForNaming(originalFileForNaming);
            return this;
        }

        public Builder appCertFile(String appCertFile) {
            this.config.setAppCertFile(appCertFile);
            return this;
        }

        public Builder keystoreFile(String keystoreFile) {
            this.config.setKeystoreFile(keystoreFile);
            return this;
        }

        public Builder keyPwd(String keyPwd) {
            this.config.setKeyPwd(keyPwd);
            return this;
        }

        public Builder keystorePwd(String keystorePwd) {
            this.config.setKeystorePwd(keystorePwd);
            return this;
        }

        public LocalSignConfig build() {
            return this.config;
        }
    }
}

