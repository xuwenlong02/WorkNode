/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.io.FileUtil
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hdclib.ohos.dfx;

import com.huawei.deveco.hdclib.ohos.client.CanCancelReceiver;
import com.huawei.deveco.hdclib.ohos.dfx.ExceptionData;
import com.huawei.deveco.hdclib.ohos.dfx.HiLogItem;
import com.huawei.deveco.hdclib.ohos.dfx.LogCollectUtil;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.io.FileUtil;
import java.io.BufferedWriter;
import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.nio.file.Paths;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.concurrent.CountDownLatch;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.apache.commons.lang3.StringUtils;

public class HiLogCollectReceiver
extends CanCancelReceiver {
    public static final String CORE_LOG_TYPE = "core";
    public static final String KMSG_LOG_TYPE = "kmsg";
    public static final String ONLY_PRERELEASE_LOG_TYPE = "only_prerelease";
    public static final String LOG_COMMAND = "shell hilog -t %s";
    public static final String TIME_OUT = "timeOut";
    private static final Logger LOG = Logger.getInstance(HiLogCollectReceiver.class);
    private static final String HILOG_SUFFIX = ".log";
    private static final String TAG = "HilogCollectReceiver";
    private static final String HI_LOG_DIRECTORY = "hilog";
    private static final String DATE_TIME = "^\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}.\\d{3}";
    private static final String DATE_TIME_WITHOUT_MILL = "^\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}";
    private static final Pattern PATTERN = Pattern.compile("^\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}.\\d{3}");
    private static final Pattern PATTERN_WITHOUT_MILL = Pattern.compile("^\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}");
    private static final DateTimeFormatter DATE_FORMAT = DateTimeFormatter.ofPattern("MM-dd HH:mm:ss.SSS");
    private static final DateTimeFormatter DATE_FORMAT_NAME = DateTimeFormatter.ofPattern("yyyyMMdd-HHmmssSSS");
    private static final DateTimeFormatter DATE_FORMAT_NAME_DEVICE = DateTimeFormatter.ofPattern("MMdd-HHmmssSSS");
    private static final String HYPHEN = "-";
    private static final String MILL_SUFFIX = ".000";
    private static final String DEFAULT_TIME = "12-31 24:59:59.999";
    private static final long DELAY_TIME = 10000L;
    private static final String ANONYMOUS_COMMAND = "Exception anonymous command: ";
    private final ExceptionData data;
    private boolean isCancelled = false;
    private final String path = PathManager.getLogPath();
    private final String logName;
    private final StringBuilder message = new StringBuilder();
    private final CountDownLatch countDownLatch;
    private final String endTime;
    private final String logPath;

    public HiLogCollectReceiver(ExceptionData data, String logName, CountDownLatch countDownLatch) {
        this.data = data;
        this.endTime = LocalDateTime.ofInstant(Instant.ofEpochMilli(data.deviceTime() + 10000L), ZoneId.systemDefault()).format(DATE_FORMAT);
        this.logName = logName;
        this.countDownLatch = countDownLatch;
        this.logPath = this.initLogPath();
        this.writeLog(ANONYMOUS_COMMAND + data.command() + System.lineSeparator());
    }

    @Override
    public void cancel() {
        this.isCancelled = true;
    }

    @Override
    public boolean isCancelled() {
        return this.isCancelled;
    }

    @Override
    public void processData(String line) {
        if (this.isCancelled) {
            return;
        }
        HiLogItem item = this.parseLogLine(line);
        if (StringUtils.compare((String)item.time(), (String)this.endTime) > 0 || this.isCancelled()) {
            this.cancel();
            this.countDownLatch.countDown();
            return;
        }
        this.writeLog(item.message());
        this.writeLog(System.lineSeparator());
    }

    @Override
    public void onThrowable(Exception exception) {
        LOG.warn("collect log timeout");
    }

    private HiLogItem parseLogLine(String line) {
        Matcher matcher = PATTERN.matcher(line);
        Object time = DEFAULT_TIME;
        if (matcher.find()) {
            time = matcher.group();
        } else {
            Matcher matcherWithoutMill = PATTERN_WITHOUT_MILL.matcher(line);
            if (matcherWithoutMill.find()) {
                time = matcherWithoutMill.group();
                time = (String)time + MILL_SUFFIX;
            }
        }
        return new HiLogItem((String)time, line);
    }

    private String initLogPath() {
        String exceptionTime = LocalDateTime.ofInstant(Instant.ofEpochMilli(this.data.localTime()), ZoneId.systemDefault()).format(DATE_FORMAT_NAME);
        String deviceTime = LocalDateTime.ofInstant(Instant.ofEpochMilli(this.data.deviceTime()), ZoneId.systemDefault()).format(DATE_FORMAT_NAME_DEVICE);
        String directoryName = this.data.exceptionType() + HYPHEN + exceptionTime + HYPHEN + deviceTime;
        String directoryPath = Paths.get(this.path, HI_LOG_DIRECTORY, directoryName).toString();
        if (!FileUtil.exists((String)directoryPath)) {
            FileUtil.createDirectory((File)new File(directoryPath));
        }
        return Paths.get(directoryPath, this.logName + HILOG_SUFFIX).toString();
    }

    private void writeLog(String message) {
        String writeMessage = message;
        if (this.logName.equals(CORE_LOG_TYPE) || this.logName.equals(ONLY_PRERELEASE_LOG_TYPE)) {
            writeMessage = LogCollectUtil.anonymousProcessName(message);
        }
        try (BufferedWriter writer = new BufferedWriter(new FileWriter(this.logPath, true));){
            writer.write(writeMessage);
        }
        catch (IOException e) {
            LOG.warn("write log fail");
        }
    }
}

