/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.fileChooser.FileChooser
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.fileChooser.FileChooserDescriptorFactory
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.vfs.VfsUtil
 *  com.intellij.openapi.vfs.VirtualFile
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer;

import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileInfo;
import com.huawei.deveco.debugger.explorer.hdcimpl.NewOhosDeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.SandboxFileInfo;
import com.huawei.deveco.debugger.explorer.ui.VirtualFileNodeBuilder;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.fileChooser.FileChooser;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.fileChooser.FileChooserDescriptorFactory;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.vfs.VfsUtil;
import com.intellij.openapi.vfs.VirtualFile;
import java.io.File;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;
import java.util.regex.Pattern;
import org.jetbrains.annotations.NotNull;

public class Util {
    private static final double FILE_SIZE_SYSTEM = 1024.0;
    private static final int DECIMAL_PLACES = 2;
    private static final Pattern FILE_NAME_PATTERN = Pattern.compile("^[\\w.@ +=\\-\\u4E00-\\u9FFF]+$");
    private static final Pattern FILE_PATH_PATTERN = Pattern.compile("^[\\w\\\\\\\\:/.@ +=()\\[\\]\\u4E00-\\u9FFF-]+$");
    private static final String PLUGIN_NAME = "device-file-browser";
    private static final String TMP_INFO = "--------- 1 root root 0 1970-01-01 00:00 ";
    private static final String TMP_SANDBOX_INFO = "--------- 1 0 0 0 JANUARY 1 00:00 ";
    private static final String INVALID_CHAR = "[\\\\/:*?\"<>|]";

    public static List<FileEntry> getFileEntryList(List<String> fileInfoList, String path, List<FileEntry> virtualChildren, boolean isSandboxView) {
        fileInfoList.removeIf(fileInfo -> {
            List<String> tmpList = Util.getSubstrings(fileInfo);
            return fileInfo.contains("Permission denied") || fileInfo.isEmpty() || tmpList.size() < 8 || tmpList.get(FileInfo.PERMISSIONS.getIndex()).contains("?");
        });
        if (fileInfoList.isEmpty() && virtualChildren.isEmpty()) {
            return new ArrayList<FileEntry>();
        }
        if (fileInfoList.isEmpty()) {
            return virtualChildren;
        }
        if (VirtualFileNodeBuilder.isBase(path)) {
            return Util.getRealAndVirtualFileEntry(fileInfoList, path, new ArrayList<FileEntry>(), isSandboxView);
        }
        return Util.getRealAndVirtualFileEntry(fileInfoList, path, virtualChildren, isSandboxView);
    }

    public static ThreadPoolExecutor getDownloadTheadPoolExecutor() {
        return new ThreadPoolExecutor(32, 32, 0L, TimeUnit.SECONDS, new LinkedBlockingQueue<Runnable>(2000));
    }

    private static List<FileEntry> getRealAndVirtualFileEntry(List<String> fileInfoList, String path, List<FileEntry> virtualChildren, boolean isHarmonyView) {
        ArrayList<FileEntry> fileList = new ArrayList<FileEntry>();
        ArrayList<FileEntry> directoryList = new ArrayList<FileEntry>();
        HashSet<String> directoryPaths = new HashSet<String>();
        for (String fileInfo : fileInfoList) {
            FileEntry fileEntry;
            if (isHarmonyView) {
                fileInfo = fileInfo.replaceAll("\r", "");
            }
            if ((fileEntry = Util.buildFileEntry(fileInfo, path, isHarmonyView)).isFile()) {
                fileList.add(fileEntry);
                continue;
            }
            directoryList.add(fileEntry);
            directoryPaths.add(fileEntry.getPath());
        }
        virtualChildren.forEach(child -> {
            if (!directoryPaths.contains(child.getPath()) && !child.isFile()) {
                directoryList.add((FileEntry)child);
            }
        });
        directoryList.sort(FileEntry::compareTo);
        fileList.sort(FileEntry::compareTo);
        ArrayList<FileEntry> result = new ArrayList<FileEntry>();
        result.addAll(directoryList);
        result.addAll(fileList);
        return result;
    }

    private static FileEntry buildFileEntry(String fileInfo, String path, boolean isHarmonyView) {
        boolean isFile = !fileInfo.startsWith("d");
        boolean isLink = fileInfo.startsWith("l");
        String absolutePath = Util.getFilePath(fileInfo, path, isHarmonyView);
        if (isHarmonyView) {
            return new FileEntry(fileInfo, absolutePath, isFile);
        }
        return new FileEntry(fileInfo, absolutePath, isFile, isLink);
    }

    private static String getFilePath(String fileInfo, String path, boolean isHarmonyView) {
        String tmpFileInfo = fileInfo;
        List<String> tmpList = Util.getSubstrings(tmpFileInfo);
        if (isHarmonyView) {
            return Util.getSandboxFilePath(fileInfo, path, tmpList);
        }
        if (tmpList.get(FileInfo.SIZE.getIndex()).contains(",")) {
            tmpFileInfo = tmpFileInfo.replace(" " + tmpList.get(FileInfo.SIZE.getIndex()), "");
            tmpList = Util.getSubstrings(tmpFileInfo);
        }
        String time = tmpList.get(FileInfo.TIME.getIndex());
        int nameIndex = tmpFileInfo.indexOf(time) + time.length();
        String fileName = tmpList.get(FileInfo.NAME.getIndex());
        String extraInfo = tmpFileInfo.substring(tmpFileInfo.indexOf(fileName) + fileName.length()).trim();
        if (!extraInfo.isEmpty() && !extraInfo.contains("->")) {
            fileName = tmpFileInfo.substring(nameIndex).trim();
        } else if (extraInfo.contains("->")) {
            fileName = tmpFileInfo.substring(nameIndex, tmpFileInfo.indexOf("->")).trim();
        }
        return String.join((CharSequence)"/", path, fileName).replaceAll("\\\\", "/");
    }

    private static String getSandboxFilePath(String fileInfo, String path, List<String> tmpList) {
        if (tmpList.size() <= SandboxFileInfo.NAME.getIndex()) {
            return path;
        }
        String name = tmpList.get(SandboxFileInfo.NAME.getIndex());
        if (!fileInfo.contains(name)) {
            return path;
        }
        String time = tmpList.get(SandboxFileInfo.TIME.getIndex());
        int nameIndex = fileInfo.indexOf(time) + time.length();
        return String.join((CharSequence)"/", path, fileInfo.substring(nameIndex).trim());
    }

    public static List<String> getSubstrings(@NotNull String result) {
        if (result == null) {
            Util.$$$reportNull$$$0(0);
        }
        ArrayList<String> info = new ArrayList<String>(List.of(result.split(" ")));
        info.removeIf(String::isEmpty);
        return info;
    }

    public static FileEntry getTmpEntry(String name) {
        return new FileEntry(TMP_INFO + name, "", true, false);
    }

    public static FileEntry getTmpSandboxEntry(String name) {
        return new FileEntry(TMP_SANDBOX_INFO + name, "", true);
    }

    public static String getSize(double num) {
        int count = 0;
        double tempNum = num;
        double size = num;
        while (tempNum > 1.0) {
            size = tempNum;
            tempNum /= 1024.0;
            ++count;
        }
        String tempSize = Double.toString(size).substring(0, Double.toString(size).lastIndexOf(".") + 2);
        if (tempSize.contains(".0")) {
            tempSize = tempSize.substring(0, tempSize.length() - 2);
        }
        return switch (count) {
            case 0, 1 -> tempSize + "B";
            case 2 -> tempSize + "KB";
            case 3 -> tempSize + "MB";
            case 4 -> tempSize + "GB";
            default -> "0B";
        };
    }

    public static String getSelectPath(DeviceEntry device, boolean isDownloadOrUpload, Project project) {
        FileChooserDescriptor descriptor;
        VirtualFile localDir = null;
        if (isDownloadOrUpload) {
            descriptor = FileChooserDescriptorFactory.createSingleFolderDescriptor();
            String localPath = Util.getTmpPath(device, "");
            File directory = new File(localPath);
            localDir = VfsUtil.findFileByIoFile((File)directory, (boolean)true);
        } else {
            descriptor = device.isSandboxView() && !(device instanceof NewOhosDeviceEntry) ? new FileChooserDescriptor(true, false, true, true, false, false) : FileChooserDescriptorFactory.createSingleFileDescriptor();
        }
        VirtualFile toSelected = localDir;
        AtomicReference result = new AtomicReference();
        ApplicationManager.getApplication().invokeAndWait(() -> FileChooser.chooseFiles((FileChooserDescriptor)descriptor, (Project)project, (VirtualFile)toSelected, files -> {
            if (files.size() == 1) {
                Path path = Paths.get(((VirtualFile)files.get(0)).getPath(), new String[0]);
                result.set(path);
            }
        }));
        return result.get() == null ? null : ((Path)result.get()).toString();
    }

    public static String getTmpPath(DeviceEntry device, String path) {
        String filePath = FileUtil.toSystemDependentName((String)path);
        filePath = filePath.contains(File.separator) ? filePath.substring(0, filePath.lastIndexOf(File.separator)) : "";
        return FileUtil.join((String[])new String[]{PathManager.getSystemPath(), PLUGIN_NAME, device.getName().replaceAll(INVALID_CHAR, " "), filePath});
    }

    public static boolean checkFileName(String fileName, String type, String option) {
        if (fileName.matches(FILE_NAME_PATTERN.pattern())) {
            return true;
        }
        String errorInfo = String.format(Locale.ENGLISH, ExplorerMessageBundle.message("cannot.operate.info", new Object[0]), option, type, fileName);
        ApplicationManager.getApplication().invokeAndWait(() -> Messages.showErrorDialog((String)errorInfo, (String)ExplorerMessageBundle.message("error", new Object[0])));
        return false;
    }

    public static boolean checkFilePath(String filePath) {
        if (filePath.matches(FILE_PATH_PATTERN.pattern())) {
            return true;
        }
        String errorInfo = String.format(Locale.ENGLISH, ExplorerMessageBundle.message("local.path.info", new Object[0]), new Object[0]);
        ApplicationManager.getApplication().invokeAndWait(() -> Messages.showErrorDialog((String)errorInfo, (String)ExplorerMessageBundle.message("error", new Object[0])));
        return false;
    }

    public static String getFileTypeInfo(boolean isFile) {
        return isFile ? ExplorerMessageBundle.message("file.option.error", new Object[0]) : ExplorerMessageBundle.message("directory.option.error", new Object[0]);
    }

    public static Pattern getFileNamePattern() {
        return FILE_NAME_PATTERN;
    }

    public static FileEntry getVirtualEntry(String name, String path) {
        FileEntry entry = new FileEntry(TMP_INFO + name, path, false, false);
        entry.setVirtual(true);
        entry.setType("directory");
        return entry;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "result", "com/huawei/deveco/debugger/explorer/Util", "getSubstrings"));
    }
}

