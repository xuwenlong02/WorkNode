/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DeviceInfo;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class GetDeviceListRsp {
    private final List<DeviceInfo> list = new ArrayList<DeviceInfo>();

    public List<DeviceInfo> getList() {
        return Collections.unmodifiableList(this.list);
    }
}

