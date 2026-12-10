/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.IdeBundle
 *  com.intellij.ide.actions.OpenFileAction
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.fileEditor.FileEditorManagerListener
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.vfs.VfsUtilCore
 *  com.intellij.openapi.vfs.VirtualFile
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.TraceHelp;
import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.MediaToolFilesUtil;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import com.intellij.ide.IdeBundle;
import com.intellij.ide.actions.OpenFileAction;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.fileEditor.FileEditorManagerListener;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.vfs.VfsUtilCore;
import com.intellij.openapi.vfs.VirtualFile;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;
import javax.swing.tree.DefaultMutableTreeNode;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class FileDownloadOption {
    private static final Logger LOG = Logger.getInstance(FileDownloadOption.class);
    private static final Pattern FILE_PATH_PATTERN = Pattern.compile("^*[*:?\"<>|]*$");
    private static final String FAILED_INFO = ExplorerMessageBundle.message("multi.items.download.fail.info", new Object[0]);
    private static final String SUCCESS_INFO = ExplorerMessageBundle.message("multi.items.download.info", new Object[0]);
    private static final String SUCCESS_SIGN = "FileTransfer finish";
    private static final String TIME_OUT_INFO = ExplorerMessageBundle.message("download.time.out", new Object[0]);
    private static final String CAN_NOT_CONTAIN = ExplorerMessageBundle.message("file.create.cannot.contain", new Object[0]);
    private static final String CAN_NOT_DELETE = ExplorerMessageBundle.message("file.cannot.delete", new Object[0]);
    private static final String CAN_NOT_FIND = ExplorerMessageBundle.message("file.cannot.find", new Object[0]);
    private static final String DOWNLOAD_INTERUPPTED = ExplorerMessageBundle.message("download.items.interrupted", new Object[0]);
    private static final String PROGRESS_SET_INTERUPTED = ExplorerMessageBundle.message("progress.set.interrupted", new Object[0]);
    private static final String REMOTE_PATH_NOT_CONTAINS = ExplorerMessageBundle.message("remote.path.not.contains", new Object[0]);
    private static final int REDUNDANT_TIME = 10000;

    public static void openFile(DeviceFileExplorerEditor editor, FileEntry entry) {
        String path = entry.getPath();
        if (!FileDownloadOption.isCorrectPath(path) || UIUtils.isBusy(editor)) {
            return;
        }
        String localPath = Util.getTmpPath(editor.device, path);
        File directory = new File(localPath);
        if (!directory.exists() && !directory.mkdirs()) {
            Messages.showErrorDialog((String)CAN_NOT_CONTAIN, (String)"Error");
        }
        UIUtils.anSyncExecutor(() -> {
            editor.progressPanel.setVisible(true);
            editor.progressBar.setIndeterminate(!entry.isFile());
            if (entry.isFile()) {
                FileDownloadOption.setSaveProgressBarValue(editor, Paths.get(localPath, entry.getName()).toString(), entry.getFileSize());
            }
            TraceHelp.traceOpenFile(editor.project, System.currentTimeMillis(), path);
            List<String> saveResult = MediaToolFilesUtil.isPhoto(path) && entry.isVirtual() ? MediaToolFilesUtil.download(entry, editor.device, localPath) : editor.device.recvFile(path, localPath);
            editor.progressPanel.setVisible(false);
            if (saveResult.isEmpty()) {
                return;
            }
            ApplicationManager.getApplication().invokeLater(() -> {
                OpenFileAction.openFile((String)Paths.get(localPath, entry.getName()).toString(), (Project)editor.project);
                editor.project.getMessageBus().connect().subscribe(FileEditorManagerListener.FILE_EDITOR_MANAGER, (Object)FileDownloadOption.getTmpFileCloseListener(localPath));
            });
        });
    }

    private static FileEditorManagerListener getTmpFileCloseListener(final String localPath) {
        return new FileEditorManagerListener(){

            public void fileClosed(@NotNull FileEditorManager source, @NotNull VirtualFile file) {
                if (source == null) {
                    1.$$$reportNull$$$0(0);
                }
                if (file == null) {
                    1.$$$reportNull$$$0(1);
                }
                FileDownloadOption.closeTmpFile(file, localPath);
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                Object[] objectArray;
                Object[] objectArray2 = new Object[3];
                switch (n) {
                    default: {
                        objectArray = objectArray2;
                        objectArray2[0] = "source";
                        break;
                    }
                    case 1: {
                        objectArray = objectArray2;
                        objectArray2[0] = "file";
                        break;
                    }
                }
                objectArray[1] = "com/huawei/deveco/debugger/explorer/ui/FileDownloadOption$1";
                objectArray[2] = "fileClosed";
                throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
            }
        };
    }

    private static void closeTmpFile(@NotNull VirtualFile file, String localPath) {
        if (file == null) {
            FileDownloadOption.$$$reportNull$$$0(0);
        }
        if (VfsUtilCore.isAncestor((File)new File(localPath), (File)VfsUtilCore.virtualToIoFile((VirtualFile)file), (boolean)false)) {
            Path path = Paths.get(file.getPath(), new String[0]);
            try {
                Files.deleteIfExists(path);
            }
            catch (IOException exception) {
                LOG.warn(CAN_NOT_DELETE);
            }
        }
    }

    public static void saveOption(DeviceFileExplorerEditor editor, List<DefaultMutableTreeNode> nodes) {
        FileDownloadOption.saveOption(editor, nodes, null);
    }

    public static void saveOption(DeviceFileExplorerEditor editor, List<DefaultMutableTreeNode> nodes, @Nullable String savePath) {
        UIUtils.anSyncExecutor(() -> {
            Object patt0$temp;
            String localPath;
            String string = localPath = savePath == null ? Util.getSelectPath(editor.device, true, editor.project) : savePath;
            if (localPath == null) {
                LOG.warn("cannot find the selected path");
                return;
            }
            if (nodes.size() == 1 && (patt0$temp = ((DefaultMutableTreeNode)nodes.get(0)).getUserObject()) instanceof FileEntry) {
                FileEntry entry = (FileEntry)patt0$temp;
                FileDownloadOption.saveSingleFile(editor, entry, localPath);
                return;
            }
            boolean isSandView = editor.device.isSandboxView();
            editor.progressPanel.setVisible(true);
            editor.progressBar.setIndeterminate(true);
            CountDownLatch countDownLatch = new CountDownLatch(nodes.size());
            HashMap<String, String> path2Result = new HashMap<String, String>();
            long start = System.currentTimeMillis();
            ThreadPoolExecutor executor = Util.getDownloadTheadPoolExecutor();
            for (DefaultMutableTreeNode node : nodes) {
                Object patt1$temp = node.getUserObject();
                if (!(patt1$temp instanceof FileEntry)) {
                    countDownLatch.countDown();
                    continue;
                }
                FileEntry entry = (FileEntry)patt1$temp;
                String path = entry.getPath();
                executor.execute(() -> {
                    path2Result.put(path, FileDownloadOption.saveFile(editor.device, path, localPath, isSandView, entry));
                    countDownLatch.countDown();
                });
            }
            boolean isTimeOut = false;
            try {
                isTimeOut = !countDownLatch.await(610000L, TimeUnit.MILLISECONDS);
            }
            catch (InterruptedException e) {
                LOG.warn(DOWNLOAD_INTERUPPTED);
            }
            finally {
                executor.shutdownNow();
            }
            editor.progressPanel.setVisible(false);
            if (path2Result.isEmpty()) {
                return;
            }
            if (isTimeOut) {
                UIUtils.notify(TIME_OUT_INFO, editor.project, localPath, NotificationType.WARNING);
                return;
            }
            FileDownloadOption.checkResult(path2Result, editor.project, localPath, System.currentTimeMillis() - start, nodes.size());
        });
    }

    private static String saveFile(DeviceEntry deviceEntry, String path, String localPath, boolean isSandView, FileEntry entry) {
        String saveResult;
        if (MediaToolFilesUtil.isPhoto(path) && entry.isVirtual()) {
            StringBuilder builder = new StringBuilder();
            for (String s : MediaToolFilesUtil.download(entry, deviceEntry, localPath)) {
                builder.append(s).append("\n");
            }
            saveResult = builder.toString().trim();
        } else {
            Optional<String> result = deviceEntry.recvOneFileInMulti(path, localPath, isSandView);
            saveResult = result.orElse("");
        }
        return saveResult;
    }

    private static void checkResult(Map<String, String> path2Result, Project project, String localPath, long mills, int fileCount) {
        StringBuilder failedInfo = new StringBuilder(FAILED_INFO);
        int failedCount = 0;
        for (Map.Entry<String, String> path2ResultEntry : path2Result.entrySet()) {
            String path = path2ResultEntry.getKey();
            String resultInfo = path2ResultEntry.getValue();
            if (resultInfo.contains(SUCCESS_SIGN)) continue;
            ++failedCount;
            failedInfo.append("<br>").append(path).append(": ").append(resultInfo);
        }
        StringBuilder successInfo = new StringBuilder(String.format(Locale.ENGLISH, SUCCESS_INFO, fileCount, mills));
        if (failedCount > 0) {
            successInfo.append("<br>").append((CharSequence)failedInfo);
            UIUtils.notify(successInfo.toString(), project, localPath, NotificationType.WARNING);
        } else {
            UIUtils.notify(successInfo.toString(), project, localPath, NotificationType.INFORMATION);
        }
    }

    private static void saveSingleFile(DeviceFileExplorerEditor editor, FileEntry entry, String localPath) {
        String path = entry.getPath();
        if (!FileDownloadOption.isCorrectPath(path) || localPath == null || !Util.checkFilePath(localPath) || UIUtils.isBusy(editor)) {
            return;
        }
        if (!Files.exists(Path.of(localPath, new String[0]), new LinkOption[0])) {
            Messages.showErrorDialog((String)IdeBundle.message((String)"dialog.message.specified.path.cannot.be.found", (Object[])new Object[0]), (String)"Warn");
            return;
        }
        UIUtils.anSyncExecutor(() -> {
            editor.progressPanel.setVisible(true);
            editor.progressBar.setIndeterminate(!entry.isFile());
            if (entry.isFile()) {
                FileDownloadOption.setSaveProgressBarValue(editor, FileUtil.toSystemDependentName((String)String.join((CharSequence)File.separator, localPath, entry.getName())), entry.getFileSize());
            }
            List<String> saveResult = MediaToolFilesUtil.isPhoto(path) && entry.isVirtual() ? MediaToolFilesUtil.download(entry, editor.device, localPath) : editor.device.recvFile(path, localPath);
            editor.progressPanel.setVisible(false);
            if (saveResult.isEmpty()) {
                return;
            }
            UIUtils.infoNotify(saveResult, editor.project, localPath);
        });
    }

    private static void setSaveProgressBarValue(DeviceFileExplorerEditor editor, String path, long fileSize) {
        UIUtils.anSyncExecutor(() -> {
            editor.progressBar.setValue(0);
            do {
                try {
                    Thread.sleep(100L);
                }
                catch (InterruptedException exception) {
                    LOG.warn(PROGRESS_SET_INTERUPTED);
                }
                File file = new File(path);
                double progressValue = (double)file.length() / (double)fileSize * 100.0;
                editor.progressBar.setValue((int)progressValue);
                editor.progressBar.setString(String.valueOf(progressValue));
            } while (editor.progressPanel.isVisible());
        });
    }

    private static boolean isCorrectPath(String path) {
        if (path.matches(FILE_PATH_PATTERN.pattern())) {
            Messages.showErrorDialog((String)REMOTE_PATH_NOT_CONTAINS, (String)"Error");
            return false;
        }
        return true;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "file", "com/huawei/deveco/debugger/explorer/ui/FileDownloadOption", "closeTmpFile"));
    }
}

