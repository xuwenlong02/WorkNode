/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.trace.GeneralCustomTopic
 *  com.huawei.deveco.common.trace.TraceDataBean
 *  com.huawei.deveco.common.trace.TraceUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.intellij.openapi.application.PermanentInstallationID
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.messages.Topic
 */
package com.huawei.deveco.projectmgmt.ohos.signature.utils;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.trace.GeneralCustomTopic;
import com.huawei.deveco.common.trace.TraceDataBean;
import com.huawei.deveco.common.trace.TraceUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.utils.CommonProjectUtil;
import com.huawei.deveco.projectmgmt.ohos.utils.TraceUtils;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.intellij.openapi.application.PermanentInstallationID;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.messages.Topic;

public class SignTraceUtil {
    private static final String SIGNATURE_TRACE_ACTION = "AutomaticSignature_Test";
    private static final String SIGNATURE_SID = "10017";

    public static void trace(String errorMessage, long taskDuration, ProjectModel projectModel) {
        JSONObject jsonObject = SignTraceUtil.setTraceData(errorMessage, taskDuration);
        jsonObject.put((Object)"deveco", (Object)"oh");
        SignTraceUtil.doTrace(SIGNATURE_TRACE_ACTION, jsonObject.toString(), projectModel);
    }

    public static void debugSignTrace(String errorMessage, long taskDuration, Project project) {
        JSONObject jsonObject = SignTraceUtil.setTraceData(errorMessage, taskDuration);
        jsonObject.put((Object)"deveco", (Object)"oh debug");
        ProjectModel projectModel = CommonProjectUtil.getProjectModel(project);
        SignTraceUtil.doTrace(SIGNATURE_TRACE_ACTION, jsonObject.toString(), projectModel);
    }

    private static JSONObject setTraceData(String errorMessage, long taskDuration) {
        JSONObject jsonObject = new JSONObject();
        jsonObject.put((Object)"errorMessage", (Object)errorMessage);
        jsonObject.put((Object)"taskDuration", (Object)taskDuration);
        String result = "success";
        if (!StringUtil.isEmpty((String)errorMessage)) {
            result = "failed";
        }
        jsonObject.put((Object)"result", (Object)result);
        jsonObject.put((Object)"deveco", (Object)"ohos");
        jsonObject.put((Object)"projectType", (Object)(SignConfigManager.getInstance().isInstallationFree() ? "Atomic Service" : "Application"));
        return jsonObject;
    }

    private static void doTrace(String action, String detail, ProjectModel projectModel) {
        TraceDataBean traceDataBean = new TraceDataBean(SIGNATURE_SID, "", action, detail);
        traceDataBean.setUid(PermanentInstallationID.get());
        TraceUtils.assembleProjectModelInfo(traceDataBean, projectModel);
        TraceUtil.trace((TraceDataBean)traceDataBean, (Topic)GeneralCustomTopic.topic);
    }
}

