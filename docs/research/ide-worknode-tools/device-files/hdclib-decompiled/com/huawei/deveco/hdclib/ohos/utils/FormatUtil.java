/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationType
 *  com.intellij.notification.Notifications$Bus
 *  com.intellij.openapi.util.text.StringUtil
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.hdclib.ohos.utils;

import com.huawei.deveco.hdclib.ohos.utils.TraceHelp;
import com.intellij.notification.Notification;
import com.intellij.notification.NotificationType;
import com.intellij.notification.Notifications;
import com.intellij.openapi.util.text.StringUtil;
import java.math.BigInteger;
import org.jetbrains.annotations.Nullable;

public class FormatUtil {
    public static final String ASTERISK_DOT = "***.";
    private static final String ERROR_NOTIFICATION_TEMPLATE = "    <html>\n        <body>\n            <p>ErrorCode: %s</p>\n            <p>ErrorDescription: %s</p>\n        </body>\n    </html>\n";

    public static String bufferSizeToString(byte[] bufferSize) throws NumberFormatException {
        return new BigInteger(bufferSize).toString();
    }

    public static String anonymousString(String str) {
        if (str == null || str.length() < 3) {
            return str;
        }
        int pos = str.length() / 3;
        String anonymousStr = "*".repeat(pos);
        StringBuilder sb = new StringBuilder(str);
        sb.replace(pos, pos * 2, anonymousStr);
        return sb.toString();
    }

    @Nullable
    public static String maskPackageName(String packageName) {
        if (StringUtil.isEmpty((String)packageName)) {
            return packageName;
        }
        String[] parts = packageName.split("\\.");
        if (parts.length < 2) {
            return packageName;
        }
        return ASTERISK_DOT + parts[parts.length - 1];
    }

    public static void formatNotifyError(String tag, String errorCode, String errorDescription) {
        String message = String.format(ERROR_NOTIFICATION_TEMPLATE, errorCode, errorDescription);
        Notifications.Bus.notify((Notification)new Notification(tag, tag, message, NotificationType.ERROR));
        TraceHelp.traceDebugError(errorCode, errorDescription, null);
    }
}

