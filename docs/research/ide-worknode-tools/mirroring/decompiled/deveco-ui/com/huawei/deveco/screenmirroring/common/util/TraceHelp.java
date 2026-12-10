/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.trace.HarmonyCustomTopic
 *  com.huawei.deveco.common.trace.TraceDataBean
 *  com.huawei.deveco.common.trace.TraceUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.intellij.openapi.application.ApplicationInfo
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.Strings
 *  com.intellij.util.messages.Topic
 */
package com.huawei.deveco.screenmirroring.common.util;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.trace.HarmonyCustomTopic;
import com.huawei.deveco.common.trace.TraceDataBean;
import com.huawei.deveco.common.trace.TraceUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.intellij.openapi.application.ApplicationInfo;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.Strings;
import com.intellij.util.messages.Topic;
import java.text.SimpleDateFormat;

public class TraceHelp {
    private static final String SID = "10004";
    private static final String SCREEN_MIRRORING = "SCREEN_MIRRORING";
    private static final String TYPE = "TYPE";
    private static final String DEVICE_TYPE = "DEVICE_TYPE";
    private static final String TIME = "TIME";
    private static final String OPTION = "OPTION";
    private static final String START = "START_SCREEN_MIRRORING";
    private static final String STOP = "STOP_SCREEN_MIRRORING";

    public static void traceStartScreenMirroring(long time, String deviceType, Project project) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)SCREEN_MIRRORING);
        details.put((Object)OPTION, (Object)START);
        details.put((Object)DEVICE_TYPE, (Object)deviceType);
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        TraceHelp.trace(SCREEN_MIRRORING, details.toString(), project);
    }

    public static void traceStopScreenMirroring(long time, String deviceType, Project project) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)SCREEN_MIRRORING);
        details.put((Object)OPTION, (Object)STOP);
        details.put((Object)DEVICE_TYPE, (Object)deviceType);
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        TraceHelp.trace(SCREEN_MIRRORING, details.toString(), project);
    }

    private static TraceDataBean getTraceDataBean(Project project, String version, String action, String detail) {
        if (project == null) {
            return new TraceDataBean(SID, version, action, detail);
        }
        ProjectModel projectModel = ProjectModelManager.getInstance().getTargetProjectModel(project);
        String projectId = ProjectUtil.getProjectId((String)projectModel.getProjectPath());
        String bundleName = projectModel.getBundleName();
        if (Strings.isEmpty((String)bundleName) || Strings.isEmpty((String)projectId)) {
            return new TraceDataBean(SID, version, action, detail);
        }
        return new TraceDataBean(SID, version, action, detail, projectId, bundleName);
    }

    private static void trace(String action, String details, Project project) {
        ApplicationInfo info = ApplicationInfo.getInstance();
        if (info == null) {
            return;
        }
        TraceDataBean data = TraceHelp.getTraceDataBean(project, info.getFullVersion(), action, details);
        TraceUtil.trace((TraceDataBean)data, (Topic)HarmonyCustomTopic.topic);
    }

    private static String timeFormat(long time) {
        SimpleDateFormat dateFormat = new SimpleDateFormat("MM/dd HH:mm:ss");
        return dateFormat.format(time);
    }
}

