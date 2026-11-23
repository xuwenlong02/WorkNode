/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ProvisionInfo;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class ProvisionInfoList {
    private final List<ProvisionInfo> list = new ArrayList<ProvisionInfo>();

    public List<ProvisionInfo> getList() {
        return Collections.unmodifiableList(this.list);
    }
}

