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
 *  com.intellij.util.messages.Topic
 */
package com.huawei.deveco.debugger.explorer;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.trace.HarmonyCustomTopic;
import com.huawei.deveco.common.trace.TraceDataBean;
import com.huawei.deveco.common.trace.TraceUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.intellij.openapi.application.ApplicationInfo;
import com.intellij.openapi.project.Project;
import com.intellij.util.messages.Topic;
import java.text.SimpleDateFormat;

public class TraceHelp {
    private static final String SID = "10004";
    private static final String DEVICE_FILE_EXPLORER = "DEVICE_FILE_EXPLORER";
    private static final String TYPE = "TYPE";
    private static final String TIME = "TIME";
    private static final String OPTION = "OPTION";
    private static final String START = "START_DEVICE_FILE_EXPLORER";
    private static final String NEW_FILE = "NEW_FILE";
    private static final String OPEN_FILE = "OPEN_FILE";
    private static final String DOWNLOAD_FILE = "DOWNLOAD_FILE";
    private static final String UPLOAD_FILE = "UPLOAD_FILE";
    private static final String DELETE_FILE = "DELETE_FILE";
    private static final String CHANGE_FILE_VIEW = "CHANGE_FILE_VIEW";
    private static final String FILE_VIEW_TYPE = "FILE_VIEW_TYPE";
    private static final String NORMAL_VIEW = "NORMAL_VIEW";
    private static final String SANDBOX_VIEW = "SANDBOX_VIEW";
    private static final String FILE_PATH = "FILE_PATH";
    private static final String OPEN_MOCK_LOCATION = "OPEN_MOCK_LOCATION";

    public static void traceStartFileExplorer(Project project, long time) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)DEVICE_FILE_EXPLORER);
        details.put((Object)OPTION, (Object)START);
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        TraceHelp.trace(project, DEVICE_FILE_EXPLORER, details.toString());
    }

    public static void traceOpenMockLocation(Project project, long time) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)DEVICE_FILE_EXPLORER);
        details.put((Object)OPTION, (Object)OPEN_MOCK_LOCATION);
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        TraceHelp.trace(project, DEVICE_FILE_EXPLORER, details.toString());
    }

    public static String pathNameTransfer(String path) {
        for (PathNameMap pathName : PathNameMap.values()) {
            if (!path.contains(pathName.getDescription())) continue;
            return pathName.name();
        }
        return PathNameMap.UNKOWN.name();
    }

    public static void traceNewFile(Project project, long time, String path) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)DEVICE_FILE_EXPLORER);
        details.put((Object)OPTION, (Object)NEW_FILE);
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        details.put((Object)FILE_PATH, (Object)TraceHelp.pathNameTransfer(path));
        TraceHelp.trace(project, DEVICE_FILE_EXPLORER, details.toString());
    }

    public static void traceOpenFile(Project project, long time, String path) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)DEVICE_FILE_EXPLORER);
        details.put((Object)OPTION, (Object)OPEN_FILE);
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        details.put((Object)FILE_PATH, (Object)TraceHelp.pathNameTransfer(path));
        TraceHelp.trace(project, DEVICE_FILE_EXPLORER, details.toString());
    }

    public static void traceDownloadFile(Project project, long time, String path) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)DEVICE_FILE_EXPLORER);
        details.put((Object)OPTION, (Object)DOWNLOAD_FILE);
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        details.put((Object)FILE_PATH, (Object)TraceHelp.pathNameTransfer(path));
        TraceHelp.trace(project, DEVICE_FILE_EXPLORER, details.toString());
    }

    public static void traceUploadFile(Project project, long time, String path) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)DEVICE_FILE_EXPLORER);
        details.put((Object)OPTION, (Object)UPLOAD_FILE);
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        details.put((Object)FILE_PATH, (Object)TraceHelp.pathNameTransfer(path));
        TraceHelp.trace(project, DEVICE_FILE_EXPLORER, details.toString());
    }

    public static void traceDeleteFile(Project project, long time, String path) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)DEVICE_FILE_EXPLORER);
        details.put((Object)OPTION, (Object)DELETE_FILE);
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        details.put((Object)FILE_PATH, (Object)TraceHelp.pathNameTransfer(path));
        TraceHelp.trace(project, DEVICE_FILE_EXPLORER, details.toString());
    }

    public static void traceChangeFileView(Project project, boolean isSandboxView, long time) {
        JSONObject details = new JSONObject();
        details.put((Object)TYPE, (Object)DEVICE_FILE_EXPLORER);
        details.put((Object)OPTION, (Object)CHANGE_FILE_VIEW);
        details.put((Object)FILE_VIEW_TYPE, (Object)(isSandboxView ? SANDBOX_VIEW : NORMAL_VIEW));
        details.put((Object)TIME, (Object)TraceHelp.timeFormat(time));
        TraceHelp.trace(project, DEVICE_FILE_EXPLORER, details.toString());
    }

    private static void trace(Project project, String action, String details) {
        ProjectModel projectModel;
        ApplicationInfo info = ApplicationInfo.getInstance();
        if (info == null) {
            return;
        }
        TraceDataBean data = new TraceDataBean(SID, info.getFullVersion(), action, details);
        if (project != null && (projectModel = ProjectModelManager.getInstance().getTargetProjectModel(project)) != null) {
            String projectId = ProjectUtil.getProjectId((String)projectModel.getProjectPath());
            String bundleName = projectModel.getBundleName();
            data.setProjectId(projectId);
            data.setBundleName(bundleName);
        }
        TraceUtil.trace((TraceDataBean)data, (Topic)HarmonyCustomTopic.topic);
    }

    private static String timeFormat(long time) {
        SimpleDateFormat dateFormat = new SimpleDateFormat("MM/dd HH:mm:ss");
        return dateFormat.format(time);
    }

    public static enum PathNameMap {
        D12B("/data/app/el2/100/base/"),
        D12D("/data/app/el2/100/database/"),
        DLTP("/data/local/tmp/"),
        DLFF("/data/log/faultlog/faultlogger"),
        DLHG("/data/log/hilog"),
        SMLFD("/storage/media/100/local/files/Docs/"),
        SMLFP("/storage/media/100/local/files/Photo/"),
        SFTS("/system/fonts/"),
        UNKOWN("unkown");

        private final String description;

        private PathNameMap(String description) {
            this.description = description;
        }

        public String getDescription() {
            return this.description;
        }
    }
}

