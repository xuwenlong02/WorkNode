/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationGroup
 *  com.intellij.notification.NotificationType
 *  com.intellij.notification.Notifications$Bus
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.openapi.wm.ToolWindowManager
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.hos.login;

import com.intellij.notification.Notification;
import com.intellij.notification.NotificationGroup;
import com.intellij.notification.NotificationType;
import com.intellij.notification.Notifications;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ToolWindowManager;
import javax.swing.SwingUtilities;
import org.jetbrains.annotations.NotNull;

public class DevEcoOutput {
    public static ToolWindow initOutput(Project project) {
        return DevEcoOutput.getToolWindow(project);
    }

    public static ToolWindow getToolWindow(Project project) {
        return ToolWindowManager.getInstance((Project)project).getToolWindow("Notifications");
    }

    public static void outHtmlToDevEcoOutput(@NotNull Project project, String content) {
        if (project == null) {
            DevEcoOutput.$$$reportNull$$$0(0);
        }
        DevEcoOutput.devecoLog(project, content, NotificationType.INFORMATION);
    }

    public static void outTextToDevEcoOutput(@NotNull Project project, String content) {
        if (project == null) {
            DevEcoOutput.$$$reportNull$$$0(1);
        }
        DevEcoOutput.devecoLog(project, content, NotificationType.INFORMATION);
    }

    private static void devecoLog(@NotNull Project project, final String content, final NotificationType notificationType) {
        if (project == null) {
            DevEcoOutput.$$$reportNull$$$0(2);
        }
        if (DevEcoOutput.isDevEcoWindowReady(project)) {
            return;
        }
        SwingUtilities.invokeLater(new Runnable(){

            @Override
            public void run() {
                String groupId = NotificationGroup.createIdWithTitle((String)"HIAI", (String)"Login");
                Notification notification = new Notification(groupId, "", content, notificationType);
                Notifications.Bus.notify((Notification)notification);
            }
        });
    }

    public static void outWarningTextToDevEcoOutput(@NotNull Project project, String content) {
        if (project == null) {
            DevEcoOutput.$$$reportNull$$$0(3);
        }
        DevEcoOutput.devecoLog(project, content, NotificationType.ERROR);
    }

    public static void showWarningActivateDevEcoOutput(Project project, String message) {
        DevEcoOutput.outWarningTextToDevEcoOutput(project, message);
    }

    public static boolean isDevEcoWindowReady(Project project) {
        if (project == null || project.isDisposed()) {
            return true;
        }
        ToolWindow window = DevEcoOutput.getToolWindow(project);
        return window == null;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        objectArray2[0] = "project";
        objectArray2[1] = "com/huawei/deveco/hos/login/DevEcoOutput";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "outHtmlToDevEcoOutput";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "outTextToDevEcoOutput";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "devecoLog";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "outWarningTextToDevEcoOutput";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

