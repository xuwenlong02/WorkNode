/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationType
 *  com.intellij.notification.Notifications$Bus
 */
package com.huawei.deveco.hdclib.ohos.utils;

import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.utils.HdcLibMessageBundle;
import com.intellij.notification.Notification;
import com.intellij.notification.NotificationType;
import com.intellij.notification.Notifications;
import java.util.Collections;
import java.util.HashSet;
import java.util.Set;

public class DebuggingAuthorizationUtil {
    private static final String TAG = HdcLibMessageBundle.message("HARMONY_DEBUG_CONNECTOR", new Object[0]);
    private static final String CONNECTED = "Connected";
    private static final String UNAUTHORIZED = "Unauthorized";
    private static final String NO_AUTHORIZATION_INFO = HdcLibMessageBundle.message("HARMONY_DEBUG_UNAUTHORIZED", new Object[0]);
    private static final String NO_LINK_ADDRESS = "unknown...";
    private static Set<String> infoRecord = Collections.synchronizedSet(new HashSet());

    public static Status checkAndRequestAuthorization(Devices newDevice) {
        if (newDevice == null || newDevice.getState() == null || newDevice.getState().getStatus() == null) {
            return Status.OFFLINE;
        }
        String status = newDevice.getState().getStatus();
        if (status.equals(UNAUTHORIZED)) {
            DebuggingAuthorizationUtil.checkAndNotify(newDevice);
            return Status.UNAUTHORIZED;
        }
        infoRecord.remove(newDevice.getSerialNumber());
        if (status.equals(CONNECTED) && !NO_LINK_ADDRESS.equals(newDevice.getState().getAddress())) {
            return Status.ONLINE;
        }
        return Status.OFFLINE;
    }

    private static void checkAndNotify(Devices newDevice) {
        if (infoRecord.contains(newDevice.getSerialNumber())) {
            return;
        }
        infoRecord.add(newDevice.getSerialNumber());
        Notifications.Bus.notify((Notification)new Notification(TAG, TAG, NO_AUTHORIZATION_INFO, NotificationType.INFORMATION));
    }

    public static enum Status {
        UNAUTHORIZED,
        ONLINE,
        OFFLINE;

    }
}

