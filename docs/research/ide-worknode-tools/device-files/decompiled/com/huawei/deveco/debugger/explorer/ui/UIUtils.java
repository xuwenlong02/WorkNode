/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.progress.CustomThreadFactory
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationAction
 *  com.intellij.notification.NotificationType
 *  com.intellij.notification.Notifications$Bus
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.util.SystemInfo
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.common.progress.CustomThreadFactory;
import com.huawei.deveco.debugger.explorer.DeviceFileExplorerToolWindowFactory;
import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceTypeEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.intellij.notification.Notification;
import com.intellij.notification.NotificationAction;
import com.intellij.notification.NotificationType;
import com.intellij.notification.Notifications;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.util.SystemInfo;
import java.awt.Desktop;
import java.awt.EventQueue;
import java.awt.event.MouseEvent;
import java.io.File;
import java.io.IOException;
import java.lang.reflect.InvocationTargetException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.SynchronousQueue;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import javax.swing.JComboBox;
import javax.swing.SwingUtilities;

public final class UIUtils {
    private static final Logger LOG = Logger.getInstance(UIUtils.class);
    private static final ThreadPoolExecutor EXECUTOR = new ThreadPoolExecutor(2, 5, 10L, TimeUnit.MINUTES, new SynchronousQueue<Runnable>(), (ThreadFactory)new CustomThreadFactory("deviceFileBrowserExecutor"));
    private static final Map<Project, Boolean> TREE_EXPAND_MAP = new HashMap<Project, Boolean>();
    private static final ThreadPoolExecutor SINGLE_POOL_EXECUTOR = new ThreadPoolExecutor(1, 1, 0L, TimeUnit.MILLISECONDS, new LinkedBlockingQueue<Runnable>(100), (ThreadFactory)new CustomThreadFactory("deviceFileBrowser"));

    static void anSyncExecutor(Runnable runnable) {
        EXECUTOR.execute(runnable);
    }

    static void invokeInDispatchThread(Runnable runnable) {
        if (EventQueue.isDispatchThread()) {
            runnable.run();
            return;
        }
        try {
            EventQueue.invokeAndWait(runnable);
        }
        catch (InterruptedException | InvocationTargetException e) {
            LOG.warn("File operation error");
        }
    }

    static void infoNotify(List<String> infoList, Project project) {
        for (String info : infoList) {
            if (info.isEmpty()) continue;
            UIUtils.notify(info, project, NotificationType.INFORMATION);
        }
    }

    static void notify(String info, Project project, NotificationType type) {
        if (info.isEmpty()) {
            return;
        }
        Notification notification = new Notification(DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID, DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID, info, type);
        Notifications.Bus.notify((Notification)notification, (Project)project);
    }

    static void infoNotify(List<String> infoList, Project project, String localPath) {
        for (String info : infoList) {
            if (info.isEmpty()) continue;
            UIUtils.notify(info, project, localPath, NotificationType.INFORMATION);
        }
    }

    static void notify(String info, Project project, String localPath, NotificationType notificationType) {
        Notification notification = new Notification(DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID, DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID, info, notificationType);
        NotificationAction notificationAction = NotificationAction.create((String)ExplorerMessageBundle.message("show_in_folder", new Object[0]), (anActionEvent, notification1) -> {
            try {
                Desktop.getDesktop().open(new File(localPath));
            }
            catch (IOException e) {
                LOG.info("open export dir fail!");
                notification.expire();
            }
            catch (IllegalArgumentException exception) {
                Messages.showErrorDialog((String)exception.getMessage(), (String)"Error");
                notification.expire();
            }
        });
        notification.addAction((AnAction)notificationAction);
        Notifications.Bus.notify((Notification)notification, (Project)project);
    }

    public static boolean isBusy(DeviceFileExplorerEditor editor) {
        if (editor.progressPanel.isVisible()) {
            UIUtils.infoNotify(List.of(ExplorerMessageBundle.message("hdc.busy.info", new Object[0])), editor.project);
            return true;
        }
        return false;
    }

    static void setTreeExpand(Project project, boolean isExpand) {
        TREE_EXPAND_MAP.put(project, isExpand);
    }

    static boolean getTreeExpand(Project project) {
        return TREE_EXPAND_MAP.getOrDefault(project, false);
    }

    public static void clearTreeExpand(Project project) {
        TREE_EXPAND_MAP.remove(project);
    }

    static int getFirstDeviceIndex(JComboBox<DeviceEntry> deviceCombo) {
        for (int deviceIndex = 0; deviceIndex < deviceCombo.getItemCount(); ++deviceIndex) {
            if (deviceCombo.getItemAt(deviceIndex) instanceof DeviceTypeEntry) continue;
            return deviceIndex;
        }
        return -1;
    }

    static boolean isRightMouseButton(MouseEvent e) {
        if (SystemInfo.isMac) {
            return e.isPopupTrigger();
        }
        return SwingUtilities.isRightMouseButton(e);
    }

    public static void runInSingleThreadPool(Runnable runnable) {
        SINGLE_POOL_EXECUTOR.execute(runnable);
    }

    public static void runSyncInUIThread(Runnable runnable) {
        if (ApplicationManager.getApplication().isDispatchThread()) {
            runnable.run();
            return;
        }
        ApplicationManager.getApplication().invokeAndWait(runnable);
    }
}

