/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.llm.model.tools;

import lombok.Generated;

public enum ToolExecuteStatus {
    SUBMITTED("SUBMITTED", "\u8bf7\u6c42\u521d\u59cb\u5316\u63d0\u4ea4"),
    CANCELLED("CANCEL", "\u7528\u6237\u70b9\u51fb\u53d6\u6d88\u8bf7\u6c42"),
    FINISHED("FINISHED", "\u8bf7\u6c42\u6267\u884c\u6210\u529f"),
    RUNNING("RUNNING", "\u5de5\u5177\u6267\u884c\u4e2d"),
    SUCCESS("SUCCESS", "\u5de5\u5177\u6267\u884c\u6210\u529f"),
    ERROR("ERROR", "\u5de5\u5177\u6267\u884c\u9519\u8bef"),
    UNKNOWN("UNKNOWN", "\u672a\u77e5\u9519\u8bef");

    private final String status;
    private final String desc;

    private ToolExecuteStatus(String status, String desc) {
        this.status = status;
        this.desc = desc;
    }

    public static ToolExecuteStatus fromStatus(String status) {
        for (ToolExecuteStatus value : ToolExecuteStatus.values()) {
            if (!value.getStatus().equals(status)) continue;
            return value;
        }
        return UNKNOWN;
    }

    @Generated
    public String getStatus() {
        return this.status;
    }

    @Generated
    public String getDesc() {
        return this.desc;
    }
}

