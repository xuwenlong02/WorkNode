/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.hdc;

import java.util.Set;
import java.util.concurrent.CopyOnWriteArraySet;

@Deprecated
public final class Hilog {
    private static LogLevel memLevel = LogLevel.INFO;
    private static final String SEPARATOR = System.getProperty("line.separator");
    private static final Set<ILogOutput> OUT_PUT_LOGGERS = new CopyOnWriteArraySet<ILogOutput>();
    private static ILogOutput sLogOutput;

    public static void setLogLevel(LogLevel level) {
        memLevel = level;
    }

    public static LogLevel getLogLevel() {
        return memLevel;
    }

    public static void verbose(String tag, String message) {
        Hilog.println(LogLevel.VERBOSE, tag, message);
    }

    public static void debug(String tag, String message) {
        Hilog.println(LogLevel.DEBUG, tag, message);
    }

    public static void info(String tag, String message) {
        Hilog.println(LogLevel.INFO, tag, message);
    }

    public static void warn(String tag, String message) {
        Hilog.println(LogLevel.WARN, tag, message);
    }

    public static void error(String tag, String message) {
        Hilog.println(LogLevel.ERROR, tag, message);
    }

    public static void error(String tag, Throwable throwable) {
        if (throwable != null) {
            Hilog.println(LogLevel.ERROR, tag, throwable.getMessage());
        }
    }

    private static void println(LogLevel logLevel, String tag, String message) {
        if (logLevel.getPriority() >= memLevel.getPriority()) {
            if (!OUT_PUT_LOGGERS.isEmpty()) {
                for (ILogOutput logger : OUT_PUT_LOGGERS) {
                    logger.printLog(logLevel, tag, message);
                }
            }
            if (sLogOutput != null) {
                sLogOutput.printLog(logLevel, tag, message);
            }
        }
    }

    public static void addLogger(ILogOutput logOutput) {
        OUT_PUT_LOGGERS.add(logOutput);
    }

    public static void removeLogger(ILogOutput logOutput) {
        OUT_PUT_LOGGERS.remove(logOutput);
    }

    public static void setLogOutput(ILogOutput logOutput) {
        sLogOutput = logOutput;
    }

    public static enum LogLevel {
        VERBOSE(2, "verbose", 'V'),
        INFO(3, "info", 'I'),
        DEBUG(4, "debug", 'D'),
        WARN(5, "warn", 'W'),
        ERROR(6, "error", 'E');

        private int priorityLevel;
        private String levelValue;
        private char priorityLetter;

        private LogLevel(int intPriority, String levelValue, char priorityChar) {
            this.priorityLevel = intPriority;
            this.levelValue = levelValue;
            this.priorityLetter = priorityChar;
        }

        public char getPriorityLetter() {
            return this.priorityLetter;
        }

        public int getPriority() {
            return this.priorityLevel;
        }

        public String getLevelValue() {
            return this.levelValue;
        }
    }

    @Deprecated
    public static interface ILogOutput {
        public void printLog(LogLevel var1, String var2, String var3);

        public void printAndPromptLog(LogLevel var1, String var2, String var3);
    }
}

