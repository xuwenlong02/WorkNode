/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

import com.ohos.entity.InForm;
import com.ohos.entity.Mode;
import com.ohos.entity.Parameters;
import com.ohos.entity.ProFileSigned;
import com.ohos.entity.SignCode;
import com.ohos.hapsigntool.entity.Options;
import com.ohos.hapsigntool.error.ParamException;

public class SignAppParameters
implements Parameters {
    private Mode mode;
    private String keyAlias;
    private char[] keyPwd;
    private String appCertFile;
    private String profileFile;
    private ProFileSigned profileSigned = ProFileSigned.SIGNED;
    private InForm inForm = InForm.ZIP;
    private String inFile;
    private String signAlg;
    private String keyStoreFile;
    private char[] keystorePwd;
    private String outFile;
    private SignCode signCode;
    private String userName;
    private String userPwd;
    private String signServer;
    private String signerPlugin;
    private String compatibleVersion;
    private String onlineAuthMode;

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
        if (this.profileFile == null) {
            throw new ParamException("profileFile");
        }
        options.put("profileFile", this.profileFile);
        if (this.profileSigned != null) {
            options.put("profileSigned", this.profileSigned.getValue());
        }
        if (this.inForm != null) {
            options.put("inForm", this.inForm.getValue());
        }
        if (this.inFile == null) {
            throw new ParamException("inFile");
        }
        options.put("inFile", this.inFile);
        if (this.signAlg == null) {
            throw new ParamException("signAlg");
        }
        options.put("signAlg", this.signAlg);
        if (this.keystorePwd != null) {
            options.put("keystorePwd", this.keystorePwd);
        }
        if (this.outFile == null) {
            throw new ParamException("outFile");
        }
        options.put("outFile", this.outFile);
        if (this.signCode != null) {
            options.put("signCode", this.signCode.getValue());
        }
        if (this.compatibleVersion != null) {
            options.put("compatibleVersion", this.compatibleVersion);
        }
        this.keyStoreFileToOptions(options);
        this.appCertFileToOptions(options);
        this.remoteSignParamToOptions(options);
        return options;
    }

    protected void keyStoreFileToOptions(Options options) throws ParamException {
        if (this.mode == Mode.LOCAL_SIGN) {
            if (this.keyStoreFile == null) {
                throw new ParamException("keystoreFile");
            }
            options.put("keystoreFile", this.keyStoreFile);
        } else if (this.keyStoreFile != null) {
            throw new ParamException("keystoreFile", "remote sign do not use this param");
        }
    }

    protected void appCertFileToOptions(Options options) throws ParamException {
        if (this.mode == Mode.LOCAL_SIGN) {
            if (this.appCertFile == null) {
                throw new ParamException("appCertFile");
            }
            options.put("appCertFile", this.appCertFile);
        } else if (this.appCertFile != null) {
            options.put("appCertFile", this.appCertFile);
        }
    }

    protected void remoteSignParamToOptions(Options options) throws ParamException {
        if (this.mode == Mode.LOCAL_SIGN) {
            return;
        }
        if (this.signServer == null) {
            throw new ParamException("signServer");
        }
        if (this.userPwd == null) {
            throw new ParamException("userPwd");
        }
        if (this.userName == null) {
            throw new ParamException("username");
        }
        if (this.signerPlugin == null) {
            throw new ParamException("signerPlugin");
        }
        if (this.onlineAuthMode == null) {
            throw new ParamException("onlineAuthMode");
        }
        options.put("signServer", this.signServer);
        options.put("userPwd", this.userPwd);
        options.put("username", this.userName);
        options.put("signerPlugin", this.signerPlugin);
        options.put("onlineAuthMode", this.onlineAuthMode);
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

    public String getAppCertFile() {
        return this.appCertFile;
    }

    public void setAppCertFile(String appCertFile) {
        this.appCertFile = appCertFile;
    }

    public String getProfileFile() {
        return this.profileFile;
    }

    public void setProfileFile(String profileFile) {
        this.profileFile = profileFile;
    }

    public ProFileSigned getProfileSigned() {
        return this.profileSigned;
    }

    public void setProfileSigned(ProFileSigned profileSigned) {
        this.profileSigned = profileSigned;
    }

    public InForm getInForm() {
        return this.inForm;
    }

    public void setInForm(InForm inForm) {
        this.inForm = inForm;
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

    public SignCode getSignCode() {
        return this.signCode;
    }

    public void setSignCode(SignCode signCode) {
        this.signCode = signCode;
    }

    public String getUserName() {
        return this.userName;
    }

    public void setUserName(String userName) {
        this.userName = userName;
    }

    public String getUserPwd() {
        return this.userPwd;
    }

    public void setUserPwd(String userPwd) {
        this.userPwd = userPwd;
    }

    public String getSignServer() {
        return this.signServer;
    }

    public void setSignServer(String signServer) {
        this.signServer = signServer;
    }

    public String getSignerPlugin() {
        return this.signerPlugin;
    }

    public void setSignerPlugin(String signerPlugin) {
        this.signerPlugin = signerPlugin;
    }

    public String getCompatibleVersion() {
        return this.compatibleVersion;
    }

    public void setCompatibleVersion(String compatibleVersion) {
        this.compatibleVersion = compatibleVersion;
    }

    public String getOnlineAuthMode() {
        return this.onlineAuthMode;
    }

    public void setOnlineAuthMode(String onlineAuthMode) {
        this.onlineAuthMode = onlineAuthMode;
    }
}

