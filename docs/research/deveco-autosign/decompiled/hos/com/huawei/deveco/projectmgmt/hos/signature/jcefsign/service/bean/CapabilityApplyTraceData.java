/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityInfo;
import java.util.List;

public class CapabilityApplyTraceData {
    private List<CapabilityInfo> capability;
    private String applyResult;
    private String failedCause;

    public List<CapabilityInfo> getCapability() {
        return this.capability;
    }

    public void setCapability(List<CapabilityInfo> capability) {
        this.capability = capability;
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

