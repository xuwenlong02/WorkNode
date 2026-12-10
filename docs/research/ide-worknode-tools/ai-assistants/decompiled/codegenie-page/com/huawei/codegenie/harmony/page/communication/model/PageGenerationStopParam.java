/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.codegenie.harmony.page.communication.model;

import lombok.Generated;

public class PageGenerationStopParam {
    private String sessionId;

    @Generated
    public PageGenerationStopParam() {
    }

    @Generated
    public String getSessionId() {
        return this.sessionId;
    }

    @Generated
    public void setSessionId(String sessionId) {
        this.sessionId = sessionId;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof PageGenerationStopParam)) {
            return false;
        }
        PageGenerationStopParam other = (PageGenerationStopParam)o;
        if (!other.canEqual(this)) {
            return false;
        }
        String this$sessionId = this.getSessionId();
        String other$sessionId = other.getSessionId();
        return !(this$sessionId == null ? other$sessionId != null : !this$sessionId.equals(other$sessionId));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof PageGenerationStopParam;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        String $sessionId = this.getSessionId();
        result = result * 59 + ($sessionId == null ? 43 : $sessionId.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "PageGenerationStopParam(sessionId=" + this.getSessionId() + ")";
    }
}

