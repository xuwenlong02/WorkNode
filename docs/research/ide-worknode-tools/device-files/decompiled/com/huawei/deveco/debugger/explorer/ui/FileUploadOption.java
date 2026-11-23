/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.FileNodeBuilder;
import com.huawei.deveco.debugger.explorer.ui.FileRefreshOption;
import com.huawei.deveco.debugger.explorer.ui.TreeOption;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import com.intellij.openapi.diagnostic.Logger;
import java.awt.event.ActionListener;
import java.io.File;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicBoolean;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeModel;
import javax.swing.tree.TreeModel;
import javax.swing.tree.TreePath;
import org.jetbrains.annotations.Nullable;

public class FileUploadOption {
    private static final String UPLOADING_PLEASE_WAIT = ExplorerMessageBundle.message("uploading.please.wait", new Object[0]);
    private static final String PROGRESS_SET_INTERUPTED = ExplorerMessageBundle.message("progress.set.interrupted", new Object[0]);
    private static final Logger LOG = Logger.getInstance(FileUploadOption.class);

    public static void uploadOption(DeviceFileExplorerEditor editor, FileEntry fileEntry, DefaultMutableTreeNode node) {
        FileUploadOption.uploadOption(editor, fileEntry, node, null);
    }

    public static void uploadOption(DeviceFileExplorerEditor editor, FileEntry targetFileEntry, DefaultMutableTreeNode node, @Nullable String uploadPath) {
        UIUtils.anSyncExecutor(() -> {
            FileEntry fileEntry;
            String localPath;
            DeviceEntry device = editor.device;
            String string = localPath = uploadPath == null ? Util.getSelectPath(editor.device, false, editor.project) : uploadPath;
            if (localPath == null || UIUtils.isBusy(editor)) {
                return;
            }
            File localFile = new File(localPath);
            String name = localFile.getName();
            if (!Util.checkFilePath(localPath) || !Util.checkFileName(name, Util.getFileTypeInfo(localFile.isFile()), ExplorerMessageBundle.message("upload.option", new Object[0]))) {
                return;
            }
            UIUtils.infoNotify(List.of(String.format(Locale.ENGLISH, UPLOADING_PLEASE_WAIT, name)), editor.project);
            FileUploadOption.rmNode(node, editor, name);
            UIUtils.invokeInDispatchThread(() -> editor.fileTree.expandPath(new TreePath(node.getPath())));
            editor.progressPanel.setVisible(true);
            AtomicBoolean shouldCancel = new AtomicBoolean(false);
            ActionListener actionListener = event -> shouldCancel.set(true);
            editor.cancelButton.addActionListener(actionListener);
            if (localFile.isDirectory()) {
                fileEntry = FileUploadOption.insertTmpInfoNode(node, localFile.getName(), editor, false);
                editor.progressBar.setIndeterminate(true);
            } else {
                fileEntry = FileUploadOption.insertTmpInfoNode(node, String.format(Locale.ENGLISH, "%s (0/0)", localFile.getName()), editor, true);
                editor.progressBar.setIndeterminate(false);
                UIUtils.anSyncExecutor(() -> FileUploadOption.setUploadProgressBarValue(editor, targetFileEntry, localFile, fileEntry));
            }
            Optional<List<String>> fileUploadResult = device.sendFile(localPath, targetFileEntry.getPath());
            if (fileEntry != null) {
                FileUploadOption.rmNode(node, editor, fileEntry.getName());
            }
            if (fileUploadResult.isEmpty()) {
                editor.progressPanel.setVisible(false);
                return;
            }
            UIUtils.infoNotify(fileUploadResult.get(), editor.project);
            if (targetFileEntry.getPath().equals("/mnt/data/100/media_fuse/Photo")) {
                FileRefreshOption.refresh(editor, node, shouldCancel);
            } else {
                FileUploadOption.insertNode(editor, targetFileEntry, name, node);
            }
            editor.progressPanel.setVisible(false);
            UIUtils.invokeInDispatchThread(() -> editor.fileTree.expandPath(new TreePath(node.getPath())));
            TreeOption.refreshUI(editor);
        });
    }

    private static void setUploadProgressBarValue(DeviceFileExplorerEditor editor, FileEntry targetFileEntry, File file, FileEntry fileEntry) {
        if (fileEntry == null) {
            return;
        }
        long fileSize = file.length();
        String name = file.getName();
        editor.progressBar.setValue(0);
        do {
            try {
                Thread.sleep(100L);
            }
            catch (InterruptedException exception) {
                LOG.warn(PROGRESS_SET_INTERUPTED);
            }
            List<FileEntry> fileEntries = editor.device.getFileList(targetFileEntry);
            if (fileEntries.isEmpty()) {
                return;
            }
            FileEntry tmpFileEntry = null;
            for (FileEntry tmpFile : fileEntries) {
                if (!tmpFile.getName().equals(name)) continue;
                tmpFileEntry = tmpFile;
                break;
            }
            if (tmpFileEntry == null) continue;
            fileEntry.setName(String.format(Locale.ENGLISH, "%s (%s / %s)", file.getName(), tmpFileEntry.getSize(), Util.getSize(file.length())));
            fileEntry.setSize(tmpFileEntry.getSize());
            double progressValue = (double)tmpFileEntry.getFileSize() / (double)fileSize * 100.0;
            editor.progressBar.setValue((int)progressValue);
        } while (editor.progressPanel.isVisible());
    }

    private static void insertNode(DeviceFileExplorerEditor editor, FileEntry targetFileEntry, String name, DefaultMutableTreeNode node) {
        TreeModel treeModel = editor.fileTree.getModel();
        if (!(treeModel instanceof DefaultTreeModel)) {
            return;
        }
        DefaultTreeModel model = (DefaultTreeModel)treeModel;
        List<FileEntry> fileEntries = editor.device.getFileList(targetFileEntry);
        if (fileEntries.isEmpty()) {
            return;
        }
        int index = 0;
        for (FileEntry remoteFile : fileEntries) {
            if (remoteFile.getName().equals(name)) {
                DefaultMutableTreeNode localNode;
                DefaultMutableTreeNode newNode = new DefaultMutableTreeNode(remoteFile);
                if (node.getChildCount() == 0 || index >= node.getChildCount()) {
                    int finalIndex = index;
                    UIUtils.invokeInDispatchThread(() -> model.insertNodeInto(newNode, node, finalIndex));
                    break;
                }
                Object object = node.getChildAt(index);
                if (!(object instanceof DefaultMutableTreeNode) || !((object = (localNode = (DefaultMutableTreeNode)object).getUserObject()) instanceof FileEntry)) continue;
                FileEntry localFile = (FileEntry)object;
                int finalIndex = index;
                if (!localFile.getName().equals(name)) {
                    UIUtils.invokeInDispatchThread(() -> model.insertNodeInto(newNode, node, finalIndex));
                    break;
                }
                UIUtils.invokeInDispatchThread(() -> {
                    model.removeNodeFromParent(localNode);
                    model.insertNodeInto(newNode, node, finalIndex);
                });
                break;
            }
            ++index;
        }
        TreeOption.refreshUI(editor);
    }

    private static FileEntry insertTmpInfoNode(DefaultMutableTreeNode directoryNode, String name, DeviceFileExplorerEditor editor, boolean isFile) {
        FileEntry directoryEntry;
        Object object;
        block5: {
            block4: {
                object = directoryNode.getUserObject();
                if (!(object instanceof FileEntry)) break block4;
                directoryEntry = (FileEntry)object;
                object = editor.fileTree.getModel();
                if (object instanceof DefaultTreeModel) break block5;
            }
            return null;
        }
        DefaultTreeModel model = (DefaultTreeModel)object;
        if (!directoryEntry.isSearchedChildren()) {
            FileNodeBuilder.uploadChildNode(directoryNode, editor.device);
        }
        int index = isFile ? FileUploadOption.getTmpFileIndex(directoryNode, name) : FileUploadOption.getTmpDirectoryIndex(directoryNode, name);
        FileEntry tmpFile = Util.getTmpEntry(name);
        DefaultMutableTreeNode uploadingNode = new DefaultMutableTreeNode(tmpFile);
        UIUtils.invokeInDispatchThread(() -> model.insertNodeInto(uploadingNode, directoryNode, index));
        TreeOption.refreshUI(editor);
        return tmpFile;
    }

    private static int getTmpFileIndex(DefaultMutableTreeNode directoryNode, String name) {
        FileEntry childEntry;
        DefaultMutableTreeNode childNode;
        Object object;
        int index;
        for (index = directoryNode.getChildCount() - 1; index >= 0 && (!((object = directoryNode.getChildAt(index)) instanceof DefaultMutableTreeNode) || !((object = (childNode = (DefaultMutableTreeNode)object).getUserObject()) instanceof FileEntry) || (childEntry = (FileEntry)object).getName().compareToIgnoreCase(name) >= 0 && childEntry.isFile()); --index) {
        }
        return index + 1;
    }

    private static int getTmpDirectoryIndex(DefaultMutableTreeNode directoryNode, String name) {
        FileEntry childEntry;
        DefaultMutableTreeNode childNode;
        Object object;
        int index;
        for (index = 0; !(index >= directoryNode.getChildCount() || (object = directoryNode.getChildAt(index)) instanceof DefaultMutableTreeNode && (object = (childNode = (DefaultMutableTreeNode)object).getUserObject()) instanceof FileEntry && ((childEntry = (FileEntry)object).getName().compareToIgnoreCase(name) > 0 || childEntry.isFile())); ++index) {
        }
        return index;
    }

    private static void rmNode(DefaultMutableTreeNode directoryNode, DeviceFileExplorerEditor editor, String name) {
        FileEntry directoryEntry;
        Object object;
        block6: {
            block5: {
                object = directoryNode.getUserObject();
                if (!(object instanceof FileEntry)) break block5;
                directoryEntry = (FileEntry)object;
                object = editor.fileTree.getModel();
                if (object instanceof DefaultTreeModel) break block6;
            }
            return;
        }
        DefaultTreeModel model = (DefaultTreeModel)object;
        if (!directoryEntry.isSearchedChildren()) {
            FileNodeBuilder.uploadChildNode(directoryNode, editor.device);
        }
        for (int index = directoryNode.getChildCount() - 1; index >= 0; --index) {
            FileEntry childEntry;
            DefaultMutableTreeNode childNode;
            Object object2 = directoryNode.getChildAt(index);
            if (!(object2 instanceof DefaultMutableTreeNode) || !((object2 = (childNode = (DefaultMutableTreeNode)object2).getUserObject()) instanceof FileEntry) || !(childEntry = (FileEntry)object2).getName().equals(name)) continue;
            UIUtils.invokeInDispatchThread(() -> model.removeNodeFromParent(childNode));
            TreeOption.refreshUI(editor);
            break;
        }
    }
}

