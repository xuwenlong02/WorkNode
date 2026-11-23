/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.plugins.PluginManager
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.extensions.PluginDescriptor
 *  com.intellij.openapi.util.SystemInfo
 *  org.apache.commons.io.FileUtils
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.insight.ohos.utils;

import com.huawei.deveco.insight.ohos.model.dto.ExecuteResult;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.ShellCommand;
import com.intellij.ide.plugins.PluginManager;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.extensions.PluginDescriptor;
import com.intellij.openapi.util.SystemInfo;
import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Optional;
import org.apache.commons.io.FileUtils;
import org.apache.commons.lang3.StringUtils;

public class ExecutableUtils {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(ExecutableUtils.class);
    private static final String TRACE_STREAMER_PATH_MAC = "tools/profiler/dic_server/trace_streamer";
    private static final String TRACE_STREAMER_PATH_WINDOWS = "tools/profiler/dic_server/trace_streamer.exe";
    private static final String RAWHEAP_TRANSLATE_TOOL_PATH_MAC = "sdk/default/openharmony/toolchains/rawheap_translator";
    private static final String RAWHEAP_TRANSLATE_TOOL_PATH_WINDOWS = "sdk/default/openharmony/toolchains/rawheap_translator.exe";
    private static final String DIC_SERVER_PATH_MAC = "tools/profiler/dic_server/dic_server";
    private static final String DIC_SERVER_PATH_WINDOWS = "tools/profiler/dic_server/dic_server.exe";
    private static final String PROFILER_PATH = "/ohos-profiler";

    public static String getServerInstallPath() {
        if (SystemInfo.isWindows) {
            return ExecutableUtils.getFilePath(DIC_SERVER_PATH_WINDOWS);
        }
        if (SystemInfo.isMac) {
            return ExecutableUtils.getFilePath(DIC_SERVER_PATH_MAC);
        }
        return "";
    }

    public static String getTraceStreamerPath() {
        if (SystemInfo.isWindows) {
            return ExecutableUtils.getFilePath(TRACE_STREAMER_PATH_WINDOWS);
        }
        if (SystemInfo.isMac) {
            return ExecutableUtils.getFilePath(TRACE_STREAMER_PATH_MAC);
        }
        LOGGER.warn("Failed to get trace streamer path, system not supported");
        return "";
    }

    public static Optional<String> getRawHeapTranslatorPath() {
        if (SystemInfo.isWindows) {
            return Optional.of(ExecutableUtils.getFilePath(RAWHEAP_TRANSLATE_TOOL_PATH_WINDOWS));
        }
        if (SystemInfo.isMac) {
            return Optional.of(ExecutableUtils.getFilePath(RAWHEAP_TRANSLATE_TOOL_PATH_MAC));
        }
        LOGGER.warn("Failed to get RawHeap Translate Tool path, system not supported");
        return Optional.empty();
    }

    private static String getFilePath(String pathSuffix) {
        Object toolParentPath;
        PluginDescriptor pluginDescriptor = PluginManager.getPluginByClass(ExecutableUtils.class);
        if (pluginDescriptor == null) {
            return "";
        }
        Object object = toolParentPath = pluginDescriptor.getPluginPath().startsWith(PathManager.getHomePath()) ? PathManager.getHomePath() : PathManager.getPluginsPath() + PROFILER_PATH;
        if (StringUtils.isEmpty((CharSequence)toolParentPath)) {
            LOGGER.warn("deveco studio path is not found");
            return "";
        }
        File target = FileUtils.getFile((String[])new String[]{toolParentPath, pathSuffix});
        try {
            return target.getCanonicalPath();
        }
        catch (IOException e) {
            LOGGER.warn("get canonical path error");
            return "";
        }
    }

    public static String ext(String windowsExtension, String macExtension) {
        if (SystemInfo.isWindows) {
            return windowsExtension;
        }
        if (SystemInfo.isMac) {
            return macExtension;
        }
        return "";
    }

    public static Boolean isPortOccupied(Integer port) {
        ArrayList<String> processArgs = new ArrayList<String>();
        if (SystemInfo.isWindows) {
            processArgs.add("CMD");
            processArgs.add("/C");
            processArgs.add("netstat -ano | findstr");
            processArgs.add(port.toString());
        } else {
            processArgs.add("/bin/sh");
            processArgs.add("-c");
            processArgs.add("lsof -i:" + port.toString());
        }
        Optional<ExecuteResult> result = ShellCommand.executeCommand(processArgs);
        return result.isPresent() && result.get().getExitCode() == 0 && ShellCommand.isValid(result.get().getExecuteOut(), port.toString());
    }
}

