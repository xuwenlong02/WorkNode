/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

public class CloudManagedSignResp {
    private RetInfo ret;
    private SignInfo signInfo;

    public RetInfo getRet() {
        return this.ret;
    }

    public void setRet(RetInfo ret) {
        this.ret = ret;
    }

    public SignInfo getSignInfo() {
        return this.signInfo;
    }

    public void setSignInfo(SignInfo signInfo) {
        this.signInfo = signInfo;
    }

    public static class RetInfo {
        private int code;
        private String msg;

        public int getCode() {
            return this.code;
        }

        public void setCode(int code) {
            this.code = code;
        }

        public String getMsg() {
            return this.msg;
        }

        public void setMsg(String msg) {
            this.msg = msg;
        }
    }

    public static class SignInfo {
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
}

