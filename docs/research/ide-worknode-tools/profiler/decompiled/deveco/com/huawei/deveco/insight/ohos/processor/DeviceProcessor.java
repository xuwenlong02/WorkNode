/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.ability.deepcode.decoder.NapiSymManager
 *  com.huawei.deveco.insight.ohos.common.Response
 *  com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping
 */
package com.huawei.deveco.insight.ohos.processor;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.ability.deepcode.decoder.NapiSymManager;
import com.huawei.deveco.insight.ohos.common.Response;
import com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping;

@RequestMapping(path="event.deviceCpuAbi")
public final class DeviceProcessor {
    private DeviceProcessor() {
    }

    @RequestMapping(path="device.cpuAbi")
    public static Response<?> setOhAbi(JSONObject params) {
        String abi = params.getString("cpuAbi");
        NapiSymManager.getInstance().setOhAbi(abi);
        return Response.success();
    }
}

