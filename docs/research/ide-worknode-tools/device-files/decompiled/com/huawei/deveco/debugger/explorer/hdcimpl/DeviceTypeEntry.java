/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.hdclib.ohos.devices.DeviceState
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  com.intellij.openapi.project.Project
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.hdcimpl.CommandBuilder;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.hdclib.ohos.devices.DeviceState;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.intellij.openapi.project.Project;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import javax.swing.Icon;
import org.jetbrains.annotations.NotNull;

public enum DeviceTypeEntry implements DeviceEntry
{
    OPEN_HARMONY_DEVICE(ExplorerMessageBundle.message("open.harmony.device", new Object[0])),
    HARMONY_DEVICE(ExplorerMessageBundle.message("harmony.device", new Object[0])),
    NO_OPEN_HARMONY_DEVICE(ExplorerMessageBundle.message("no.open.harmony.device", new Object[0])),
    NO_HARMONY_DEVICE(ExplorerMessageBundle.message("no.harmony.device", new Object[0]));

    private final String deviceType;

    private DeviceTypeEntry(String deviceType) {
        this.deviceType = deviceType;
    }

    @Override
    public List<FileEntry> getFileList(FileEntry fileEntry) {
        return List.of();
    }

    @Override
    public Optional<List<String>> delete(String path, boolean isFile) {
        return Optional.empty();
    }

    @Override
    public List<String> deleteOneFileInMulti(String path, boolean isFile) {
        return List.of();
    }

    @Override
    public Optional<List<String>> exeCommand(String command) {
        return Optional.empty();
    }

    @Override
    public Optional<List<String>> execShellCommand(String command) {
        return Optional.empty();
    }

    @Override
    public Optional<List<String>> newDirectory(String path, String directoryName) {
        return Optional.empty();
    }

    @Override
    public Optional<List<String>> newFile(String path, String fileName) {
        return Optional.empty();
    }

    @Override
    public List<String> recvFile(String remotePath, String localPath) {
        return List.of();
    }

    @Override
    public Optional<String> recvOneFileInMulti(String remotePath, String localPath, boolean isSandView) {
        return Optional.empty();
    }

    @Override
    public Optional<List<String>> sendFile(String localPath, String remotePath) {
        return Optional.empty();
    }

    @Override
    public boolean cancelOperation() {
        return false;
    }

    @Override
    public boolean shouldShowHelpInfo(String errorInfo, List<String> resultList, String command) {
        return false;
    }

    @Override
    public String getName() {
        return this.deviceType;
    }

    @Override
    public String getId() {
        return this.deviceType;
    }

    @Override
    public boolean isOnline() {
        return false;
    }

    @Override
    public CommandBuilder getCommandBuilder() {
        return null;
    }

    @Override
    public List<String> getClientList() {
        return new ArrayList<String>();
    }

    @Override
    public boolean isSandboxView() {
        return false;
    }

    @Override
    public void setIsSandboxView(boolean isSandboxView) {
    }

    @Override
    public List<String> getAllBundleNameList() {
        return new ArrayList<String>();
    }

    @Override
    public int getLastUsedPort() {
        return 0;
    }

    @Override
    public void setLastUsedPort(int lastUsedPort) {
    }

    @Override
    @NotNull
    public Devices getDevice() {
        return new Devices("0", new DeviceState("0"));
    }

    @Override
    public Icon getIcon() {
        return null;
    }

    @Override
    public boolean isHarmonyDevice() {
        return false;
    }

    @Override
    public void setName(String name) {
    }

    @Override
    public Project getProject() {
        return null;
    }

    @Override
    public void setProject(Project project) {
    }

    public String toString() {
        return this.deviceType;
    }
}

