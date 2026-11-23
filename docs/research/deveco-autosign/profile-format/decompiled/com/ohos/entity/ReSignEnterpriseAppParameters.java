/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

import com.ohos.entity.SignAppParameters;
import com.ohos.hapsigntool.entity.Options;
import com.ohos.hapsigntool.error.ParamException;

public class ReSignEnterpriseAppParameters
extends SignAppParameters {
    @Override
    public Options toOptions() throws ParamException {
        Options options = new Options();
        if (this.getMode() == null) {
            throw new ParamException("mode");
        }
        options.put("mode", this.getMode().getValue());
        if (this.getKeyAlias() == null) {
            throw new ParamException("keyAlias");
        }
        options.put("keyAlias", this.getKeyAlias());
        if (this.getKeyPwd() != null) {
            options.put("keyPwd", this.getKeyPwd());
        }
        if (this.getInForm() != null) {
            options.put("inForm", this.getInForm().getValue());
        }
        if (this.getInFile() == null) {
            throw new ParamException("inFile");
        }
        options.put("inFile", this.getInFile());
        if (this.getSignAlg() == null) {
            throw new ParamException("signAlg");
        }
        options.put("signAlg", this.getSignAlg());
        if (this.getKeystorePwd() != null) {
            options.put("keystorePwd", this.getKeystorePwd());
        }
        if (this.getOutFile() == null) {
            throw new ParamException("outFile");
        }
        options.put("outFile", this.getOutFile());
        this.keyStoreFileToOptions(options);
        this.appCertFileToOptions(options);
        this.remoteSignParamToOptions(options);
        return options;
    }
}

