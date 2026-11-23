/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

import com.ohos.entity.Mode;
import com.ohos.entity.Parameters;
import com.ohos.hapsigntool.entity.Options;
import com.ohos.hapsigntool.error.ParamException;

public class SignProfileParameters
implements Parameters {
    private Mode mode;
    private String keyAlias;
    private char[] keyPwd;
    private String profileCertFile;
    private String inFile;
    private String signAlg;
    private String keyStoreFile;
    private char[] keystorePwd;
    private String outFile;

    @Override
    public Options toOptions() throws ParamException {
        Options options = new Options();
        if (this.mode == null) {
            throw new ParamException("mode");
        }
        options.put("mode", this.mode.getValue());
        if (this.keyAlias == null) {
            throw new ParamException("keyAlias");
        }
        options.put("keyAlias", this.keyAlias);
        if (this.keyPwd != null) {
            options.put("keyPwd", this.keyPwd);
        }
        if (this.profileCertFile == null) {
            throw new ParamException("profileCertFile");
        }
        options.put("profileCertFile", this.profileCertFile);
        if (this.inFile == null) {
            throw new ParamException("inFile");
        }
        options.put("inFile", this.inFile);
        if (this.signAlg == null) {
            throw new ParamException("signAlg");
        }
        options.put("signAlg", this.signAlg);
        if (this.keyStoreFile == null) {
            throw new ParamException("keystoreFile");
        }
        options.put("keystoreFile", this.keyStoreFile);
        if (this.keystorePwd != null) {
            options.put("keystorePwd", this.keystorePwd);
        }
        if (this.outFile == null) {
            throw new ParamException("outFile");
        }
        options.put("outFile", this.outFile);
        return options;
    }

    public Mode getMode() {
        return this.mode;
    }

    public void setMode(Mode mode) {
        this.mode = mode;
    }

    public String getKeyAlias() {
        return this.keyAlias;
    }

    public void setKeyAlias(String keyAlias) {
        this.keyAlias = keyAlias;
    }

    public char[] getKeyPwd() {
        return this.keyPwd;
    }

    public void setKeyPwd(char[] keyPwd) {
        this.keyPwd = keyPwd;
    }

    public String getProfileCertFile() {
        return this.profileCertFile;
    }

    public void setProfileCertFile(String profileCertFile) {
        this.profileCertFile = profileCertFile;
    }

    public String getInFile() {
        return this.inFile;
    }

    public void setInFile(String inFile) {
        this.inFile = inFile;
    }

    public String getSignAlg() {
        return this.signAlg;
    }

    public void setSignAlg(String signAlg) {
        this.signAlg = signAlg;
    }

    public String getKeyStoreFile() {
        return this.keyStoreFile;
    }

    public void setKeyStoreFile(String keyStoreFile) {
        this.keyStoreFile = keyStoreFile;
    }

    public char[] getKeystorePwd() {
        return this.keystorePwd;
    }

    public void setKeystorePwd(char[] keystorePwd) {
        this.keystorePwd = keystorePwd;
    }

    public String getOutFile() {
        return this.outFile;
    }

    public void setOutFile(String outFile) {
        this.outFile = outFile;
    }
}

