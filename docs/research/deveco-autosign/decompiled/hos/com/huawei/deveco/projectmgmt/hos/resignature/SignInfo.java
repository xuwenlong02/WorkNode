/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

public class SignInfo {
    private String signature;
    private String certChain;

    public String getSignature() {
        return this.signature;
    }

    public void setSignature(String signature) {
        this.signature = signature;
    }

    public String getCertChain() {
        return this.certChain;
    }

    public void setCertChain(String certChain) {
        this.certChain = certChain;
    }
}

