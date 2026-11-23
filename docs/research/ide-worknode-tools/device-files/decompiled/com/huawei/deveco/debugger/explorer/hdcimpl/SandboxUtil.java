/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.google.common.collect.ComparisonChain
 *  com.huawei.deveco.hdclib.ohos.client.Client
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.google.common.collect.ComparisonChain;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.hdclib.ohos.client.Client;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.intellij.openapi.diagnostic.Logger;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeoutException;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;

public class SandboxUtil {
    public static final int DEFAULT_PORT = 9021;
    public static final int MAX_PORT = 9121;
    private static final Map<String, Map<String, Integer>> portMapList = new ConcurrentHashMap<String, Map<String, Integer>>();
    private static final String HDC_VERSION_PREFIX = "Ver: ";
    private static final String HDC_DEFAULT_VERSION = "Ver: 3.1.0e";
    private static final int TIME_OUT = 3000;
    private static final int RETRY_TIMES = 3;
    private static final Logger LOG = Logger.getInstance(SandboxUtil.class);
    private static final String EMULATOR = "emulator";
    private static final String EMULATOR_CHECK_SANDBOX_COMMAND = "param get emulator.sandboxview.enabled";
    private static final String UNAME_COMMAND = "uname -a";
    private static final String HONGMENG_KERNEL = "HongMeng Kernel";
    private static final String ERROR_OPTION = "error: unknown option";

    private static int getFtpPort(int lastUsedPort, DeviceEntry device) {
        for (int port = lastUsedPort; port < 9121; ++port) {
            List portInfoList = device.execShellCommand(String.format(Locale.ENGLISH, "netstat -tln | grep %d", port)).orElse(new ArrayList());
            if (!portInfoList.isEmpty() && !((String)portInfoList.get(0)).isEmpty()) continue;
            return port;
        }
        return -1;
    }

    public static Map<String, Integer> getSandboxPortMap(String deviceId) {
        return portMapList.computeIfAbsent(deviceId, tmpId -> new HashMap());
    }

    private static boolean isFtpStarted(DeviceEntry device, String bundleName) {
        int ftpPort = SandboxUtil.getSandboxPortMap(device.getName()).getOrDefault(bundleName, -1);
        if (ftpPort == -1) {
            return false;
        }
        List result = device.execShellCommand(String.format(Locale.ENGLISH, "ftpget -p %d -P guest -u anonymous localhost -l /data/storage/el2/base", ftpPort)).orElse(new ArrayList());
        return !result.contains("ftpget: connect: Connection refused");
    }

    public static int getFtpPort(String path, DeviceEntry device) {
        if (!device.isSandboxView() || path == null || "".equals(path)) {
            return -1;
        }
        String bundleName = path.split("/")[0];
        Map<String, Integer> sandboxPortMap = SandboxUtil.getSandboxPortMap(device.getName());
        int port = sandboxPortMap.getOrDefault(bundleName, -1);
        if (SandboxUtil.shouldRestartFtp(port, device)) {
            sandboxPortMap.put(bundleName, -1);
            SandboxUtil.startFtpServer(bundleName, device);
            port = sandboxPortMap.get(bundleName);
        }
        return port;
    }

    private static boolean isDebugApplication(JSONObject dumpInfo) {
        if (dumpInfo.containsKey("applicationInfo")) {
            String debug = dumpInfo.getJSONObject("applicationInfo").getString("appProvisionType");
            return "debug".equals(debug);
        }
        return false;
    }

    private static boolean isInternetPermissionOpened(JSONObject dumpInfo) {
        if (dumpInfo.containsKey("reqPermissions")) {
            return dumpInfo.getJSONArray("reqPermissions").contains((Object)"ohos.permission.INTERNET");
        }
        return false;
    }

    public static String getMainAbilityName(JSONObject dumpInfo) {
        String abilityName = "";
        if (dumpInfo.containsKey("hapModuleInfos")) {
            JSONArray hapModuleInfo = dumpInfo.getJSONArray("hapModuleInfos");
            for (int index = 0; index < hapModuleInfo.size(); ++index) {
                JSONObject moduleInfo = hapModuleInfo.getJSONObject(index);
                abilityName = moduleInfo.getString("mainAbility");
                if (moduleInfo.getIntValue("moduleType") != 1) continue;
                return abilityName;
            }
        }
        return abilityName;
    }

    public static String getSandboxPath(String path, boolean isSandboxView) {
        if (!isSandboxView) {
            return path;
        }
        if (path == null || path.isEmpty()) {
            return "";
        }
        String[] paths = path.split("/");
        if (paths.length <= 1) {
            return path;
        }
        int bundleNameLength = paths[0].length() + 1;
        if (path.length() <= bundleNameLength) {
            return path;
        }
        return path.substring(bundleNameLength);
    }

    public static String getSandboxFileName(String path) {
        if (path == null || path.isEmpty()) {
            return "";
        }
        String[] paths = path.split("/");
        if (paths.length <= 1) {
            return path;
        }
        return paths[paths.length - 1];
    }

    public static boolean startFtpServer(String bundleName, DeviceEntry device) {
        List portInfoList;
        int ftpPort = SandboxUtil.getFtpPort(device.getLastUsedPort(), device);
        if (ftpPort == -1) {
            return false;
        }
        String dumpJson = device.getDevice().getClient().getDumpJson(bundleName, 3000);
        boolean isDebug = false;
        boolean isInternetPermissionOpened = false;
        String abilityName = "";
        try {
            JSONObject dumpObject = JSON.parseObject((String)dumpJson);
            if (dumpObject == null) {
                LOG.info("Result of get bm dump doesn't contain applicaitonInfo.");
                return false;
            }
            isDebug = SandboxUtil.isDebugApplication(dumpObject);
            abilityName = SandboxUtil.getMainAbilityName(dumpObject);
            isInternetPermissionOpened = SandboxUtil.isInternetPermissionOpened(dumpObject);
        }
        catch (JSONException jsonException) {
            LOG.info("Result of JSONObject cannot transform to Json.");
            return false;
        }
        if (!isDebug || !isInternetPermissionOpened) {
            return false;
        }
        if (SandboxUtil.isFtpStarted(device, bundleName)) {
            return true;
        }
        List result = device.execShellCommand(String.format(Locale.ENGLISH, "aa process -b %s -a %s -p \"/system/bin/bftpd -D -p %d\" -S", bundleName, abilityName, ftpPort)).orElse(new ArrayList());
        if (result.contains("start native process successfully.") && !(portInfoList = (List)device.execShellCommand(String.format(Locale.ENGLISH, "netstat -tln | grep %d", ftpPort)).orElse(new ArrayList())).isEmpty()) {
            SandboxUtil.getSandboxPortMap(device.getName()).put(bundleName, ftpPort);
            return true;
        }
        return false;
    }

    public static boolean isSupportFtp(DeviceEntry device) {
        if (device.getDevice().getClient().getSerialNumber().contains("127.0.0.1")) {
            return false;
        }
        try {
            String result = device.getDevice().getClient().sendSyncShellCommand("ls -d /system/bin/bftpd", 3000);
            return !result.contains("No such file or directory");
        }
        catch (TimeoutException exception) {
            LOG.warn("Execute hdc shell ls -d /system/bin/bftpd timeout");
            return false;
        }
    }

    private static boolean shouldRestartFtp(int port, DeviceEntry device) {
        if (port == -1) {
            return false;
        }
        List result = device.execShellCommand(String.format(Locale.ENGLISH, "ftpget -p %d -P guest -u anonymous localhost -l /data/storage/el2/base", port)).orElse(new ArrayList());
        return result.size() <= 1;
    }

    public static boolean isUseNewHdcAndHdcd(Client client) {
        try {
            String hdcVersion = client.sendSyncCommand("version", 3000);
            String hdcdVersion = client.sendSyncShellCommand("param get const.hdc.version", 3000);
            LOG.info(String.format("hdcVersion: %s, hdcdVersion: %s", hdcVersion, hdcdVersion));
            if (hdcVersion == null || hdcdVersion == null) {
                return false;
            }
            LOG.info(String.format("hdcVersion:%s hdcdVersion:%s", hdcVersion, hdcdVersion));
            return SandboxUtil.compareHdcVersion(HDC_DEFAULT_VERSION, hdcVersion) >= 0 && SandboxUtil.compareHdcVersion(HDC_DEFAULT_VERSION, hdcdVersion) >= 0;
        }
        catch (TimeoutException exception) {
            LOG.warn("Hdc shell timeout");
            return false;
        }
    }

    public static boolean isHarmonyOsDevice(Client client) {
        int count;
        for (count = 0; count < 3; ++count) {
            try {
                String deviceMs = client.sendSyncShellCommand(UNAME_COMMAND, 3000);
                LOG.info(String.format("device message: %s", deviceMs));
                if (deviceMs == null || deviceMs.isEmpty() || deviceMs.equals("execute sendRemoteCommand exception")) continue;
                return deviceMs.contains(HONGMENG_KERNEL);
            }
            catch (TimeoutException exception) {
                LOG.warn("Hdc shell timeout");
                continue;
            }
        }
        LOG.info("try get deviceMs count: " + count);
        return false;
    }

    public static int compareHdcVersion(String source, String target) {
        try {
            String[] eSource = SandboxUtil.getHdcVersionElements(source);
            String[] eTarget = SandboxUtil.getHdcVersionElements(target);
            if (eSource.length == 4 && eTarget.length == 4) {
                return ComparisonChain.start().compare(Integer.parseInt(eTarget[0], 16), Integer.parseInt(eSource[0], 16)).compare(Integer.parseInt(eTarget[1], 16), Integer.parseInt(eSource[1], 16)).compare(Integer.parseInt(eTarget[2], 16), Integer.parseInt(eSource[2], 16)).compare((Comparable)((Object)eTarget[3]), (Comparable)((Object)eSource[3])).result();
            }
        }
        catch (NumberFormatException e) {
            LOG.warn("NumberFormatException:" + String.valueOf(e));
        }
        LOG.warn(String.format("compareHdcVersion error.source:%s,target:%s", source, target));
        return -2;
    }

    public static boolean isUseNewOhosDeviceEntry(Devices device) {
        Client client = device.getClient();
        if (device.getSoftwareVersion().startsWith(EMULATOR)) {
            try {
                String result = client.sendSyncShellCommand(EMULATOR_CHECK_SANDBOX_COMMAND, 3000);
                return StringUtils.equals((CharSequence)result, (CharSequence)"true");
            }
            catch (TimeoutException e) {
                LOG.warn("check emulator timeout.");
            }
        }
        return SandboxUtil.isUseNewHdcAndHdcd(client) && SandboxUtil.isHarmonyOsDevice(client);
    }

    public static boolean isNotSupportQuery(String queryResult) {
        return queryResult.contains(ERROR_OPTION);
    }

    private static String[] getHdcVersionElements(@NotNull String version) {
        int lastCharIndex;
        if (version == null) {
            SandboxUtil.$$$reportNull$$$0(0);
        }
        if ((lastCharIndex = version.length() - 1) < 0 || HDC_VERSION_PREFIX.length() >= lastCharIndex) {
            return new String[0];
        }
        String[] elements = version.substring(HDC_VERSION_PREFIX.length(), lastCharIndex).split("\\.");
        int eLength = elements.length;
        String[] result = Arrays.copyOf(elements, eLength + 1);
        result[eLength] = version.substring(lastCharIndex);
        return result;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "version", "com/huawei/deveco/debugger/explorer/hdcimpl/SandboxUtil", "getHdcVersionElements"));
    }
}

