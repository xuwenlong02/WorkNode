/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.intellij.openapi.diagnostic.Logger
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.debugger.explorer.TraceHelp;
import com.huawei.deveco.debugger.explorer.hdcimpl.OhosDeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.SandboxUtil;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.intellij.openapi.diagnostic.Logger;
import java.io.File;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeoutException;
import org.jetbrains.annotations.NotNull;

public class NewOhosDeviceEntry
extends OhosDeviceEntry {
    private static final Logger LOG = Logger.getInstance(NewOhosDeviceEntry.class);

    public NewOhosDeviceEntry(Devices device) {
        super(device);
        this.isUseNewHdcAndHdcd = true;
    }

    @Override
    protected String searchFileCommand(@NotNull String path, int port) {
        if (path == null) {
            NewOhosDeviceEntry.$$$reportNull$$$0(0);
        }
        if (path.isEmpty()) {
            return "ls -l -A";
        }
        String commond = String.format(Locale.ENGLISH, "ls -l -A '%s'", path);
        if (this.isSandboxView()) {
            SandboxPathInfo pathInfo = new SandboxPathInfo(path);
            commond = String.format("-b %s ls -l -A '%s'", pathInfo.getBundleName(), pathInfo.getRelativePath());
        }
        return commond;
    }

    @Override
    public Optional<List<String>> delete(String path, boolean isFile) {
        Optional<List<String>> optionResult;
        TraceHelp.traceDeleteFile(this.getProject(), System.currentTimeMillis(), path);
        String deleteCommand = String.format(Locale.ENGLISH, "rm -r '%s'", path);
        if (this.isSandboxView()) {
            SandboxPathInfo pathInfo = new SandboxPathInfo(path);
            deleteCommand = String.format(Locale.ENGLISH, "-b %s rm -r '%s'", pathInfo.getBundleName(), pathInfo.getRelativePath());
        }
        this.deleteExecState = (optionResult = this.execShellCommand(deleteCommand)).isEmpty() ? OhosDeviceEntry.ExecState.EXEC_FAILED : OhosDeviceEntry.ExecState.EXEC_SUCCESS;
        return optionResult;
    }

    @Override
    public List<String> deleteOneFileInMulti(String path, boolean isFile) {
        String result;
        TraceHelp.traceDeleteFile(this.getProject(), System.currentTimeMillis(), path);
        String deleteCommand = String.format(Locale.ENGLISH, "rm -r '%s'", path);
        if (this.isSandboxView()) {
            SandboxPathInfo pathInfo = new SandboxPathInfo(path);
            deleteCommand = String.format(Locale.ENGLISH, "-b %s rm -r '%s'", pathInfo.getBundleName(), pathInfo.getRelativePath());
        }
        try {
            result = this.client.sendSyncShellCommand(deleteCommand, 3000);
        }
        catch (TimeoutException e) {
            LOG.warn("delete file timeout.");
            return List.of(String.format(Locale.ROOT, "rm: %s: Timeout", path));
        }
        if (result == null || result.isEmpty()) {
            return List.of();
        }
        return this.standardizeResult(result);
    }

    @Override
    public Optional<List<String>> newDirectory(String path, String directoryName) {
        Optional<List<String>> optionResult;
        TraceHelp.traceNewFile(this.getProject(), System.currentTimeMillis(), path);
        String newDirectoryCommand = String.format(Locale.ENGLISH, "mkdir -p '%s/%s'", path, directoryName);
        if (this.isSandboxView()) {
            SandboxPathInfo pathInfo = new SandboxPathInfo(path);
            String dirRelativePath = String.join((CharSequence)"/", pathInfo.getRelativePath(), directoryName);
            newDirectoryCommand = String.format(Locale.ENGLISH, "-b %s mkdir -p '%s'", pathInfo.getBundleName(), dirRelativePath);
        }
        this.newExecState = (optionResult = this.execShellCommand(newDirectoryCommand)).isEmpty() ? OhosDeviceEntry.ExecState.EXEC_FAILED : OhosDeviceEntry.ExecState.EXEC_SUCCESS;
        return optionResult;
    }

    @Override
    public Optional<List<String>> newFile(String path, String fileName) {
        Optional<List<String>> optionResult;
        TraceHelp.traceNewFile(this.getProject(), System.currentTimeMillis(), path);
        String newFileCommand = String.format(Locale.ENGLISH, "touch '%s/%s'", path, fileName);
        if (this.isSandboxView()) {
            SandboxPathInfo pathInfo = new SandboxPathInfo(path);
            String fileRelativePath = String.join((CharSequence)"/", pathInfo.getRelativePath(), fileName);
            newFileCommand = String.format(Locale.ENGLISH, "-b %s touch '%s'", pathInfo.getBundleName(), fileRelativePath);
        }
        this.newExecState = (optionResult = this.execShellCommand(newFileCommand)).isEmpty() ? OhosDeviceEntry.ExecState.EXEC_FAILED : OhosDeviceEntry.ExecState.EXEC_SUCCESS;
        return optionResult;
    }

    @Override
    public List<String> recvFile(String remotePath, String localPath) {
        boolean isFromSandboxView = this.isSandboxView();
        List<String> result = this.saveFile(remotePath, localPath, isFromSandboxView);
        Optional<List<String>> optionResult = this.getCheckOptionResult(result);
        this.downloadExecState = optionResult.isEmpty() ? OhosDeviceEntry.ExecState.EXEC_FAILED : OhosDeviceEntry.ExecState.EXEC_SUCCESS;
        return optionResult.orElseGet(List::of);
    }

    @Override
    protected List<String> saveFile(String remotePath, String localPath, boolean isFromSandView) {
        TraceHelp.traceDownloadFile(this.getProject(), System.currentTimeMillis(), localPath);
        String remote = String.format(Locale.ENGLISH, "\"%s\"", remotePath);
        String local = String.format(Locale.ENGLISH, "\"%s\"", localPath);
        if (isFromSandView) {
            SandboxPathInfo pathInfo = new SandboxPathInfo(remotePath);
            remote = String.format(Locale.ENGLISH, "-b %s \"%s\"", pathInfo.getBundleName(), pathInfo.getRelativePath());
        }
        ArrayList<String> result = new ArrayList<String>();
        CountDownLatch countDown = new CountDownLatch(1);
        this.client.recvFile(remote, local, 600000, this.getCallbackReceiver(result, countDown));
        if (!this.taskCompleted(countDown)) {
            return List.of();
        }
        return result;
    }

    @Override
    public Optional<List<String>> sendFile(String localPath, String remotePath) {
        TraceHelp.traceUploadFile(this.getProject(), System.currentTimeMillis(), localPath);
        File file = new File(localPath);
        if (!file.exists()) {
            return Optional.empty();
        }
        String local = String.format(Locale.ENGLISH, "\"%s\"", localPath);
        String remote = String.format(Locale.ENGLISH, "\"%s\"", remotePath);
        if (this.isSandboxView()) {
            SandboxPathInfo pathInfo = new SandboxPathInfo(remotePath);
            local = String.format(Locale.ENGLISH, "-b %s %s", pathInfo.getBundleName(), local);
            remote = String.format(Locale.ENGLISH, "\"%s\"", pathInfo.getRelativePath());
        }
        ArrayList<String> result = new ArrayList<String>();
        CountDownLatch countDown = new CountDownLatch(1);
        this.client.sendFile(local, remote, 600000, this.getCallbackReceiver(result, countDown));
        if (!this.taskCompleted(countDown)) {
            return Optional.empty();
        }
        Optional<List<String>> optionResult = this.getCheckOptionResult(result);
        this.uploadExecState = optionResult.isEmpty() ? OhosDeviceEntry.ExecState.EXEC_FAILED : OhosDeviceEntry.ExecState.EXEC_SUCCESS;
        return optionResult;
    }

    private boolean taskCompleted(CountDownLatch countDown) {
        try {
            countDown.await();
            boolean bl = true;
            return bl;
        }
        catch (InterruptedException exception) {
            LOG.warn("task interrupted:" + String.valueOf(exception));
        }
        finally {
            this.receiver = null;
        }
        return false;
    }

    private Optional<List<String>> getCheckOptionResult(List<String> result) {
        boolean isCheckSucceed = this.checkInfo(result, "", null);
        return isCheckSucceed ? Optional.of(result) : Optional.empty();
    }

    @Override
    protected void checkAppStatus(String bundleName) {
        try {
            String command = String.format("-b %s ls ./data/storage/el2/base", bundleName);
            String result = this.client.sendSyncShellCommand(command, 500);
            String errorMessage = String.format("[Fail][E003001] The specified bundle name \"%s\" is not a debug application or the debug application path does not exist", bundleName);
            if (errorMessage.equals(result)) {
                String dumpJson = this.getDevice().getClient().getDumpJson(bundleName, 500);
                JSONObject dumpObject = JSON.parseObject((String)dumpJson);
                String abilityName = SandboxUtil.getMainAbilityName(dumpObject);
                this.execShellCommand(String.format("aa start -a %s -b %s", abilityName, bundleName));
            }
        }
        catch (TimeoutException e) {
            LOG.warn("exec shell command timeout");
        }
    }

    @NotNull
    private String excludeSpaces(String str) {
        String string = str.replace(" ", "' '");
        if (string == null) {
            NewOhosDeviceEntry.$$$reportNull$$$0(1);
        }
        return string;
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
                objectArray3[0] = "path";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/deveco/debugger/explorer/hdcimpl/NewOhosDeviceEntry";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/deveco/debugger/explorer/hdcimpl/NewOhosDeviceEntry";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "excludeSpaces";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "searchFileCommand";
                break;
            }
            case 1: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 1 -> new IllegalStateException(string);
        };
    }

    private static class SandboxPathInfo {
        private final String bundleName;
        private final String relativePath;

        SandboxPathInfo(@NotNull String path) {
            if (path == null) {
                SandboxPathInfo.$$$reportNull$$$0(0);
            }
            String[] paths = path.split("/");
            this.bundleName = paths[0];
            int len = paths[0].length();
            if (len > path.length()) {
                this.relativePath = "";
                return;
            }
            this.relativePath = path.equals(this.bundleName) ? String.format("../%s", this.bundleName) : String.format(".%s", path.substring(len));
        }

        public String getBundleName() {
            return this.bundleName;
        }

        public String getRelativePath() {
            return this.relativePath;
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "path", "com/huawei/deveco/debugger/explorer/hdcimpl/NewOhosDeviceEntry$SandboxPathInfo", "<init>"));
        }
    }
}

