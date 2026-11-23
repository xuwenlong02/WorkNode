/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DownloadUrlInfo;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class DownloadUrlList {
    private final List<DownloadUrlInfo> urlsInfo = new ArrayList<DownloadUrlInfo>();

    public List<DownloadUrlInfo> getUrlsInfo() {
        return Collections.unmodifiableList(this.urlsInfo);
    }
}

