/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import org.jetbrains.annotations.NotNull;

public enum ReSignStatus {
    VALIDATING_APP("VALIDATING_APP", "re-sign.status.validating.app"),
    UPDATING_BUILD_VERSION("UPDATING_BUILD_VERSION", "re-sign.status.updating.build.version"),
    RE_SIGNING("RESIGNING", "re-sign.status.re-signing"),
    UPLOADING_PACKAGE("UPLOADING_PACKAGE", "re-sign.status.uploading.package"),
    SUCCESS("SUCCESS", "re-sign.status.success"),
    FAILED("FAILED", "re-sign.status.failed"),
    CANCELLED("CANCELLED", "re-sign.status.cancelled");

    private final String code;
    private final String messageKey;

    private ReSignStatus(String code, String messageKey) {
        this.code = code;
        this.messageKey = messageKey;
    }

    public String getCode() {
        return this.code;
    }

    public String getMessage() {
        return HosProjectMgmtBundle.message(this.messageKey, new Object[0]);
    }

    public static ReSignStatus fromCode(@NotNull String code) {
        if (code == null) {
            ReSignStatus.$$$reportNull$$$0(0);
        }
        for (ReSignStatus status : ReSignStatus.values()) {
            if (!status.code.equals(code)) continue;
            return status;
        }
        return FAILED;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "code", "com/huawei/deveco/projectmgmt/hos/resignature/ReSignStatus", "fromCode"));
    }
}

