/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.hosscrcpy.a;

import java.io.PrintWriter;
import java.io.StringWriter;
import java.io.UnsupportedEncodingException;
import java.io.Writer;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.logging.ConsoleHandler;
import java.util.logging.Formatter;
import java.util.logging.Level;
import java.util.logging.LogRecord;
import java.util.logging.Logger;

public final class c {
    private static Logger a = null;

    private static void a(Level level, String string, String string2, Throwable throwable) {
        if (string == null || string2 == null) {
            return;
        }
        Object object = Logger.class;
        synchronized (Logger.class) {
            if (a == null) {
                try {
                    a = Logger.getLogger("com.huawei.hosscrcpy");
                    ConsoleHandler consoleHandler = new ConsoleHandler();
                    consoleHandler.setEncoding("UTF-8");
                    consoleHandler.setFormatter(new a(0));
                    consoleHandler.setLevel(Level.INFO);
                    a.addHandler(consoleHandler);
                    a.setLevel(Level.INFO);
                    a.setUseParentHandlers(false);
                }
                catch (UnsupportedEncodingException unsupportedEncodingException) {
                    throw new RuntimeException(unsupportedEncodingException);
                }
            }
            // ** MonitorExit[var4_5] (shouldn't be in output)
            object = new LogRecord(level, string2);
            ((LogRecord)object).setSourceClassName(string);
            if (throwable != null) {
                ((LogRecord)object).setThrown(throwable);
            }
            a.log((LogRecord)object);
            return;
        }
    }

    public static void a(String string, String string2) {
        c.a(Level.FINE, string, string2, null);
    }

    public static void b(String string, String string2) {
        c.a(Level.INFO, string, string2, null);
    }

    public static void c(String string, String string2) {
        c.a(Level.WARNING, string, string2, null);
    }

    public static void a(String string, String string2, Exception exception) {
        c.a(Level.SEVERE, string, string2, exception);
    }

    private static final class a
    extends Formatter {
        private static final SimpleDateFormat a = new SimpleDateFormat("yyyy.MM.dd/hh:mm:ss.SSS");

        private a() {
        }

        @Override
        public final String format(LogRecord logRecord) {
            if (logRecord == null) {
                return null;
            }
            Object object = logRecord.getLevel().getName();
            if (logRecord.getLevel() == Level.FINE) {
                object = "DEBUG";
            } else if (logRecord.getLevel() == Level.SEVERE) {
                object = "ERROR";
            }
            StringBuilder stringBuilder = new StringBuilder(1000);
            stringBuilder.append(a.format(new Date(logRecord.getMillis()))).append("/");
            stringBuilder.append((String)object).append(" [");
            stringBuilder.append(logRecord.getSourceClassName()).append("] ");
            stringBuilder.append(logRecord.getMessage());
            if (logRecord.getThrown() != null) {
                object = new StringWriter();
                logRecord.getThrown().printStackTrace(new PrintWriter((Writer)object));
                stringBuilder.append(": ").append(object);
            }
            stringBuilder.append("\n");
            return stringBuilder.toString();
        }

        /* synthetic */ a(byte by) {
            this();
        }
    }
}

