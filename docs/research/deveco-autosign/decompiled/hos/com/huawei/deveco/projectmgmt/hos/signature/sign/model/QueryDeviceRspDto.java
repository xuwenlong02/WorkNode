/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DeviceInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.RspRetDto;
import java.util.List;

public class QueryDeviceRspDto {
    private RspRetDto ret;
    private int totalCount;
    private List<DeviceInfo> list;

    public RspRetDto getRet() {
        return this.ret;
    }

    public void setRet(RspRetDto ret) {
        this.ret = ret;
    }

    public int getTotalCount() {
        return this.totalCount;
    }

    public void setTotalCount(int totalCount) {
        this.totalCount = totalCount;
    }

    public List<DeviceInfo> getList() {
        return this.list;
    }

    public void setList(List<DeviceInfo> list) {
        this.list = list;
    }
}

