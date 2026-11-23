/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.huawei.deveco.projectmgmt.hos.resignature.ConnectRet;

public class GetProfileAndCertResp {
    private ConnectRet ret;
    private SignInfo signInfo;

    public ConnectRet getRet() {
        return this.ret;
    }

    public void setRet(ConnectRet ret) {
        this.ret = ret;
    }

    public SignInfo getSignInfo() {
        return this.signInfo;
    }

    public void setSignInfo(SignInfo signInfo) {
        this.signInfo = signInfo;
    }

    public static class SignInfo {
        private String certFileUrl;
        private String provisionFileUrl;

        public String getCertFileUrl() {
            return this.certFileUrl;
        }

        public void setCertFileUrl(String certFileUrl) {
            this.certFileUrl = certFileUrl;
        }

        public String getProvisionFileUrl() {
            return this.provisionFileUrl;
        }

        public void setProvisionFileUrl(String provisionFileUrl) {
            this.provisionFileUrl = provisionFileUrl;
        }
    }
}

