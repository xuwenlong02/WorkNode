/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

import com.ohos.entity.InForm;
import com.ohos.entity.Parameters;
import com.ohos.hapsigntool.entity.Options;
import com.ohos.hapsigntool.error.ParamException;

public class VerifyAppParameters
implements Parameters {
    private String inFile;
    private String outCertChain;
    private String outProfile;
    private InForm inForm = InForm.ZIP;

    @Override
    public Options toOptions() throws ParamException {
        Options options = new Options();
        if (this.inFile == null) {
            throw new ParamException("inFile");
        }
        options.put("inFile", this.inFile);
        if (this.outCertChain == null) {
            throw new ParamException("outCertChain");
        }
        options.put("outCertChain", this.outCertChain);
        if (this.outProfile == null) {
            throw new ParamException("outProfile");
        }
        options.put("outProfile", this.outProfile);
        if (this.inForm != null) {
            options.put("inForm", this.inForm.getValue());
        }
        return options;
    }

    public String getInFile() {
        return this.inFile;
    }

    public void setInFile(String inFile) {
        this.inFile = inFile;
    }

    public String getOutCertChain() {
        return this.outCertChain;
    }

    public void setOutCertChain(String outCertChain) {
        this.outCertChain = outCertChain;
    }

    public String getOutProfile() {
        return this.outProfile;
    }

    public void setOutProfile(String outProfile) {
        this.outProfile = outProfile;
    }

    public InForm getInForm() {
        return this.inForm;
    }

    public void setInForm(InForm inForm) {
        this.inForm = inForm;
    }
}

