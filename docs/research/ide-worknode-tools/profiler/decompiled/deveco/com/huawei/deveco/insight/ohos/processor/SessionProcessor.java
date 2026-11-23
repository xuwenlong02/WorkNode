/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.Response
 *  com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping
 *  com.huawei.deveco.insight.ohos.service.frame.FrameLayoutService
 *  com.huawei.deveco.insight.ohos.utils.AssertUtil
 */
package com.huawei.deveco.insight.ohos.processor;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.Response;
import com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping;
import com.huawei.deveco.insight.ohos.service.database.DatabaseService;
import com.huawei.deveco.insight.ohos.service.frame.FrameLayoutService;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;
import java.util.Arrays;

@RequestMapping(path="session")
public class SessionProcessor {
    @RequestMapping(path="init.sessionFile")
    public static Response<?> initSessionFile(JSONObject params) {
        String sessionId = params.getString("sessionId");
        AssertUtil.notNull((Object)sessionId, (String)"Invalid parameter, sessionId is null in initInsightDatabase");
        if (!DatabaseService.getInstance().initInsightDatabase(sessionId).booleanValue()) {
            return Response.success((Object)false);
        }
        return Response.success((Object)true);
    }

    @RequestMapping(path="delete.sessionFile")
    public static Response<?> deleteSessionFile(JSONObject params) {
        String sessionId = params.getString("sessionId");
        AssertUtil.notNull((Object)sessionId, (String)"Invalid parameter, sessionId is null in deleteSessionFile");
        FrameLayoutService.getInstance().cleanFileCache(sessionId);
        String unZipInsightFilePath = params.getString("unZipInsightFilePath");
        AssertUtil.notNull((Object)unZipInsightFilePath, (String)"Invalid parameter, unZipInsightFilePath is null in deleteSessionFile");
        String[] units = (String[])Arrays.stream(params.getJSONArray("units").stream().toArray()).toArray(String[]::new);
        AssertUtil.notNull((Object)units, (String)"Invalid parameter, units is null in deleteSessionFile");
        if (!DatabaseService.getInstance().deleteSessionFile(sessionId, unZipInsightFilePath, units).booleanValue()) {
            return Response.failure((ProfilerError)ProfilerError.DELETE_FILE_ERROR);
        }
        return Response.success();
    }
}

