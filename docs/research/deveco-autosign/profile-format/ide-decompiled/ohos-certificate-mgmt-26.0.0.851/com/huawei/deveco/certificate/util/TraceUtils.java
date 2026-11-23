/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.trace.HarmonyCustomTopic
 *  com.huawei.deveco.common.trace.TraceDataBean
 *  com.huawei.deveco.common.trace.TraceUtil
 *  com.intellij.util.messages.Topic
 */
package com.huawei.deveco.certificate.util;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.trace.HarmonyCustomTopic;
import com.huawei.deveco.common.trace.TraceDataBean;
import com.huawei.deveco.common.trace.TraceUtil;
import com.intellij.util.messages.Topic;

public class TraceUtils {
    public static final String FEATURE_GENERATE_KEY_AND_CSR = "generate_key_and_csr";

    public static void traceUsage(String feature) {
        JSONObject traceMeta = new JSONObject();
        traceMeta.put((Object)"action", (Object)"usage");
        traceMeta.put((Object)"version", (Object)"1");
        JSONObject traceData = new JSONObject();
        traceData.put((Object)"feature", (Object)feature);
        JSONObject traceDetail = new JSONObject();
        traceDetail.put((Object)"meta", (Object)traceMeta);
        traceDetail.put((Object)"data", (Object)traceData);
        TraceDataBean data = new TraceDataBean("10002", "", "ProjectMgmt", traceDetail.toString());
        TraceUtil.trace((TraceDataBean)data, (Topic)HarmonyCustomTopic.topic);
    }
}

