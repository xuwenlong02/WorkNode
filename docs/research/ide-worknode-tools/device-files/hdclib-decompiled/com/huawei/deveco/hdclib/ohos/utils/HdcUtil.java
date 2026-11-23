/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationType
 *  com.intellij.notification.Notifications$Bus
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.hdclib.ohos.utils;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.huawei.deveco.hdclib.ohos.client.Client;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.utils.FormatUtil;
import com.intellij.notification.Notification;
import com.intellij.notification.NotificationType;
import com.intellij.notification.Notifications;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.TimeoutException;
import org.jetbrains.annotations.NotNull;

public class HdcUtil {
    private static final Logger LOG = Logger.getInstance(HdcUtil.class);
    private static final String TAG = "HdcUtil";
    private static final int PLATFORM_UNKNOWN = 0;
    private static final int PLATFORM_LINUX = 1;
    private static final int PLATFORM_WINDOWS = 2;
    private static final int PLATFORM_DARWIN = 3;
    private static final int CURRENT_PLATFORM = HdcUtil.currentPlatform();
    private static final String HDCD_VERSION_COMMAND = "hdcd -v";
    private static final int VERSION_COUNT = 4;

    public static String ext(String windowsExtension, String nonWindowsExtension) {
        if (CURRENT_PLATFORM == 2) {
            return windowsExtension;
        }
        return nonWindowsExtension;
    }

    private static int currentPlatform() {
        String os = System.getProperty("os.name");
        if (os.startsWith("Mac OS")) {
            return 3;
        }
        if (os.startsWith("Windows")) {
            return 2;
        }
        return os.startsWith("Linux") ? 1 : 0;
    }

    public static void threadSleep(long milliSec) {
        try {
            Thread.sleep(milliSec);
        }
        catch (InterruptedException error) {
            LOG.info(String.format("DeviceMonitor threadSleep %s", error.getMessage()));
        }
    }

    public static String getHdcdVersion(@NotNull Client client, int timeout) {
        if (client == null) {
            HdcUtil.$$$reportNull$$$0(0);
        }
        try {
            return client.sendSyncShellCommand(HDCD_VERSION_COMMAND, timeout);
        }
        catch (TimeoutException exception) {
            String message = String.format(Locale.ENGLISH, "Running the '%s' command times out. ", HDCD_VERSION_COMMAND);
            LOG.info(String.format("%s %s", message, exception.getMessage()));
            return "";
        }
    }

    @NotNull
    public static String getWorkSchedulerDumpCommand(String bundleName, String workSchedulerAbilityName) {
        if (StringUtil.isEmpty((String)bundleName) || StringUtil.isEmpty((String)workSchedulerAbilityName)) {
            throw new IllegalArgumentException("bundleName is empty or workSchedulerAbilityName is empty");
        }
        String string = String.format(Locale.ENGLISH, "hidumper -s 1904 -a '-t %s %s'", bundleName, workSchedulerAbilityName);
        if (string == null) {
            HdcUtil.$$$reportNull$$$0(1);
        }
        return string;
    }

    public static String executeWorkSchedulerDumpCommand(@NotNull Client client, String bundleName, String workSchedulerAbilityName, int timeout) {
        if (client == null) {
            HdcUtil.$$$reportNull$$$0(2);
        }
        String workSchedulerDumpCommand = HdcUtil.getWorkSchedulerDumpCommand(bundleName, workSchedulerAbilityName);
        try {
            return client.sendSyncShellCommand(workSchedulerDumpCommand, timeout);
        }
        catch (TimeoutException exception) {
            String maskedBundleName = FormatUtil.maskPackageName(bundleName);
            String workSchedulerCommandLog = HdcUtil.getWorkSchedulerDumpCommand(maskedBundleName, workSchedulerAbilityName);
            String message = String.format(Locale.ENGLISH, "Running the '%s' command times out. ", workSchedulerCommandLog);
            LOG.info(String.format("%s %s", message, exception.getMessage()));
            return "";
        }
    }

    public static boolean isAppDebugCertificate(Devices devices, String appName) {
        String appProvisionTypeResult;
        if (devices == null || appName == null) {
            return false;
        }
        String appProvisionCmd = "bm dump -n %s | grep appProvisionType";
        String debugAppProvisionResult = "\"appProvisionType\": \"debug\"";
        int startHdcServerSleepTime = 3000;
        try {
            appProvisionTypeResult = devices.getClient().sendSyncShellCommand(String.format(appProvisionCmd, appName), startHdcServerSleepTime);
        }
        catch (TimeoutException e) {
            LOG.warn("[HDC Util]bm dump -n for appProvisionType timeout");
            return false;
        }
        return !appProvisionTypeResult.isEmpty() && appProvisionTypeResult.contains(debugAppProvisionResult);
    }

    public static int compareVersion(String version1, String version2) throws NumberFormatException, VersionException {
        String[] versions1 = version1.split("\\.");
        String[] versions2 = version2.split("\\.");
        if (versions1.length != 4 || versions2.length != 4) {
            throw new VersionException();
        }
        for (int i = 0; i < 4; ++i) {
            int v2;
            int v1 = Integer.parseInt(versions1[i]);
            if (v1 > (v2 = Integer.parseInt(versions2[i]))) {
                return 1;
            }
            if (v1 >= v2) continue;
            return -1;
        }
        return 0;
    }

    public static int compareApiVersion(String baseVersion, String versionStr) throws NumberFormatException, VersionException {
        if (baseVersion == null || versionStr == null) {
            throw new VersionException(baseVersion, versionStr);
        }
        String[] baseVersionParts = baseVersion.split("\\.");
        String[] versionStrParts = versionStr.split("\\.");
        int length = Math.max(baseVersionParts.length, versionStrParts.length);
        for (int i = 0; i < length; ++i) {
            try {
                int verNum;
                int baseNum = i < baseVersionParts.length ? Integer.parseInt(baseVersionParts[i]) : 0;
                int n = verNum = i < versionStrParts.length ? Integer.parseInt(versionStrParts[i]) : 0;
                if (baseNum < verNum) {
                    return -1;
                }
                if (baseNum <= verNum) continue;
                return 1;
            }
            catch (NumberFormatException e) {
                throw new VersionException();
            }
        }
        return 0;
    }

    public static Optional<JSONObject> getDumpJsonResult(@NotNull Devices device, String bundleName, int timeout) {
        if (device == null) {
            HdcUtil.$$$reportNull$$$0(3);
        }
        Client client = device.getClient();
        String dumpJson = client.getDumpJson(bundleName, timeout);
        return HdcUtil.parseDumpJson(dumpJson);
    }

    public static boolean isAllowPermission(@NotNull String reqPermission, @NotNull JSONObject dumpObject) {
        if (reqPermission == null) {
            HdcUtil.$$$reportNull$$$0(4);
        }
        if (dumpObject == null) {
            HdcUtil.$$$reportNull$$$0(5);
        }
        JSONArray reqPermissions = dumpObject.getJSONArray("reqPermissions");
        String[] reqPermissionsList = (String[])reqPermissions.toArray(String.class, new JSONReader.Feature[]{JSONReader.Feature.EmptyStringAsNull});
        JSONArray reqPermissionStates = dumpObject.getJSONArray("reqPermissionStates");
        Integer[] reqPermissionStateList = (Integer[])reqPermissionStates.toArray(Integer.class, new JSONReader.Feature[]{JSONReader.Feature.EmptyStringAsNull});
        int reqPermissionIndex = -1;
        for (int index = 0; index < reqPermissionsList.length; ++index) {
            if (!reqPermission.equals(reqPermissionsList[index])) continue;
            reqPermissionIndex = index;
            break;
        }
        if (reqPermissionIndex < 0 || reqPermissionIndex >= reqPermissionStateList.length) {
            return false;
        }
        return reqPermissionStateList[reqPermissionIndex] == 0;
    }

    public static boolean isAppProvisionDebug(@NotNull JSONObject dumpObject) {
        JSONObject applicationInfo;
        if (dumpObject == null) {
            HdcUtil.$$$reportNull$$$0(6);
        }
        if ((applicationInfo = dumpObject.getJSONObject("applicationInfo")) == null) {
            return false;
        }
        String appProvisionType = applicationInfo.getString("appProvisionType");
        return "debug".equals(appProvisionType);
    }

    private static Optional<JSONObject> parseDumpJson(String dumpJson) {
        try {
            JSONObject dumpObject = JSON.parseObject((String)dumpJson);
            return Optional.ofNullable(dumpObject);
        }
        catch (JSONException exception) {
            LOG.warn("fail to parse dump json.");
            return Optional.empty();
        }
    }

    public static void showNotification(String title, String message, NotificationType type) {
        Notifications.Bus.notify((Notification)new Notification(title, title, message, type));
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 1 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "client";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/deveco/hdclib/ohos/utils/HdcUtil";
                break;
            }
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "device";
                break;
            }
            case 4: {
                objectArray2 = objectArray3;
                objectArray3[0] = "reqPermission";
                break;
            }
            case 5: 
            case 6: {
                objectArray2 = objectArray3;
                objectArray3[0] = "dumpObject";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/deveco/hdclib/ohos/utils/HdcUtil";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "getWorkSchedulerDumpCommand";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "getHdcdVersion";
                break;
            }
            case 1: {
                break;
            }
            case 2: {
                objectArray = objectArray;
                objectArray[2] = "executeWorkSchedulerDumpCommand";
                break;
            }
            case 3: {
                objectArray = objectArray;
                objectArray[2] = "getDumpJsonResult";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray;
                objectArray[2] = "isAllowPermission";
                break;
            }
            case 6: {
                objectArray = objectArray;
                objectArray[2] = "isAppProvisionDebug";
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 1 -> new IllegalStateException(string);
        };
    }

    public static class VersionException
    extends RuntimeException {
        public VersionException() {
            super("Compare version failed!");
        }

        public VersionException(String version1, String version2) {
            super("Compare version failed, version1: " + version1 + " version2: " + version2);
        }
    }
}

