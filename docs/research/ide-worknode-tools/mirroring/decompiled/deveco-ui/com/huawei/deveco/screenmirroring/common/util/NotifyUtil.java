/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationType
 *  com.intellij.notification.Notifications$Bus
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 */
package com.huawei.deveco.screenmirroring.common.util;

import com.huawei.deveco.screenmirroring.common.configuration.Constants;
import com.huawei.deveco.screenmirroring.common.util.ScreenMirroringBundle;
import com.intellij.notification.Notification;
import com.intellij.notification.NotificationType;
import com.intellij.notification.Notifications;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import java.io.File;
import java.io.IOException;
import java.util.List;
import java.util.Locale;

public class NotifyUtil {
    private static final Logger LOGGER = Logger.getInstance(NotifyUtil.class);

    public static void infoNotify(List<String> infoList, Project project, NotificationType type) {
        for (String info : infoList) {
            if (info.isEmpty()) continue;
            NotifyUtil.notify(info, project, type);
        }
    }

    private static void notify(String info, Project project, NotificationType type) {
        if (info.isEmpty()) {
            return;
        }
        Notification notification = new Notification(Constants.SCREEN_MIRRORING_WINDOW_NAME, Constants.SCREEN_MIRRORING_WINDOW_NAME, info, type);
        Notifications.Bus.notify((Notification)notification, (Project)project);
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

    public static boolean validateFilePath(String filePath) {
        if (filePath.matches(Constants.FILE_PATH_PATTERN.pattern())) {
            return true;
        }
        String errorInfo = String.format(Locale.ENGLISH, ScreenMirroringBundle.message("local.path.info"), new Object[0]);
        ApplicationManager.getApplication().invokeAndWait(() -> Messages.showErrorDialog((String)errorInfo, (String)ScreenMirroringBundle.message("error")));
        return false;
    }

    private static boolean validateFileName(String fileName, String type) {
        if (fileName.matches(Constants.FILE_NAME_PATTERN.pattern())) {
            return true;
        }
        String errorInfo = String.format(Locale.ENGLISH, ScreenMirroringBundle.message("cannot.operate.info"), type, fileName);
        ApplicationManager.getApplication().invokeAndWait(() -> Messages.showErrorDialog((String)errorInfo, (String)ScreenMirroringBundle.message("error")));
        return false;
    }

    private static String getFileTypeInfo(boolean isFile) {
        return isFile ? ScreenMirroringBundle.message("file.option.error") : ScreenMirroringBundle.message("directory.option.error");
    }

    public static boolean validateFile(File file) {
        if (file != null && file.exists()) {
            try {
                return NotifyUtil.validateFilePath(file.getCanonicalPath()) && NotifyUtil.validateFileName(file.getName(), NotifyUtil.getFileTypeInfo(file.isFile()));
            }
            catch (IOException exception) {
                LOGGER.warn(String.format(Locale.ENGLISH, "get canonical path failed, file path: %s", NotifyUtil.anonymousString(file.getPath())), (Throwable)exception);
            }
        }
        return false;
    }
}

