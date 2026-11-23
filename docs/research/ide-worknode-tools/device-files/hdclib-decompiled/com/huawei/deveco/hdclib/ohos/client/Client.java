/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.hdclib.ohos.client;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.hdclib.ohos.client.CallBackReceiver;
import com.huawei.deveco.hdclib.ohos.client.CanCancelReceiver;
import com.huawei.deveco.hdclib.ohos.client.Command;
import com.huawei.deveco.hdclib.ohos.client.RemoteCommand;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.hdclib.ohos.utils.FormatUtil;
import com.intellij.openapi.diagnostic.Logger;
import java.security.InvalidParameterException;
import java.util.Locale;
import java.util.concurrent.TimeoutException;

public class Client {
    private static final String DEFAULT_PROP = "0";
    private static final int DEFAULT_TIMEOUT = 5000;
    private static final int PROP_TIMEOUT = 2000;
    private static final int CHECK_HILOG_TIMEOUT = 3000;
    private static final Logger LOG = Logger.getInstance(Client.class);
    private static final String GET_PARAMETER_ERROR = "Get parameter";
    private static final String DEVICE_NOT_FOUND = "Device not found or connected";
    private static final String EXEC_COMMAND_FAILED = "[Fail]";
    private static final String EXEC_COMMAND_EXCEPTION = "execute sendRemoteCommand exception";
    private static final String INVALID_ARGUMENT = "Invalid argument";
    private static final String SLASH = "/";
    private final RemoteCommand mRemoteCommand;
    private final String mSerialNumber;
    private final HarmonyDebugConnector mHdc;

    public Client(String serialNumber, HarmonyDebugConnector hdc) {
        if (Client.isUnValid(serialNumber) || hdc == null) {
            throw new InvalidParameterException("client value error");
        }
        this.mSerialNumber = serialNumber;
        this.mHdc = hdc;
        this.mRemoteCommand = new RemoteCommand(hdc, serialNumber);
    }

    public void reboot(String target) throws TimeoutException {
        this.mRemoteCommand.sendRemoteCommand("target boot " + target, 5000);
    }

    public void reboot() throws TimeoutException {
        this.mRemoteCommand.sendRemoteCommand("target boot", 5000);
    }

    public String getSerialNumber() {
        return this.mSerialNumber;
    }

    public HarmonyDebugConnector getHarmonyDebugConnector() {
        return this.mHdc;
    }

    public String installHap(String argv, String hapPath, int timeOut) throws TimeoutException {
        String command = "install " + argv + " " + hapPath;
        return this.mRemoteCommand.sendRemoteCommand(command, timeOut);
    }

    public String uninstallHap(String argv, String hapName, int timeOut) throws TimeoutException {
        String command = "uninstall " + argv + " " + hapName;
        return this.mRemoteCommand.sendRemoteCommand(command, timeOut);
    }

    public String startHap(String packageName, String className, String startFlag, int timeOut) throws TimeoutException {
        String startClass = "aa start -a " + className + " ";
        String startPackage = "-b " + packageName;
        Object flag = "";
        flag = startFlag.isEmpty() ? "\"" : " " + startFlag + "\"";
        String startCommand = "shell \"" + startClass + startPackage + (String)flag;
        return this.mRemoteCommand.sendRemoteCommand(startCommand, timeOut);
    }

    public String sendFile(String local, String devicePath, int timeOut, CallBackReceiver recv) {
        String command = "file send " + local + " " + devicePath;
        return this.mRemoteCommand.sendRemoteCommandWithTime(command, recv, timeOut);
    }

    public String recvFile(String devicePath, String local, int timeOut, CallBackReceiver recv) {
        if (this.isWindowOS() && this.illegalWindowFile(devicePath)) {
            return "Illegal file at Window";
        }
        String command = "file recv " + devicePath + " " + local;
        return this.mRemoteCommand.sendRemoteCommandWithTime(command, recv, timeOut);
    }

    public String getProp(String prop, String defaultProp) throws TimeoutException {
        String command = "shell param get " + prop;
        String temp = this.mRemoteCommand.sendRemoteCommand(command, 2000);
        if (Client.isUnValid(temp)) {
            return defaultProp;
        }
        return temp;
    }

    public String sendShellCommand(String shellCommand, int timeOut, CallBackReceiver recv) {
        if (shellCommand.isEmpty()) {
            return "empty command";
        }
        String command = "shell " + shellCommand;
        return this.mRemoteCommand.sendRemoteCommandWithTime(command, recv, timeOut);
    }

    public String sendSyncShellCommand(String shellCommand, int timeOut) throws TimeoutException {
        if (shellCommand.isEmpty()) {
            return "empty command";
        }
        String command = "shell " + shellCommand;
        return this.mRemoteCommand.sendRemoteCommand(command, timeOut);
    }

    public String sendSyncCommand(String command, int timeOut) throws TimeoutException {
        if (command.isEmpty()) {
            return "empty command";
        }
        return this.mRemoteCommand.sendRemoteCommand(command, timeOut);
    }

    public void sendCommandWithReceiver(String command, CanCancelReceiver receiver) {
        if (command.isEmpty()) {
            return;
        }
        this.mRemoteCommand.sendRemoteCommandWithReceiver(command, receiver);
    }

    public void sendShellCommandWithReceiver(String command, CanCancelReceiver receiver) {
        this.sendCommandWithReceiver(String.format(Locale.ENGLISH, "%s %s", "shell", command), receiver);
    }

    public String root() throws TimeoutException {
        if (DEFAULT_PROP.equals(this.getProp("const.debuggable", DEFAULT_PROP))) {
            LOG.info("This version can't root");
            return "root failed";
        }
        String temp = this.mRemoteCommand.sendRemoteCommand("smode", 5000);
        if (temp.isEmpty()) {
            return "root succeess";
        }
        return "root failed " + temp;
    }

    public String unroot() throws TimeoutException {
        String temp = this.mRemoteCommand.sendRemoteCommand("smode -r", 5000);
        if (temp.isEmpty()) {
            return "unroot succeess";
        }
        return "unroot failed " + temp;
    }

    public String remount() throws TimeoutException {
        if (DEFAULT_PROP.equals(this.getProp("const.debuggable", DEFAULT_PROP))) {
            LOG.info("Please root first");
            return "remount failed";
        }
        String temp = this.mRemoteCommand.sendRemoteCommand("target mount", 5000);
        if (temp.contains("Mount finish")) {
            return "remount success";
        }
        return "remount failed " + temp;
    }

    public String forwardPort(String localnode, String remotenode) throws TimeoutException {
        String command = "fport " + localnode + " " + remotenode;
        return this.mRemoteCommand.sendRemoteCommand(command, 5000);
    }

    public String getDumpJson(String bundleName, int timeOut) {
        String maskedBundleName = FormatUtil.maskPackageName(bundleName);
        String commandLog = String.format(Locale.ENGLISH, "bm dump -n %s", maskedBundleName);
        LOG.info(String.format(Locale.ENGLISH, "start to execute getDumpCommand: %s", commandLog));
        String command = String.format(Locale.ENGLISH, "bm dump -n %s", bundleName);
        try {
            String dumpRes = this.sendSyncShellCommand(command, timeOut);
            if (dumpRes.indexOf(123) > 0) {
                return dumpRes.substring(dumpRes.indexOf(123));
            }
            return "";
        }
        catch (TimeoutException timeoutException) {
            LOG.info("Result of bm dump doesn't get values.");
            return "";
        }
    }

    public boolean checkDebugModeByBundleName(String bundleName, int timeOut) {
        String dumpJson = this.getDumpJson(bundleName, timeOut);
        try {
            JSONObject dumpObject = JSON.parseObject((String)dumpJson);
            if (dumpObject != null && dumpObject.containsKey("applicationInfo")) {
                JSONObject applicationInfo = dumpObject.getJSONObject("applicationInfo");
                return applicationInfo.getBooleanValue("debug");
            }
            LOG.info("Result of get bm dump doesn't contain applicaitonInfo.");
        }
        catch (JSONException jsonException) {
            LOG.info("Result of JSONObject cannot transform to Json.");
        }
        return false;
    }

    public String getUidByBundleName(String bundleName, int timeOut) throws TimeoutException {
        String dumpJson = this.getDumpJson(bundleName, timeOut);
        String uid = "";
        try {
            JSONObject dumpObject = JSON.parseObject((String)dumpJson);
            if (dumpObject != null && dumpObject.containsKey("uid")) {
                uid = dumpObject.getString("uid");
            } else {
                LOG.info("Result of getUidCommand doesn't contain uid.");
            }
            return uid;
        }
        catch (JSONException jsonException) {
            LOG.info("Result of getUidCommand cannot transform to Json.");
            return uid;
        }
    }

    public void closeFreeze(String uid, String bundleName, int timeOut) throws TimeoutException {
        String command = String.format(Locale.ENGLISH, "\"hidumper -s 1910 -a 'ExemptApp %s %s'\"", uid, bundleName);
        String maskedBundleName = FormatUtil.maskPackageName(bundleName);
        String commandLog = String.format(Locale.ENGLISH, "\"hidumper -s 1910 -a 'ExemptApp %s %s'\"", uid, maskedBundleName);
        LOG.info(String.format(Locale.ENGLISH, "start to execute closeFreezeCommand: %s", commandLog));
        String result = this.sendSyncShellCommand(command, timeOut);
        if (result.contains("Suspend manager dump options:")) {
            LOG.info("Execute closeFreezeCommand Failed");
        }
    }

    public String getHilog(int timeOut, CallBackReceiver recv) {
        return this.mRemoteCommand.sendRemoteCommandWithTime("shell hilog", recv, timeOut);
    }

    public void startGetHiLog(CanCancelReceiver receiver, String command) {
        this.mRemoteCommand.sendRemoteCommandWithTime(command, receiver, 0);
    }

    public String checkHiLogCommand(String command, int timeout) throws TimeoutException {
        String firstLine = this.mRemoteCommand.getFirstLine(command, timeout);
        if (Client.isUnValid(firstLine)) {
            return "";
        }
        return firstLine;
    }

    public void stopGetHilog(CanCancelReceiver receiver) {
        if (!receiver.isCancelled()) {
            receiver.cancel();
        }
    }

    public void stopCallBack() {
        this.mRemoteCommand.stopSend();
    }

    public String dumpHiperf(int time, String path, CallBackReceiver recv, int timeOut) {
        String temp = "shell  hiperf record -a -d " + time + " -o " + path;
        return this.mRemoteCommand.sendRemoteCommandWithTime(temp, recv, timeOut);
    }

    public String bytrace(int time, String path, CallBackReceiver recv, int timeOut) {
        String te = "shell  bytrace -b 4096 -t " + time + " -z -o " + path;
        return this.mRemoteCommand.sendRemoteCommandWithTime(te, recv, timeOut);
    }

    public void sendGC() {
        LOG.info("SendGC is not support");
    }

    public void getPropfiler() {
        LOG.info("GetPropfiler is not support");
    }

    public void getScreenshot() {
        LOG.info("GetScreenshot is not support");
    }

    public void killHap(String packageName) {
        LOG.info("killHap is not support");
    }

    private boolean illegalWindowFile(String file) {
        int filetype;
        int length = file.split(SLASH).length;
        Locale englishLocale = Locale.ENGLISH;
        String temp = file.split(SLASH)[length - 1].toUpperCase(englishLocale);
        for (filetype = 0; filetype < Command.ILLEGAL_01.length; ++filetype) {
            if (!temp.equals(Command.ILLEGAL_01[filetype]) && !temp.startsWith(Command.ILLEGAL_01[filetype] + ".")) continue;
            return true;
        }
        for (filetype = 0; filetype < Command.ILLEGAL_02.length; ++filetype) {
            for (int fileCount = 0; fileCount <= 9; ++fileCount) {
                if (!temp.equals(Command.ILLEGAL_02[filetype] + fileCount) && !temp.startsWith(Command.ILLEGAL_02[filetype] + fileCount + ".")) continue;
                return true;
            }
        }
        return false;
    }

    private boolean isWindowOS() {
        return System.getProperties().getProperty("os.name").contains("Windows");
    }

    private static boolean isUnValid(String parameter) {
        if (parameter == null) {
            return true;
        }
        if (parameter.contains(GET_PARAMETER_ERROR) || parameter.contains(DEVICE_NOT_FOUND) || parameter.contains(EXEC_COMMAND_FAILED) || parameter.equals(EXEC_COMMAND_EXCEPTION)) {
            return true;
        }
        return parameter.trim().isEmpty();
    }

    public void setConnectType(String connectType) {
        this.mRemoteCommand.setConnectType(connectType);
    }
}

