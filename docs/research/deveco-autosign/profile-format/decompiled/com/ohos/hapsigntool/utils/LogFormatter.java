/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.utils;

import java.text.DateFormat;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.logging.Formatter;
import java.util.logging.LogRecord;

public class LogFormatter
extends Formatter {
    private static final DateFormat DATE_FORMAT = new SimpleDateFormat("MM-dd HH:mm:ss.SSS");

    @Override
    public String format(LogRecord record) {
        StringBuilder stringBuilder = new StringBuilder();
        stringBuilder.append(DATE_FORMAT.format(new Date(record.getMillis()))).append(" ").append(this.formatMessage(record)).append(System.lineSeparator());
        return stringBuilder.toString();
    }
}

