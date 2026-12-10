/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.ui.Messages
 *  org.jetbrains.annotations.NotNull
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
import com.intellij.notification.NotificationType;
import com.intellij.openapi.ui.Messages;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeModel;
import javax.swing.tree.TreeModel;
import javax.swing.tree.TreeNode;
import javax.swing.tree.TreePath;
import org.jetbrains.annotations.NotNull;

public class SimpleFileOption {
    public static void deleteOption(DeviceFileExplorerEditor editor, List<DefaultMutableTreeNode> nodes, DefaultTreeModel model) {
        if (nodes.isEmpty()) {
            return;
        }
        if (nodes.size() == 1) {
            SimpleFileOption.deleteSingleFile(editor, nodes.getFirst(), model);
            return;
        }
        int opt = Messages.showOkCancelDialog((String)String.format(Locale.ENGLISH, ExplorerMessageBundle.message("delete.multi.file.info", new Object[0]), nodes.size()), (String)ExplorerMessageBundle.message("delete", new Object[0]), (String)ExplorerMessageBundle.message("yes", new Object[0]), (String)ExplorerMessageBundle.message("no", new Object[0]), null);
        DeviceEntry device = editor.device;
        if (opt != 0 || device == null) {
            return;
        }
        UIUtils.anSyncExecutor(() -> {
            if (UIUtils.isBusy(editor)) {
                return;
            }
            editor.progressPanel.setVisible(true);
            editor.cancelButton.setVisible(false);
            editor.progressBar.setIndeterminate(true);
            HashMap<String, String> result = new HashMap<String, String>();
            nodes.sort((node1, node2) -> node1.getDepth() - node2.getDepth());
            for (DefaultMutableTreeNode node : nodes) {
                Object patt0$temp = node.getUserObject();
                if (!(patt0$temp instanceof FileEntry)) continue;
                FileEntry fileEntry = (FileEntry)patt0$temp;
                String path = fileEntry.getPath();
                List<String> infos = device.deleteOneFileInMulti(path, fileEntry.isFile());
                if (infos.isEmpty()) {
                    FileRefreshOption.doRefresh(editor, node, new AtomicBoolean(false));
                    continue;
                }
                result.put(path, infos.getFirst());
            }
            editor.cancelButton.setVisible(true);
            editor.progressPanel.setVisible(false);
            if (!result.isEmpty()) {
                String notificationMessage = SimpleFileOption.getFailMessage(result);
                UIUtils.notify(notificationMessage, editor.project, NotificationType.WARNING);
            }
        });
        TreeOption.refreshUI(editor);
    }

    private static String getFailMessage(Map<String, String> infos) {
        StringBuilder result = new StringBuilder();
        String pre = ExplorerMessageBundle.message("delete.multi.file.fail", new Object[0]);
        result.append(pre);
        infos.entrySet().stream().sorted(Map.Entry.comparingByKey()).forEach(entry -> result.append("<br>").append((String)entry.getKey()).append(": ").append((String)entry.getValue()));
        return result.toString();
    }

    private static void deleteSingleFile(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node, DefaultTreeModel model) {
        FileEntry fileEntry;
        block5: {
            block4: {
                Object object = node.getUserObject();
                if (!(object instanceof FileEntry)) break block4;
                fileEntry = (FileEntry)object;
                if (!UIUtils.isBusy(editor)) break block5;
            }
            return;
        }
        int opt = Messages.showOkCancelDialog((String)String.format(Locale.ENGLISH, ExplorerMessageBundle.message("delete.file.info", new Object[0]), fileEntry.getName()), (String)ExplorerMessageBundle.message("delete", new Object[0]), (String)ExplorerMessageBundle.message("yes", new Object[0]), (String)ExplorerMessageBundle.message("no", new Object[0]), null);
        DeviceEntry device = editor.device;
        if (opt != 0 || device == null) {
            return;
        }
        UIUtils.anSyncExecutor(() -> {
            String path = fileEntry.getPath();
            editor.progressPanel.setVisible(true);
            editor.cancelButton.setVisible(false);
            editor.progressBar.setIndeterminate(true);
            Optional<List<String>> deleteResult = device.delete(path, fileEntry.isFile());
            editor.cancelButton.setVisible(true);
            editor.progressPanel.setVisible(false);
            if (deleteResult.isEmpty()) {
                FileRefreshOption.doRefresh(editor, node, new AtomicBoolean(false));
                return;
            }
            UIUtils.infoNotify(deleteResult.get(), editor.project);
            if (!TreeOption.isNodeExist(node, device, fileEntry.getName(), fileEntry.getType())) {
                UIUtils.invokeInDispatchThread(() -> model.removeNodeFromParent(node));
                TreeOption.refreshUI(editor);
            }
        });
    }

    protected static void createOption(DeviceFileExplorerEditor editor, @NotNull DefaultMutableTreeNode node, boolean isFile) {
        String initName;
        Object object;
        if (node == null) {
            SimpleFileOption.$$$reportNull$$$0(0);
        }
        if (!((object = node.getUserObject()) instanceof FileEntry)) {
            return;
        }
        FileEntry entry = (FileEntry)object;
        String dialog = isFile ? ExplorerMessageBundle.message("create.file", new Object[0]) : ExplorerMessageBundle.message("create.directory", new Object[0]);
        String type = Util.getFileTypeInfo(isFile);
        String string = initName = isFile ? ExplorerMessageBundle.message("new.file.name", new Object[0]) : ExplorerMessageBundle.message("new.directory.name", new Object[0]);
        if (!entry.isSearchedChildren()) {
            FileNodeBuilder.uploadChildNode(node, editor.device);
        }
        UIUtils.runInSingleThreadPool(() -> {
            AtomicReference<String> fileName = new AtomicReference<String>();
            do {
                UIUtils.runSyncInUIThread(() -> fileName.set(Messages.showInputDialog((String)dialog, (String)ExplorerMessageBundle.message("input.name", new Object[0]), null, (String)(fileName.get() == null ? initName : (String)fileName.get()), null)));
                if (fileName.get() == null) {
                    return;
                }
                fileName.set(((String)fileName.get()).trim());
            } while (SimpleFileOption.checkExist(node, editor, (String)fileName.get(), type) || !Util.checkFileName((String)fileName.get(), type, ExplorerMessageBundle.message("create.option", new Object[0])));
            SimpleFileOption.doCreate(isFile, editor, entry, (String)fileName.get(), node);
        });
    }

    private static void doCreate(boolean isFile, DeviceFileExplorerEditor editor, FileEntry entry, String fileName, DefaultMutableTreeNode node) {
        Optional<List<String>> newFileResult;
        Optional<List<String>> optional = newFileResult = isFile ? editor.device.newFile(entry.getPath(), fileName) : editor.device.newDirectory(entry.getPath(), fileName);
        if (newFileResult.isEmpty()) {
            return;
        }
        UIUtils.infoNotify(newFileResult.get(), editor.project);
        List<FileEntry> fileEntries = editor.device.getFileList(entry);
        if (fileEntries.isEmpty()) {
            return;
        }
        UIUtils.runSyncInUIThread(() -> {
            int index = 0;
            for (FileEntry newFileEntry : fileEntries) {
                TreeModel patt0$temp;
                if (newFileEntry.getName().equals(fileName) && (patt0$temp = editor.fileTree.getModel()) instanceof DefaultTreeModel) {
                    DefaultTreeModel model = (DefaultTreeModel)patt0$temp;
                    DefaultMutableTreeNode newNode = new DefaultMutableTreeNode(newFileEntry);
                    model.insertNodeInto(newNode, node, index);
                    break;
                }
                ++index;
            }
            editor.fileTree.expandPath(new TreePath(node.getPath()));
            TreeOption.refreshUI(editor);
        });
    }

    private static boolean checkExist(DefaultMutableTreeNode node, DeviceFileExplorerEditor editor, String fileName, String type) {
        TreeNode treeNode;
        boolean isExist = false;
        if (node.getChildCount() > 0 && (treeNode = node.getChildAt(0)) instanceof DefaultMutableTreeNode) {
            DefaultMutableTreeNode childNode = (DefaultMutableTreeNode)treeNode;
            isExist = TreeOption.isNodeExist(childNode, editor.device, fileName);
        }
        if (isExist) {
            String existInfo = String.format(Locale.ENGLISH, ExplorerMessageBundle.message("file.exist.info", new Object[0]), type, fileName);
            UIUtils.runSyncInUIThread(() -> Messages.showErrorDialog((String)existInfo, (String)ExplorerMessageBundle.message("error", new Object[0])));
            return true;
        }
        return false;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "node", "com/huawei/deveco/debugger/explorer/ui/SimpleFileOption", "createOption"));
    }
}

