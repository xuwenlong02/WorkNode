/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl
 *  com.huawei.deveco.debugger.ohos.DebugMessageBundle
 *  com.huawei.deveco.debugger.ohos.util.DebuggerUtil
 *  com.huawei.deveco.hdclib.ohos.client.CallBackReceiver
 *  com.huawei.deveco.hdclib.ohos.client.CanCancelReceiver
 *  com.huawei.deveco.hdclib.ohos.client.Client
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.huawei.deveco.hdclib.ohos.utils.HdcUtil
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationAction
 *  com.intellij.notification.NotificationType
 *  com.intellij.notification.Notifications$Bus
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

import com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl;
import com.huawei.deveco.debugger.explorer.DeviceFileExplorerToolWindowFactory;
import com.huawei.deveco.debugger.explorer.TraceHelp;
import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.CommandBuilder;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.SandboxDirectoryEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.SandboxUtil;
import com.huawei.deveco.debugger.explorer.ui.MediaToolFilesUtil;
import com.huawei.deveco.debugger.explorer.ui.VirtualFileNodeBuilder;
import com.huawei.deveco.debugger.ohos.DebugMessageBundle;
import com.huawei.deveco.debugger.ohos.util.DebuggerUtil;
import com.huawei.deveco.hdclib.ohos.client.CallBackReceiver;
import com.huawei.deveco.hdclib.ohos.client.CanCancelReceiver;
import com.huawei.deveco.hdclib.ohos.client.Client;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.utils.HdcUtil;
import com.intellij.ide.BrowserUtil;
import com.intellij.notification.Notification;
import com.intellij.notification.NotificationAction;
import com.intellij.notification.NotificationType;
import com.intellij.notification.Notifications;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeoutException;
import java.util.stream.Collectors;
import javax.swing.Icon;
import javax.swing.SwingUtilities;
import org.jetbrains.annotations.NotNull;

public class OhosDeviceEntry
implements DeviceEntry {
    protected static final int TIME_OUT = 3000;
    private static final Logger LOG = Logger.getInstance(OhosDeviceEntry.class);
    private static final String COMMAND_BM_DUMP = "bm dump -a";
    private static final char TAP_CHAR = '\t';
    private static final char LF_CHAR = '\n';
    private static final int DATA_INDEX = 1;
    private static final int STORAGE_INDEX = 2;
    private static final int EL1_INDEX = 3;
    private static final int BASE_INDEX = 4;
    private static final String MEDIATOOL_HELP_COMMAND = "mediatool -h";
    private static final String MEDIATOOL_HELP_RESULT = "execute ls -l in system media directory";
    private static boolean isShowHelpInfo = false;
    private static final String API22 = "22";
    protected final Client client;
    protected CanCancelReceiver receiver = null;
    protected ExecState uploadExecState = ExecState.NOT_EXEC;
    protected ExecState downloadExecState = ExecState.NOT_EXEC;
    protected ExecState newExecState = ExecState.NOT_EXEC;
    protected ExecState deleteExecState = ExecState.NOT_EXEC;
    protected Boolean isUseNewHdcAndHdcd = false;
    protected Project project;
    private final Devices device;
    private final CommandBuilder commandBuilder = new CommandBuilder();
    private boolean isSandboxView = false;
    private int lastUsedPort = 9021;
    private boolean canUseMediaTool = false;
    private boolean isUseMntPhoto;
    private Icon icon;
    private boolean isHarmonyDevice;
    private String name;

    public OhosDeviceEntry(Devices device) {
        this.device = device;
        this.client = device.getClient();
        String apiVersion = device.getApiVersion();
        this.isUseMntPhoto = HdcUtil.compareApiVersion((String)apiVersion, (String)API22) >= 0;
        this.checkMediaTool();
        this.isHarmonyDevice = device.isHarmonyDevice();
        this.name = device.getName();
    }

    public boolean isUseMntPhoto() {
        return this.isUseMntPhoto;
    }

    private void checkMediaTool() {
        try {
            String result = this.device.getClient().sendSyncShellCommand(MEDIATOOL_HELP_COMMAND, 3000);
            this.canUseMediaTool = result.contains(MEDIATOOL_HELP_RESULT);
        }
        catch (TimeoutException e) {
            LOG.warn("check mediaTool timed out.", (Throwable)e);
        }
    }

    public boolean isCanUseMediaTool() {
        return this.canUseMediaTool;
    }

    @Override
    public List<FileEntry> getFileList(FileEntry entry) {
        if (entry == null) {
            return List.of();
        }
        String path = entry.getPath();
        int port = -1;
        if (this.isSandboxView) {
            String[] paths = path.split("/");
            int deep = paths.length;
            String bundleName = paths[0];
            if (deep <= 4) {
                return this.getSandboxDirectory(path, bundleName, deep);
            }
            if (!this.isUseNewHdcAndHdcd.booleanValue()) {
                port = SandboxUtil.getFtpPort(bundleName, (DeviceEntry)this);
            }
        }
        Optional realChildren = entry.isVirtual() && !entry.isVirtualLeaf() ? Optional.empty() : this.execShellCommand(this.searchFileCommand(path, port));
        List<FileEntry> virtualChildren = VirtualFileNodeBuilder.getVirtualChildren(path, this);
        if ((realChildren.isEmpty() || ((List)realChildren.get()).isEmpty()) && virtualChildren.isEmpty()) {
            return List.of();
        }
        if (realChildren.isEmpty() || ((List)realChildren.get()).isEmpty()) {
            return virtualChildren;
        }
        boolean isDifferentFormat = (this.isUseNewHdcAndHdcd == false || !this.isSandboxView) && this.isSandboxView;
        List<FileEntry> fileEntryList = Util.getFileEntryList((List)realChildren.get(), path, virtualChildren, isDifferentFormat);
        for (FileEntry fileEntry : fileEntryList) {
            if (!fileEntry.getPath().equals("/storage/media/100/local/files/Photo") || !this.isUseMntPhoto) continue;
            fileEntry.setUseHyperLink(true);
        }
        return fileEntryList;
    }

    protected String searchFileCommand(@NotNull String path, int port) {
        if (path == null) {
            OhosDeviceEntry.$$$reportNull$$$0(0);
        }
        return this.commandBuilder.searchFile(SandboxUtil.getSandboxPath(path, this.isSandboxView), port);
    }

    private List<FileEntry> getSandboxDirectory(String path, String bundleName, int deep) {
        if ("".equals(path)) {
            return SandboxDirectoryEntry.getSandboxEntryList(this.getDisplayedBundles(), "");
        }
        if (deep == 1) {
            if (this.isUseNewHdcAndHdcd.booleanValue() || SandboxUtil.startFtpServer(bundleName, this)) {
                this.checkAppStatus(bundleName);
                return SandboxDirectoryEntry.getSandboxEntryList(List.of("data"), path);
            }
            return List.of();
        }
        if (deep == 2) {
            return SandboxDirectoryEntry.getSandboxEntryList(List.of("storage"), path);
        }
        if (deep == 3) {
            return SandboxDirectoryEntry.getSandboxEntryList(List.of("el1", "el2"), path);
        }
        if (deep == 4) {
            if (path.endsWith("/data/storage/el2")) {
                return SandboxDirectoryEntry.getSandboxEntryList(List.of("base", "cloud", "database"), path);
            }
            return SandboxDirectoryEntry.getSandboxEntryList(List.of("base", "bundle", "database"), path);
        }
        return List.of();
    }

    @Override
    public Optional<List<String>> delete(String path, boolean isFile) {
        TraceHelp.traceDeleteFile(this.project, System.currentTimeMillis(), path);
        Optional<List<String>> optionResult = this.execShellCommand(this.commandBuilder.delete(SandboxUtil.getSandboxPath(path, this.isSandboxView), isFile, SandboxUtil.getFtpPort(path, (DeviceEntry)this)));
        this.deleteExecState = optionResult.isEmpty() ? ExecState.EXEC_FAILED : ExecState.EXEC_SUCCESS;
        return optionResult;
    }

    @Override
    public List<String> deleteOneFileInMulti(String path, boolean isFile) {
        String result;
        TraceHelp.traceDeleteFile(this.project, System.currentTimeMillis(), path);
        String command = this.commandBuilder.delete(SandboxUtil.getSandboxPath(path, this.isSandboxView), isFile, SandboxUtil.getFtpPort(path, (DeviceEntry)this));
        try {
            result = this.client.sendSyncShellCommand(command, 3000);
        }
        catch (TimeoutException e) {
            LOG.warn("delete file timeout.");
            return List.of(String.format(Locale.ROOT, "rm: %s: Timeout", path));
        }
        return this.standardizeResult(result);
    }

    @Override
    public Optional<List<String>> exeCommand(String command) {
        if (!this.device.isOnline()) {
            return Optional.empty();
        }
        String tempResult = "";
        try {
            tempResult = this.client.sendSyncCommand(command, 3000);
        }
        catch (TimeoutException exception) {
            DebuggerUtil.notify((String)String.format(Locale.ENGLISH, "Hdc %s timeout", command), null, (NotificationType)NotificationType.WARNING);
        }
        ArrayList<String> result = new ArrayList<String>(this.standardizeResult(tempResult));
        return this.checkInfo(result, command, this.commandBuilder) ? Optional.of(result) : Optional.empty();
    }

    protected CallBackReceiver getCallbackReceiver(final List<String> result, final CountDownLatch countDownLatch) {
        this.receiver = new CanCancelReceiver(){
            boolean isCancelled = false;

            public void cancel() {
                this.isCancelled = true;
                countDownLatch.countDown();
            }

            public boolean isCancelled() {
                return this.isCancelled;
            }

            public void processData(String tempResult) {
                result.addAll(OhosDeviceEntry.this.standardizeResult(tempResult));
            }

            public void flush() {
                countDownLatch.countDown();
            }

            public void onThrowable(Exception exception) {
                if (exception instanceof TimeoutException) {
                    DebuggerUtil.notify((String)"File send/recv timeout", null, (NotificationType)NotificationType.WARNING);
                }
                countDownLatch.countDown();
            }
        };
        return this.receiver;
    }

    protected List<String> standardizeResult(String result) {
        return List.of(result.split("\n"));
    }

    @Override
    public Optional<List<String>> execShellCommand(String command) {
        return this.execShellCommand(command, false);
    }

    private Optional<List<String>> execShellCommand(String command, boolean isFileOption) {
        if (!this.device.isOnline()) {
            return Optional.empty();
        }
        int timeout = 3000;
        if (isFileOption) {
            timeout = 600000;
        }
        String tempResult = "";
        try {
            tempResult = this.client.sendSyncShellCommand(command, timeout);
        }
        catch (TimeoutException exception) {
            DebuggerUtil.notify((String)String.format(Locale.ENGLISH, "Hdc shell %s timeout", command), null, (NotificationType)NotificationType.WARNING);
        }
        ArrayList<String> result = new ArrayList<String>(this.standardizeResult(tempResult));
        return this.checkInfo(result, command, this.commandBuilder) ? Optional.of(result) : Optional.empty();
    }

    @Override
    public Optional<List<String>> newDirectory(String path, String directoryName) {
        TraceHelp.traceNewFile(this.project, System.currentTimeMillis(), path);
        Optional<List<String>> optionResult = this.execShellCommand(this.commandBuilder.newDirectory(SandboxUtil.getSandboxPath(path, this.isSandboxView), directoryName, SandboxUtil.getFtpPort(path, (DeviceEntry)this)));
        this.newExecState = optionResult.isEmpty() ? ExecState.EXEC_FAILED : ExecState.EXEC_SUCCESS;
        return optionResult;
    }

    @Override
    public Optional<List<String>> newFile(String path, String fileName) {
        Optional<List<String>> optionResult;
        TraceHelp.traceNewFile(this.project, System.currentTimeMillis(), path);
        if (this.isSandboxView) {
            int port = SandboxUtil.getFtpPort(path, (DeviceEntry)this);
            String tempName = String.valueOf(System.currentTimeMillis());
            String localPath = String.join((CharSequence)"/", "/data/local/tmp", tempName);
            String remotePath = String.join((CharSequence)"/", SandboxUtil.getSandboxPath(path, true), fileName);
            optionResult = this.execShellCommand(this.commandBuilder.newFile("/data/local/tmp", tempName));
            if (optionResult.isPresent()) {
                optionResult = this.execShellCommand(this.commandBuilder.sendFile(localPath, remotePath, port), true);
                this.delete(localPath, false);
            }
        } else {
            optionResult = this.execShellCommand(this.commandBuilder.newFile(path, fileName));
        }
        this.newExecState = optionResult.isEmpty() ? ExecState.EXEC_FAILED : ExecState.EXEC_SUCCESS;
        return optionResult;
    }

    @Override
    public List<String> recvFile(String remotePath, String localPath) {
        List<String> result = this.saveFile(remotePath, localPath, this.isSandboxView);
        result = this.checkInfo(result, "", this.commandBuilder) ? result : List.of();
        this.downloadExecState = result.isEmpty() ? ExecState.EXEC_FAILED : ExecState.EXEC_SUCCESS;
        return result;
    }

    @Override
    public Optional<String> recvOneFileInMulti(String remotePath, String localPath, boolean isFromSandView) {
        List<String> result = this.saveFile(remotePath, localPath, isFromSandView);
        StringBuilder builder = new StringBuilder();
        for (String s : result) {
            builder.append(s).append("\n");
        }
        return Optional.of(builder.toString().trim());
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    protected List<String> saveFile(String remotePath, String localPath, boolean isFromSandView) {
        TraceHelp.traceDownloadFile(this.project, System.currentTimeMillis(), localPath);
        String remote = remotePath;
        String local = localPath;
        String tempName = String.valueOf(System.currentTimeMillis());
        String tmpPath = String.join((CharSequence)"/", "/data/local/tmp", tempName);
        if (isFromSandView) {
            int port = SandboxUtil.getFtpPort(remotePath, (DeviceEntry)this);
            remote = SandboxUtil.getSandboxPath(remotePath, true);
            Optional<List<String>> optionResult = this.execShellCommand(this.commandBuilder.recvFile(remote, tmpPath, port), true);
            if (optionResult.isEmpty()) {
                return List.of();
            }
            local = String.join((CharSequence)"/", localPath, SandboxUtil.getSandboxFileName(remote));
            remote = tmpPath;
        }
        local = String.format(Locale.ENGLISH, "\"%s\"", local);
        remote = String.format(Locale.ENGLISH, "\"%s\"", remote);
        CountDownLatch countDown = new CountDownLatch(1);
        ArrayList<String> result = new ArrayList<String>();
        this.client.recvFile(remote, local, 600000, this.getCallbackReceiver(result, countDown));
        try {
            countDown.await();
        }
        catch (InterruptedException exception) {
            LOG.warn("receive file interrupted");
            List<String> list = List.of();
            return list;
        }
        finally {
            this.receiver = null;
        }
        if (isFromSandView) {
            this.delete(tmpPath, false);
        }
        return result;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @Override
    public Optional<List<String>> sendFile(String localPath, String remotePath) {
        Optional<Object> optionResult;
        String tempName;
        TraceHelp.traceUploadFile(this.project, System.currentTimeMillis(), localPath);
        File file = new File(localPath);
        if (!file.exists()) {
            return Optional.empty();
        }
        CountDownLatch countDown = new CountDownLatch(1);
        ArrayList<String> result = new ArrayList<String>();
        String local = String.format(Locale.ENGLISH, "\"%s\"", localPath);
        String tmpPath = String.format(Locale.ENGLISH, "\"%s\"", remotePath);
        if (this.isSandboxView) {
            tempName = String.valueOf(System.currentTimeMillis());
            tmpPath = String.join((CharSequence)"/", "/data/local/tmp", tempName);
        }
        this.client.sendFile(local, tmpPath, 600000, this.getCallbackReceiver(result, countDown));
        try {
            countDown.await();
        }
        catch (InterruptedException exception) {
            LOG.warn("send file interrupted");
            Optional<List<String>> optional = Optional.empty();
            return optional;
        }
        finally {
            this.receiver = null;
        }
        Optional<Object> optional = optionResult = this.checkInfo(result, "", this.commandBuilder) ? Optional.of(result) : Optional.empty();
        if (this.isSandboxView) {
            int port = SandboxUtil.getFtpPort(remotePath, (DeviceEntry)this);
            tempName = file.getName();
            String remote = String.join((CharSequence)"/", SandboxUtil.getSandboxPath(remotePath, this.isSandboxView), tempName);
            optionResult = this.execShellCommand(this.commandBuilder.sendFile(tmpPath, remote, port), true);
            if (optionResult.isPresent()) {
                this.delete(tmpPath, false);
            }
        }
        this.uploadExecState = optionResult.isEmpty() ? ExecState.EXEC_FAILED : ExecState.EXEC_SUCCESS;
        return optionResult;
    }

    @Override
    public boolean isSandboxView() {
        return this.isSandboxView;
    }

    @Override
    public void setIsSandboxView(boolean isSandboxView) {
        this.isSandboxView = isSandboxView;
    }

    @Override
    public List<String> getAllBundleNameList() {
        return this.getBundleNameListByCommand(COMMAND_BM_DUMP);
    }

    public List<String> getAllDebugBundleNameList() {
        return this.getBundleNameListByCommand("bm dump -g");
    }

    public List<String> getBundleNameListByCommand(String command) {
        List bundleNameList = this.execShellCommand(command).orElse(new ArrayList());
        if (SandboxUtil.isNotSupportQuery(bundleNameList.toString())) {
            return bundleNameList;
        }
        if (bundleNameList.size() <= 1) {
            return new ArrayList<String>();
        }
        bundleNameList.remove(0);
        bundleNameList.replaceAll(s -> s.substring(1));
        return bundleNameList;
    }

    @Override
    public boolean cancelOperation() {
        if (this.receiver != null) {
            this.receiver.cancel();
            this.receiver = null;
        }
        return true;
    }

    @Override
    public boolean shouldShowHelpInfo(String errorInfo, List<String> resultList, String command) {
        if (isShowHelpInfo) {
            return false;
        }
        if (MediaToolFilesUtil.isLsPhotoCommand(command)) {
            return false;
        }
        Set<String> virtualPaths = VirtualFileNodeBuilder.getAllVirtualPaths();
        boolean isVirtualPath = command.trim().endsWith("ls -l -A");
        if (!isVirtualPath) {
            String[] infoList = command.replace("'", "").split(" ");
            for (String path : virtualPaths) {
                if (!Arrays.asList(infoList).contains(path)) continue;
                isVirtualPath = true;
                break;
            }
        }
        if (errorInfo.contains("[Fail][E003001] Invalid bundle name:") || errorInfo.contains("Permission denied") && (!command.startsWith("ls -l") || !isVirtualPath && resultList.size() == 1)) {
            Notification notification = new Notification(DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID, DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID, errorInfo, NotificationType.WARNING);
            NotificationAction notificationAction = NotificationAction.create((String)DebugMessageBundle.message((String)"LINK", (Object[])new Object[0]), (anActionEvent, notification1) -> BrowserUtil.browse((String)HelpUrlPathServiceImpl.getInstance().getDevelopUrl("file.explorer.help.url")));
            notification.addAction((AnAction)notificationAction);
            SwingUtilities.invokeLater(() -> Notifications.Bus.notify((Notification)notification, null));
            isShowHelpInfo = true;
            return true;
        }
        return false;
    }

    @Override
    public String getName() {
        return this.name;
    }

    @Override
    public String getId() {
        return this.device.getSerialNumber();
    }

    public String toString() {
        return this.device.getSerialNumber();
    }

    @Override
    public boolean isOnline() {
        return this.device.isOnline();
    }

    @Override
    public CommandBuilder getCommandBuilder() {
        return this.commandBuilder;
    }

    @Override
    public List<String> getClientList() {
        List<String> bundleList = new ArrayList<String>();
        try {
            String[] processLines = this.device.getClient().sendSyncShellCommand(COMMAND_BM_DUMP, 3000).replace(String.valueOf('\t'), "").split(String.valueOf('\n'));
            bundleList = Arrays.stream(processLines).filter(o -> !o.contains(":")).collect(Collectors.toList());
        }
        catch (TimeoutException e) {
            LOG.info("HdcLib fetch bundle list timeout");
        }
        return bundleList;
    }

    @Override
    public int getLastUsedPort() {
        return this.lastUsedPort;
    }

    @Override
    public void setLastUsedPort(int lastUsedPort) {
        this.lastUsedPort = lastUsedPort;
    }

    @Override
    @NotNull
    public Devices getDevice() {
        Devices devices = this.device;
        if (devices == null) {
            OhosDeviceEntry.$$$reportNull$$$0(1);
        }
        return devices;
    }

    @Override
    public Icon getIcon() {
        return this.icon;
    }

    public void setIcon(Icon icon) {
        this.icon = icon;
    }

    @Override
    public boolean isHarmonyDevice() {
        return this.isHarmonyDevice;
    }

    @Override
    public void setName(String name) {
        this.name = name;
    }

    public ExecState getUploadExecState() {
        return this.uploadExecState;
    }

    public void resetUploadExecState() {
        this.uploadExecState = ExecState.NOT_EXEC;
    }

    public ExecState getDownloadExecState() {
        return this.downloadExecState;
    }

    public void resetDownloadExecState() {
        this.downloadExecState = ExecState.NOT_EXEC;
    }

    public ExecState getNewExecState() {
        return this.newExecState;
    }

    public void resetNewExecState() {
        this.newExecState = ExecState.NOT_EXEC;
    }

    public ExecState getDeleteExecState() {
        return this.deleteExecState;
    }

    public void resetDeleteExecState() {
        this.deleteExecState = ExecState.NOT_EXEC;
    }

    protected void checkAppStatus(String bundleName) {
    }

    private List<String> getDisplayedBundles() {
        List<String> debugBundles;
        if (this.isUseNewHdcAndHdcd.booleanValue() && !SandboxUtil.isNotSupportQuery((debugBundles = this.getAllDebugBundleNameList()).toString())) {
            return debugBundles;
        }
        return this.getAllBundleNameList();
    }

    @Override
    public Project getProject() {
        return this.project;
    }

    @Override
    public void setProject(Project project) {
        this.project = project;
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
                objectArray3[0] = "com/huawei/deveco/debugger/explorer/hdcimpl/OhosDeviceEntry";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/deveco/debugger/explorer/hdcimpl/OhosDeviceEntry";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "getDevice";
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

    public static enum ExecState {
        NOT_EXEC,
        EXEC_SUCCESS,
        EXEC_FAILED;

    }
}

