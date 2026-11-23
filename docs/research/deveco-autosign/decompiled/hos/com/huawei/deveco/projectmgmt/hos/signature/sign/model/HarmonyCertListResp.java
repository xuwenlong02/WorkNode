/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.HarmonyCertInfo;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class HarmonyCertListResp {
    private final List<HarmonyCertInfo> certList = new ArrayList<HarmonyCertInfo>();

    public List<HarmonyCertInfo> getCertList() {
        return Collections.unmodifiableList(this.certList);
    }
}

