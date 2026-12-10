/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.FileNodeBuilder;
import com.huawei.deveco.debugger.explorer.ui.TreeOption;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import java.awt.event.ActionListener;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeModel;
import javax.swing.tree.TreeModel;

public class FileRefreshOption {
    public static void synchronizeOption(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node) {
        UIUtils.anSyncExecutor(() -> {
            if (UIUtils.isBusy(editor)) {
                return;
            }
            editor.progressPanel.setVisible(true);
            editor.progressBar.setIndeterminate(true);
            AtomicBoolean shouldCancel = new AtomicBoolean(false);
            ActionListener actionListener = event -> shouldCancel.set(true);
            editor.cancelButton.addActionListener(actionListener);
            FileRefreshOption.doRefresh(editor, node, shouldCancel);
            editor.cancelButton.removeActionListener(actionListener);
            editor.progressPanel.setVisible(false);
        });
    }

    protected static void doRefresh(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node, AtomicBoolean shouldCancel) {
        DefaultTreeModel model;
        Object object;
        block7: {
            block6: {
                object = editor.fileTree.getModel();
                if (!(object instanceof DefaultTreeModel)) break block6;
                model = (DefaultTreeModel)object;
                object = node.getUserObject();
                if (object instanceof FileEntry) break block7;
            }
            return;
        }
        FileEntry entry = (FileEntry)object;
        boolean isExist = FileRefreshOption.checkNodeExist(editor, node, entry, model);
        if (!isExist) {
            TreeOption.refreshUI(editor);
            editor.devicePanel.updateUI();
        } else if (!entry.isFile()) {
            FileRefreshOption.refresh(editor, node, shouldCancel);
        }
    }

    private static boolean checkNodeExist(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node, FileEntry entry, DefaultTreeModel model) {
        if (!TreeOption.isNodeExistAndRefreshNode(node, editor.device, entry, null)) {
            UIUtils.invokeInDispatchThread(() -> model.removeNodeFromParent(node));
            return false;
        }
        return true;
    }

    protected static void refresh(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node, AtomicBoolean shouldCancel) {
        DefaultTreeModel model;
        Object object;
        block5: {
            block4: {
                object = editor.fileTree.getModel();
                if (!(object instanceof DefaultTreeModel)) break block4;
                model = (DefaultTreeModel)object;
                object = node.getUserObject();
                if (object instanceof FileEntry) break block5;
            }
            return;
        }
        FileEntry entry = (FileEntry)object;
        if (!entry.isFile()) {
            FileRefreshOption.refreshNode(node, editor, model);
        }
        FileRefreshOption.refreshChild(editor, node, shouldCancel);
    }

    private static void refreshChild(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node, AtomicBoolean shouldCancel) {
        for (int i = 0; i < node.getChildCount(); ++i) {
            DefaultMutableTreeNode childNode;
            Object object = node.getChildAt(i);
            if (!(object instanceof DefaultMutableTreeNode) || !((object = (childNode = (DefaultMutableTreeNode)object).getUserObject()) instanceof FileEntry)) continue;
            FileEntry fileEntry = (FileEntry)object;
            if (fileEntry.isSearchedChildren()) {
                FileRefreshOption.refresh(editor, childNode, shouldCancel);
            }
            if (fileEntry.isFile() || shouldCancel.get()) break;
        }
    }

    private static void refreshNode(DefaultMutableTreeNode node, DeviceFileExplorerEditor editor, DefaultTreeModel model) {
        Object object = node.getUserObject();
        if (!(object instanceof FileEntry)) {
            return;
        }
        FileEntry entry = (FileEntry)object;
        if (!entry.isSearchedChildren()) {
            FileNodeBuilder.uploadChildNode(node, editor.device);
            TreeOption.refreshUI(editor);
            return;
        }
        List<FileEntry> fileEntryList = editor.device.getFileList(entry);
        int count = node.getChildCount();
        for (int i = count - 1; i >= 0; --i) {
            FileEntry tmpEntry;
            DefaultMutableTreeNode chileNode;
            Object object2 = node.getChildAt(i);
            if (!(object2 instanceof DefaultMutableTreeNode) || !((object2 = (chileNode = (DefaultMutableTreeNode)object2).getUserObject()) instanceof FileEntry) || TreeOption.isNodeExistAndRefreshNode(chileNode, editor.device, tmpEntry = (FileEntry)object2, fileEntryList)) continue;
            UIUtils.invokeInDispatchThread(() -> model.removeNodeFromParent(chileNode));
        }
        int afterDeleteCount = node.getChildCount();
        if (!fileEntryList.isEmpty()) {
            FileRefreshOption.refreshNewNode(fileEntryList, node, editor);
        }
        if (count != afterDeleteCount || afterDeleteCount != node.getChildCount()) {
            TreeOption.refreshUI(editor);
        }
    }

    private static void refreshNewNode(List<FileEntry> fileEntryList, DefaultMutableTreeNode node, DeviceFileExplorerEditor editor) {
        TreeModel treeModel = editor.fileTree.getModel();
        if (!(treeModel instanceof DefaultTreeModel)) {
            return;
        }
        DefaultTreeModel model = (DefaultTreeModel)treeModel;
        int count = node.getChildCount();
        if (count == 0) {
            int index = 0;
            for (FileEntry fileEntry : fileEntryList) {
                DefaultMutableTreeNode newNode = new DefaultMutableTreeNode(fileEntry);
                int finalIndex = index++;
                UIUtils.invokeInDispatchThread(() -> model.insertNodeInto(newNode, node, finalIndex));
            }
            return;
        }
        for (FileEntry fileEntry : fileEntryList) {
            DefaultMutableTreeNode newNode = new DefaultMutableTreeNode(fileEntry);
            count = node.getChildCount();
            for (int i = 0; i < count && !FileRefreshOption.updateDirectory(newNode, node, i, model); ++i) {
            }
        }
    }

    private static boolean updateDirectory(DefaultMutableTreeNode newNode, DefaultMutableTreeNode parent, int index, DefaultTreeModel model) {
        DefaultMutableTreeNode tmpNode;
        Object object = newNode.getUserObject();
        if (!(object instanceof FileEntry)) {
            return false;
        }
        FileEntry fileEntry = (FileEntry)object;
        if (fileEntry.isFile()) {
            return FileRefreshOption.updateFile(newNode, parent, index, model);
        }
        Object object2 = parent.getChildAt(index);
        if (!(object2 instanceof DefaultMutableTreeNode) || !((object2 = (tmpNode = (DefaultMutableTreeNode)object2).getUserObject()) instanceof FileEntry)) {
            return false;
        }
        FileEntry tmpDirectory = (FileEntry)object2;
        String fileName = tmpDirectory.getName();
        if (fileName.equals(fileEntry.getName())) {
            return true;
        }
        if (fileEntry.getName().compareToIgnoreCase(fileName) < 0 || tmpDirectory.isFile()) {
            UIUtils.invokeInDispatchThread(() -> model.insertNodeInto(newNode, parent, index));
            return true;
        }
        if (fileEntry.getName().compareToIgnoreCase(fileName) > 0 && index == parent.getChildCount() - 1) {
            UIUtils.invokeInDispatchThread(() -> model.insertNodeInto(newNode, parent, index + 1));
            return true;
        }
        return false;
    }

    private static boolean updateFile(DefaultMutableTreeNode newNode, DefaultMutableTreeNode parent, int index, DefaultTreeModel model) {
        DefaultMutableTreeNode tmpNode;
        Object object = newNode.getUserObject();
        if (!(object instanceof FileEntry)) {
            return false;
        }
        FileEntry fileEntry = (FileEntry)object;
        int count = parent.getChildCount();
        Object object2 = parent.getChildAt(count - 1 - index);
        if (!(object2 instanceof DefaultMutableTreeNode) || !((object2 = (tmpNode = (DefaultMutableTreeNode)object2).getUserObject()) instanceof FileEntry)) {
            return false;
        }
        FileEntry tmpFile = (FileEntry)object2;
        String fileName = tmpFile.getName();
        if (fileName.equals(fileEntry.getName())) {
            return true;
        }
        if (fileEntry.getName().compareToIgnoreCase(fileName) > 0 || !tmpFile.isFile()) {
            UIUtils.invokeInDispatchThread(() -> model.insertNodeInto(newNode, parent, count - index));
            return true;
        }
        if (fileEntry.getName().compareToIgnoreCase(fileName) < 0 && index == count - 1) {
            UIUtils.invokeInDispatchThread(() -> model.insertNodeInto(newNode, parent, 0));
            return true;
        }
        return false;
    }
}

