/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

import com.huawei.deveco.debugger.explorer.CommonConstants;
import com.huawei.deveco.debugger.explorer.DeviceFileExplorerToolWindowFactory;
import com.huawei.deveco.debugger.explorer.hdcimpl.CommandBuilder;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import java.util.List;
import java.util.Optional;
import javax.swing.Icon;
import org.jetbrains.annotations.NotNull;

public interface DeviceEntry {
    public List<FileEntry> getFileList(FileEntry var1);

    public Optional<List<String>> delete(String var1, boolean var2);

    public List<String> deleteOneFileInMulti(String var1, boolean var2);

    public Optional<List<String>> exeCommand(String var1);

    public Optional<List<String>> execShellCommand(String var1);

    public Optional<List<String>> newDirectory(String var1, String var2);

    public Optional<List<String>> newFile(String var1, String var2);

    public List<String> recvFile(String var1, String var2);

    public Optional<String> recvOneFileInMulti(String var1, String var2, boolean var3);

    public Optional<List<String>> sendFile(String var1, String var2);

    public boolean cancelOperation();

    public boolean shouldShowHelpInfo(String var1, List<String> var2, String var3);

    default public boolean checkInfo(List<String> result, String command, CommandBuilder commandBuilder) {
        String errorInfo;
        String deleteErrorInfo = "";
        if (result.size() > 1 || command.startsWith("rm -r")) {
            Optional<String> optional = result.stream().filter(o -> o.startsWith("rm: ")).findFirst();
            deleteErrorInfo = optional.orElse(deleteErrorInfo);
        }
        String uploadError = "Error create directory,";
        String uploadErrorDenied = "Error create directory: permission denied,";
        String string = errorInfo = result.size() == 1 ? result.get(0) : deleteErrorInfo;
        if (this.shouldShowHelpInfo(errorInfo, result, command)) {
            return false;
        }
        if (!command.startsWith("ls -l") && this.checkErrorInfo(errorInfo)) {
            ApplicationManager.getApplication().invokeLater(() -> Messages.showErrorDialog((String)errorInfo.replaceAll(uploadError, uploadErrorDenied), (String)DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID));
            return false;
        }
        return true;
    }

    private boolean checkErrorInfo(String errorInfo) {
        if (errorInfo.isEmpty()) {
            return false;
        }
        for (String errorType : CommonConstants.ERROR_INFO_LIST) {
            if (!errorInfo.contains(errorType)) continue;
            return true;
        }
        return false;
    }

    public String getName();

    public String getId();

    public boolean isOnline();

    public CommandBuilder getCommandBuilder();

    public List<String> getClientList();

    public boolean isSandboxView();

    public void setIsSandboxView(boolean var1);

    public List<String> getAllBundleNameList();

    public int getLastUsedPort();

    public void setLastUsedPort(int var1);

    @NotNull
    public Devices getDevice();

    public Icon getIcon();

    public boolean isHarmonyDevice();

    public void setName(String var1);

    public Project getProject();

    public void setProject(Project var1);
}

