/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.huawei.deveco.common.trace.HarmonyCustomTopic
 *  com.huawei.deveco.common.trace.TraceDataBean
 *  com.huawei.deveco.common.trace.TraceUtil
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.util.messages.Topic
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.hos.login.util;

import com.alibaba.fastjson2.JSON;
import com.huawei.deveco.common.trace.HarmonyCustomTopic;
import com.huawei.deveco.common.trace.TraceDataBean;
import com.huawei.deveco.common.trace.TraceUtil;
import com.huawei.deveco.hos.login.model.TraceDetailData;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.util.messages.Topic;
import java.text.SimpleDateFormat;
import java.util.Date;
import org.jetbrains.annotations.NotNull;

public class TraceUploadUtil {
    public static final String LOGIN = "DevEcoLogin";
    public static final String LOGOUT = "DevEcoLogout";
    public static final int ERROR_201 = 201;
    public static final int ERROR_202 = 202;
    public static final int ERROR_203 = 203;
    public static final int ERROR_204 = 204;
    public static final int ERROR_205 = 205;
    public static final int ERROR_206 = 206;
    public static final int ERROR_207 = 207;
    public static final int ERROR_208 = 208;
    public static final int ERROR_209 = 209;
    public static final int ERROR_210 = 210;
    public static final int ERROR_211 = 211;
    public static final int ERROR_LOGOUT_210 = 210;
    public static final int ERROR_LOGOUT_211 = 211;
    private static final Logger LOG = Logger.getInstance(TraceUploadUtil.class);

    public static void uploadLoginLog(String action, TraceDetailData traceDetailData) {
        LOG.info("Start uploading structured login logs.");
        String detail = JSON.toJSONString((Object)traceDetailData);
        TraceDataBean traceDataBean = new TraceDataBean(action, detail);
        TraceUtil.trace((TraceDataBean)traceDataBean, (Topic)HarmonyCustomTopic.topic);
        LOG.info("Uploading structured dotting logs ends.");
    }

    public static String forMatDate(long time) {
        if (time > 0L) {
            SimpleDateFormat simpleDateFormat = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss.SSS");
            return simpleDateFormat.format(new Date(time));
        }
        return "";
    }

    public static TraceDetailData getTraceDetailData(int errorCode, long beginTime, boolean isLoginSucceed) {
        TraceDetailData traceDetailData = new TraceDetailData();
        return TraceUploadUtil.getTraceDetailData(errorCode, beginTime, isLoginSucceed, traceDetailData);
    }

    public static TraceDetailData getTraceDetailData(String userID, int errorCode, long beginTime, boolean isLoginSucceed) {
        TraceDetailData traceDetailData = new TraceDetailData();
        traceDetailData.setUserID(userID);
        return TraceUploadUtil.getTraceDetailData(errorCode, beginTime, isLoginSucceed, traceDetailData);
    }

    @NotNull
    private static TraceDetailData getTraceDetailData(int errorCode, long beginTime, boolean isLoginSucceed, TraceDetailData traceDetailData) {
        traceDetailData.setErrorCode(errorCode);
        traceDetailData.setStartTime(TraceUploadUtil.forMatDate(beginTime));
        long endTime = System.currentTimeMillis();
        traceDetailData.setEndTime(TraceUploadUtil.forMatDate(endTime));
        traceDetailData.setDuration(endTime - beginTime);
        traceDetailData.setStatus(isLoginSucceed ? "SUCCESS" : "FAILED");
        TraceDetailData traceDetailData2 = traceDetailData;
        if (traceDetailData2 == null) {
            TraceUploadUtil.$$$reportNull$$$0(0);
        }
        return traceDetailData2;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/deveco/hos/login/util/TraceUploadUtil", "getTraceDetailData"));
    }
}

