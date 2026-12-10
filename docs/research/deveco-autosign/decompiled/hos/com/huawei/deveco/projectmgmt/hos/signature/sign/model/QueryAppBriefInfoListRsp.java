/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.AppBriefInfo;
import java.util.List;

public class QueryAppBriefInfoListRsp {
    private List<AppBriefInfo> appInfos;

    public List<AppBriefInfo> getAppInfos() {
        return this.appInfos;
    }

    public void setAppInfos(List<AppBriefInfo> appInfos) {
        this.appInfos = appInfos;
    }
}

