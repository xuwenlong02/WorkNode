/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import java.util.List;

public class AclApplyTraceData {
    private List<String> acl;
    private String applyResult;
    private String failedCause;

    public List<String> getAcl() {
        return this.acl;
    }

    public void setAcl(List<String> acl) {
        this.acl = acl;
    }

    public String getApplyResult() {
        return this.applyResult;
    }

    public void setApplyResult(String applyResult) {
        this.applyResult = applyResult;
    }

    public String getFailedCause() {
        return this.failedCause;
    }

    public void setFailedCause(String failedCause) {
        this.failedCause = failedCause;
    }
}

