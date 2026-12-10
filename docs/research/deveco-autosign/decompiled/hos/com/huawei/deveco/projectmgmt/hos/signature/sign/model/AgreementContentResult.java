/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

public class AgreementContentResult {
    private int accessCode;
    private boolean signLastestFlag;
    private boolean signedFlag;

    public int getAccessCode() {
        return this.accessCode;
    }

    public void setAccessCode(int accessCode) {
        this.accessCode = accessCode;
    }

    public boolean isSignLastestFlag() {
        return this.signLastestFlag;
    }

    public void setSignLastestFlag(boolean isSignLastestFlag) {
        this.signLastestFlag = isSignLastestFlag;
    }

    public boolean isSignedFlag() {
        return this.signedFlag;
    }

    public void setSignedFlag(boolean isSignedFlag) {
        this.signedFlag = isSignedFlag;
    }
}

