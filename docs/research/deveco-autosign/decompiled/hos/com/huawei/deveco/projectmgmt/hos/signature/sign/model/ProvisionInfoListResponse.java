/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ProvisionInfoList;
import java.util.Optional;

public class ProvisionInfoListResponse {
    private final int statusCode;
    private Optional<ProvisionInfoList> result;

    public ProvisionInfoListResponse(int statusCode, Optional<ProvisionInfoList> result2) {
        this.statusCode = statusCode;
        this.result = result2;
    }

    public int getStatusCode() {
        return this.statusCode;
    }

    public Optional<ProvisionInfoList> getResult() {
        return this.result;
    }
}

