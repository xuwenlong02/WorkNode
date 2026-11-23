/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.OhosDeviceEntry;
import com.huawei.deveco.debugger.explorer.ui.TmpFileInfo;
import com.intellij.openapi.diagnostic.Logger;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

public class MediaToolFilesUtil {
    public static final String PHOTO_100 = "/storage/media/100/local/files/Photo";
    private static final Logger LOG = Logger.getInstance(MediaToolFilesUtil.class);
    private static final String MEDIA_TOOL_COMMAND_LS = "mediatool ls -l '%s'";
    private static final String MEDIA_TOOL_COMMAND_RECV = "mediatool recv '%s' '%s'";
    private static final String FILES_100 = "/storage/media/100/local/files";
    private static final String PHOTO = "Photo";
    private static final String PHOTO_101 = "/storage/media/101/local/files/Photo";
    private static final String MEDIA = "/storage/media";
    private static final String MEDIA_101 = "/storage/media/101";
    private static final String NAME_101 = "101";
    private static final String TMP_DIR = "/data/local/tmp/";
    private static final String TMP = "tmp_";
    private static final String COMMAND_LS_100 = "ls -l -A '/storage/media/100/local/files/Photo";
    private static final String COMMAND_LS_101 = "ls -l -A '/storage/media/101";
    private static final int RECV_TIMEOUT = 600000;
    private static final int DEFAULT_TIMEOUT = 600000;
    private static final String INVALID_PATH = "[FAIL] path invalid:";
    private static final Map<String, Map<String, String>> PARENT_CHILDREN = Map.of("/storage/media/101", Map.of("local", "/storage/media/101/local"), "/storage/media/101/local", Map.of("files", "/storage/media/101/local/files"), "/storage/media/101/local/files", Map.of("Photo", "/storage/media/101/local/files/Photo"));

    public static List<FileEntry> build(String parentNodePath, OhosDeviceEntry deviceEntry) {
        if (!deviceEntry.isCanUseMediaTool()) {
            return new ArrayList<FileEntry>();
        }
        ArrayList<FileEntry> files = new ArrayList<FileEntry>();
        if (FILES_100.equals(parentNodePath)) {
            FileEntry fileEntry = Util.getVirtualEntry(PHOTO, PHOTO_100);
            fileEntry.setUseHyperLink(deviceEntry.isUseMntPhoto());
            files.add(fileEntry);
            return files;
        }
        if (MEDIA.equals(parentNodePath) && MediaToolFilesUtil.check101(deviceEntry)) {
            files.add(Util.getVirtualEntry(NAME_101, MEDIA_101));
            return files;
        }
        if (MediaToolFilesUtil.isPhoto(parentNodePath)) {
            return MediaToolFilesUtil.getPhotoChildren(parentNodePath, deviceEntry);
        }
        if (parentNodePath.startsWith(MEDIA_101)) {
            Map children = PARENT_CHILDREN.getOrDefault(parentNodePath, new HashMap());
            children.forEach((name, path) -> files.add(Util.getVirtualEntry(name, path)));
        }
        return files;
    }

    public static boolean isPhoto(String path) {
        return path.startsWith(PHOTO_100) || path.startsWith(PHOTO_101);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static List<String> download(FileEntry fileEntry, DeviceEntry device, String localPath) {
        String tempDir = TMP + System.currentTimeMillis();
        String tempPath = TMP_DIR + tempDir;
        boolean success = MediaToolFilesUtil.newTmpDir(device, tempPath);
        if (!success) {
            return new ArrayList<String>();
        }
        ArrayList<TmpFileInfo> files = new ArrayList<TmpFileInfo>();
        MediaToolFilesUtil.collectFiles(fileEntry, device, files, tempPath);
        ThreadPoolExecutor executor = Util.getDownloadTheadPoolExecutor();
        CountDownLatch countDownLatch = new CountDownLatch(files.size());
        for (TmpFileInfo file : files) {
            MediaToolFilesUtil.downloadFile(device, file.entry(), file.targetPath(), countDownLatch, executor);
        }
        String downloadTempPath = tempPath + "/" + fileEntry.getName();
        try {
            boolean await = countDownLatch.await(600000L, TimeUnit.MILLISECONDS);
            if (!await) {
                LOG.warn("Media tool recv files timed out.");
            }
            List<String> list = device.recvFile(downloadTempPath, localPath);
            return list;
        }
        catch (InterruptedException e) {
            LOG.warn("media tool recv interrupted", (Throwable)e);
        }
        finally {
            executor.shutdownNow();
            MediaToolFilesUtil.deleteTmpDir(device, tempPath);
        }
        return new ArrayList<String>();
    }

    public static boolean isLsPhotoCommand(String command) {
        return command.startsWith(COMMAND_LS_100) || command.startsWith(COMMAND_LS_101);
    }

    private static List<FileEntry> getPhotoChildren(String parentNodePath, DeviceEntry device) {
        String command = String.format(Locale.ENGLISH, MEDIA_TOOL_COMMAND_LS, parentNodePath);
        String result = "";
        try {
            result = device.getDevice().getClient().sendSyncShellCommand(command, 600000);
        }
        catch (TimeoutException e) {
            LOG.warn("Media tool ls -l timed out.");
            return new ArrayList<FileEntry>();
        }
        if (result.isEmpty()) {
            return new ArrayList<FileEntry>();
        }
        List<FileEntry> fileEntries = Util.getFileEntryList(new ArrayList<String>(List.of(result.split("\n"))), parentNodePath, List.of(), false);
        for (FileEntry fileEntry : fileEntries) {
            fileEntry.setVirtual(true);
        }
        return fileEntries;
    }

    private static void collectFiles(FileEntry fileEntry, DeviceEntry device, List<TmpFileInfo> tmpFiles, String tempPath) {
        if (fileEntry.isFile()) {
            tmpFiles.add(new TmpFileInfo(fileEntry, tempPath));
            return;
        }
        String newTmpPath = tempPath + "/" + fileEntry.getName();
        boolean success = MediaToolFilesUtil.newTmpDir(device, newTmpPath);
        if (!success) {
            return;
        }
        List<FileEntry> photoChildren = MediaToolFilesUtil.getPhotoChildren(fileEntry.getPath(), device);
        for (FileEntry photoChild : photoChildren) {
            MediaToolFilesUtil.collectFiles(photoChild, device, tmpFiles, newTmpPath);
        }
    }

    private static boolean newTmpDir(DeviceEntry device, String path) {
        String command = String.format(Locale.ROOT, "mkdir -p %s", path);
        String result = "";
        try {
            result = device.getDevice().getClient().sendSyncShellCommand(command, 600000);
        }
        catch (TimeoutException e) {
            LOG.warn("new tmp dir timed out.");
            return false;
        }
        if (!result.isEmpty()) {
            LOG.warn("new tmp dir: " + result);
            return false;
        }
        return true;
    }

    private static void deleteTmpDir(DeviceEntry device, String path) {
        String command = String.format(Locale.ENGLISH, "rm -r %s", path);
        String result = "";
        try {
            result = device.getDevice().getClient().sendSyncShellCommand(command, 600000);
        }
        catch (TimeoutException e) {
            LOG.warn("delete tmp dir timed out.");
            return;
        }
        if (!result.isEmpty()) {
            LOG.warn("delete tmp dir: " + result);
        }
    }

    private static void downloadFile(DeviceEntry device, FileEntry fileEntry, String targetPath, CountDownLatch countDownLatch, ThreadPoolExecutor executor) {
        executor.execute(() -> {
            String target = targetPath + "/" + fileEntry.getName();
            String command = String.format(MEDIA_TOOL_COMMAND_RECV, fileEntry.getPath(), target);
            try {
                String result = device.getDevice().getClient().sendSyncShellCommand(command, 600000);
                if (!result.contains(targetPath)) {
                    LOG.warn("media tool recv result: " + result);
                }
            }
            catch (TimeoutException e) {
                LOG.warn("Media tool recv file timed out.");
            }
            finally {
                countDownLatch.countDown();
            }
        });
    }

    private static boolean check101(OhosDeviceEntry deviceEntry) {
        String command = String.format(Locale.ENGLISH, MEDIA_TOOL_COMMAND_LS, PHOTO_101);
        String result = "";
        try {
            result = deviceEntry.getDevice().getClient().sendSyncShellCommand(command, 600000);
        }
        catch (TimeoutException e) {
            LOG.warn("check 101 dir timed out.");
            return false;
        }
        return !result.contains(INVALID_PATH);
    }
}

