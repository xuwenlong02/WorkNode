/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.insight.ohos.utils;

import com.huawei.deveco.insight.ohos.utils.ExecutableUtils;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import java.io.BufferedReader;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;

public final class SystemUtil {
    private static final String OS_NAME = System.getProperty("os.name").toLowerCase(Locale.ROOT);
    private static final LogPrinter LOGGER = LogPrinter.createLogger(SystemUtil.class);

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static Boolean execCommand(List<String> processArgs, boolean isRecordLog, String logName) {
        ProcessBuilder processBuilder = new ProcessBuilder(processArgs);
        if (isRecordLog) {
            processBuilder.redirectOutput(new File(logName));
        }
        Process process = null;
        try {
            if (!SystemUtil.setTraceStreamerCmdDirectory(processBuilder, processArgs)) {
                LOGGER.warn("Failed set trace streamer command directory");
                Boolean bl = false;
                return bl;
            }
            process = processBuilder.start();
            String brError = null;
            try (InputStream inputStream = process.getInputStream();
                 InputStream errorStream = process.getErrorStream();
                 BufferedReader brInputStream = new BufferedReader(new InputStreamReader(inputStream, StandardCharsets.UTF_8));
                 BufferedReader brErrorStream = new BufferedReader(new InputStreamReader(errorStream, StandardCharsets.UTF_8));){
                while (brInputStream.readLine() != null || (brError = brErrorStream.readLine()) != null) {
                    if (brError == null) continue;
                    LOGGER.warn("exec Command error:{}", brError);
                    brError = null;
                }
            }
            catch (IOException ioException) {
                LOGGER.warn("exec Command, IOException occurred");
                Boolean bl = false;
                if (process != null) {
                    process.destroy();
                }
                return bl;
            }
        }
        catch (IOException ioException) {
            LOGGER.warn("exec Command, IOException occurred");
            Boolean bl = false;
            return bl;
        }
        finally {
            if (process != null) {
                process.destroy();
            }
        }
        return true;
    }

    private static boolean setTraceStreamerCmdDirectory(ProcessBuilder processBuilder, List<String> processArgs) {
        String traceStreamerPath;
        if (processArgs == null || processArgs.isEmpty()) {
            LOGGER.warn("Failed exec command, processArgs is empty.");
            return false;
        }
        String execFilePath = processArgs.getFirst();
        if (execFilePath.equals(traceStreamerPath = ExecutableUtils.getTraceStreamerPath())) {
            File file = new File(traceStreamerPath);
            processBuilder.directory(file.getParentFile());
        }
        return true;
    }
}

