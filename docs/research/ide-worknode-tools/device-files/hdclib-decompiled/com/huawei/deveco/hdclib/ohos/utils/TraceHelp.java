/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.trace.GeneralCustomTopic
 *  com.huawei.deveco.common.trace.HarmonyCustomTopic
 *  com.huawei.deveco.common.trace.TraceDataBean
 *  com.huawei.deveco.common.trace.TraceUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.intellij.ide.impl.ProjectUtil
 *  com.intellij.openapi.application.ApplicationInfo
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.util.messages.Topic
 */
package com.huawei.deveco.hdclib.ohos.utils;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.trace.GeneralCustomTopic;
import com.huawei.deveco.common.trace.HarmonyCustomTopic;
import com.huawei.deveco.common.trace.TraceDataBean;
import com.huawei.deveco.common.trace.TraceUtil;
import com.huawei.deveco.hdclib.ohos.dfx.ExceptionData;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.intellij.ide.impl.ProjectUtil;
import com.intellij.openapi.application.ApplicationInfo;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import com.intellij.util.messages.Topic;
import java.text.SimpleDateFormat;
import java.time.Instant;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;

public class TraceHelp {
    public static final String TIMEOUT_EVENT_ID = "0000001";
    private static final String SID = "";
    private static final String HDC_COMMAND_FAIL = "EXECUTE_HDC_COMMAND_FAIL";
    private static final String DEBUG_ERROR = "DEBUG_ERROR";
    private static final String IDE_VERSION = ApplicationInfo.getInstance().getFullVersion();
    private static final String DFX_HDC_COMMAND = "hdc_command_exception";
    private static final String DFX_SID = "10040";
    private static final ZoneId BEIJING_ZONEID = ZoneId.of("Asia/Shanghai");
    private static final DateTimeFormatter FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss z");
    private static final List<String> FAIL_RESULTS = List.of("Device not found or connected", "[Fail]ExecuteCommand need connect-key", "[Fail][E000001]", "[Fail][E000002]", "[Fail][E000003]", "[Fail][E000004]");
    private static final List<String> COMMANDS = List.of("aa force-stop", "aa start -a", "aa start -p", "aa start", "aa test -b", "aa test", "aa attach -b", "aa force-stop", "aa process -a EntryAbility -b", "aa appdebug -g", "aa appdebug -b", "aa detach -b", "app=(`ps -eo PID,CMDLINE -P 1 | grep appspawn`);nweb=(`ps -eo PID,CMDLINE -P 1 | grep nwebspawn`);cjapp=(`ps -eo PID,CMDLINE -P 1 | grep cjappspawn`);pids=\"1\"; [[ -n \"${app[0]}\" ]] && pids+=\",${app[0]}\";[[ -n \"${nweb[0]}\" ]] && pids+=\",${nweb[0]}\";[[ -n \"${cjapp[0]}\" ]] && pids+=\",${cjapp[0]}\"; ps -ef -P $pids", "bm dump -a", "bm dump -g", "bm install -p", "bm uninstall", "bm quickfix -a -f", "bytrace -b 4096 -t", "chmod 757", "chmod 755", "cp", "fport rm", "fport ls", "fport tcp", "fport", "file send", "file recv", "ftpget -p", "hidumper -s 1201 -a \"-p Faultlogger -f", "hidumper -s 1904 -a '-t", "hidumper -s 1910 -a 'ExemptApp", "hidumper -s 1910 -a", "hidumper -s 3301 -a -t", "hidumper -s 3301 -a -f", "hidumper -s AbilityManagerService -a -a", "hidumper -s AbilityManagerService -a -l", "hidumper -s WindowManagerService -a '-a'", "hilog -v wrap", "hilog -r", "hilog", "hiperf record -a -d", "hiperf record --control stop", "hiperf record --help", "hiperf record --control prepare --clockid monotonic -p", "hiperf record --control start", "hiperf record --restart --control prepare --chkms 1 --clockid monotonic --app", "hiprofiler_cmd -k", "hiprofiler_cmd -s", "hisysevent -r -d", "hitrace --trace_begin", "host-serial", "ls -l -A", "ls -l -d", "ls -l", "ls -d", "ls", "mediatool query", "mediatool recv", "mkdir -p", "mkdir", "param set persist.ace.performance.monitor.enabled true", "param set persist.graphic.profiler.enabled 1", "param set persist.ace.performance.monitor.enabled false", "pidof hiprofiler_plugins", "ps -p", "ps -T -p", "rm -rf", "rm -r", "rm", "snapshot_display -f", "tconn", "touch", "timestamps", "track-jpid -a", "track-jpid -p", "track-jpid", "tmode port", "target mount", "uninstall", "\"uname -a\"", "version", "-b");

    public static void timeOutDfxTrace(String uniqueId, ExceptionData exceptionData) {
        String anonymousCommand = TraceHelp.getAnonymousCommand(exceptionData.command(), COMMANDS);
        JSONObject details = new JSONObject();
        details.put((Object)"command", (Object)anonymousCommand);
        details.put((Object)"time", (Object)exceptionData.deviceTime());
        details.put((Object)"happenTime", (Object)TraceHelp.getUTCTimeStr(exceptionData.localTime()));
        details.put((Object)"uniqueId", (Object)uniqueId);
        details.put((Object)"eventId", (Object)TIMEOUT_EVENT_ID);
        TraceDataBean trace = new TraceDataBean(DFX_SID, IDE_VERSION, DFX_HDC_COMMAND, details.toString());
        TraceUtil.trace((TraceDataBean)trace, (Topic)GeneralCustomTopic.topic);
    }

    public static void checkResult(String command, String commandResult) {
        for (String failResult : FAIL_RESULTS) {
            if (!commandResult.contains(failResult)) continue;
            TraceHelp.traceHdcCommandFail(command, failResult);
        }
    }

    public static void traceHdcCommandFail(String command, String failMessage) {
        String anonymousCommand = TraceHelp.getAnonymousCommand(command, COMMANDS);
        if (anonymousCommand.equals("UNKNOWN_COMMAND")) {
            return;
        }
        JSONObject details = new JSONObject();
        details.put((Object)"COMMAND", (Object)anonymousCommand);
        details.put((Object)"TIME", (Object)TraceHelp.getFormatTime());
        details.put((Object)"FAIL_MESSAGE", (Object)failMessage);
        TraceHelp.trace(HDC_COMMAND_FAIL, details.toString());
    }

    public static String getAnonymousCommand(String command, List<String> whiteList) {
        if (command == null) {
            return "UNKNOWN_COMMAND";
        }
        String realCommand = command.trim();
        if (realCommand.startsWith("hdc")) {
            realCommand = realCommand.substring("hdc".length()).trim();
        }
        if (realCommand.startsWith("shell")) {
            realCommand = realCommand.substring("shell".length()).trim();
        }
        for (String sensitiveCommand : whiteList) {
            if (!realCommand.startsWith(sensitiveCommand)) continue;
            return sensitiveCommand;
        }
        return "UNKNOWN_COMMAND";
    }

    private static void trace(String action, String details) {
        Project[] openProjects;
        ApplicationInfo info = ApplicationInfo.getInstance();
        if (info == null) {
            return;
        }
        Project project = ProjectUtil.getActiveProject();
        if (project == null && (openProjects = ProjectUtil.getOpenProjects()) != null && openProjects.length > 0) {
            project = openProjects[0];
        }
        if (project == null) {
            TraceHelp.trace(new TraceDataBean(SID, info.getFullVersion(), action, details));
            return;
        }
        ProjectModel projectModel = ProjectModelManager.getInstance().getTargetProjectModel(project);
        if (projectModel == null) {
            TraceHelp.trace(new TraceDataBean(SID, info.getFullVersion(), action, details));
            return;
        }
        String projectPath = projectModel.getProjectPath();
        String bundleName = projectModel.getBundleName();
        if (projectPath == null || bundleName == null) {
            TraceHelp.trace(new TraceDataBean(SID, info.getFullVersion(), action, details));
            return;
        }
        String projectId = com.huawei.deveco.projectmodel.ohos.util.ProjectUtil.getProjectId((String)projectPath);
        TraceHelp.trace(new TraceDataBean(SID, info.getFullVersion(), action, details, projectId, bundleName));
    }

    private static void trace(TraceDataBean bean) {
        ApplicationManager.getApplication().executeOnPooledThread(() -> TraceUtil.trace((TraceDataBean)bean, (Topic)HarmonyCustomTopic.topic));
    }

    private static String getFormatTime() {
        SimpleDateFormat dateFormat = new SimpleDateFormat("MM/dd HH:mm:ss");
        return dateFormat.format(System.currentTimeMillis());
    }

    public static String getUTCTimeStr(long timestamp) {
        Instant instant = Instant.ofEpochMilli(timestamp);
        ZonedDateTime beijingZonedDateTime = instant.atZone(ZoneId.systemDefault()).withZoneSameInstant(BEIJING_ZONEID);
        return beijingZonedDateTime.format(FORMATTER);
    }

    public static void traceDebugError(String errorCode, String errorDescription, String errorCause) {
        JSONObject jsonObject = new JSONObject();
        jsonObject.put((Object)"ErrorCode", (Object)errorCode);
        jsonObject.put((Object)"ErrorDescription", (Object)errorDescription);
        jsonObject.put((Object)"ErrorCause", (Object)errorCause);
        TraceHelp.trace(DEBUG_ERROR, jsonObject.toString());
    }
}

