/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.CommandBuilder;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileInfo;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.TreeOption;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeModel;
import javax.swing.tree.TreeModel;
import javax.swing.tree.TreeNode;
import javax.swing.tree.TreePath;

public class LinkNodeRefreshOption {
    private static final int MAX_DEPTH = 10;

    protected static void queryChildNodeSymbolicLinks(DefaultMutableTreeNode node, DeviceFileExplorerEditor editor) {
        UIUtils.anSyncExecutor(() -> {
            Object patt0$temp;
            ArrayList<DefaultMutableTreeNode> linkNodes = new ArrayList<DefaultMutableTreeNode>();
            for (int i = 0; i < node.getChildCount(); ++i) {
                FileEntry fileEntry;
                DefaultMutableTreeNode linkNode;
                Object patt1$temp;
                patt0$temp = node.getChildAt(i);
                if (!(patt0$temp instanceof DefaultMutableTreeNode) || !((patt1$temp = (linkNode = (DefaultMutableTreeNode)patt0$temp).getUserObject()) instanceof FileEntry) || !(fileEntry = (FileEntry)patt1$temp).isLink() || fileEntry.isQueriedSymbolicLink()) continue;
                linkNodes.add(linkNode);
            }
            if (linkNodes.isEmpty()) {
                return;
            }
            for (DefaultMutableTreeNode tmpNode : linkNodes) {
                patt0$temp = tmpNode.getUserObject();
                if (!(patt0$temp instanceof FileEntry)) continue;
                FileEntry tmpEntry = (FileEntry)patt0$temp;
                LinkNodeRefreshOption.querySymbolicLinks(tmpNode, editor, tmpEntry, 1);
            }
            UIUtils.invokeInDispatchThread(() -> TreeOption.refreshUI(editor));
        });
    }

    private static void querySymbolicLinks(DefaultMutableTreeNode node, DeviceFileExplorerEditor editor, FileEntry file, int depth) {
        DeviceEntry device = editor.device;
        Object object = node.getUserObject();
        if (!(object instanceof FileEntry)) {
            return;
        }
        FileEntry fileEntry = (FileEntry)object;
        if (fileEntry.isQueriedSymbolicLink() || fileEntry.getExtraInfo() == null || fileEntry.getExtraInfo().isEmpty()) {
            return;
        }
        String linkPath = fileEntry.getExtraInfo().substring("->".length()).trim();
        CommandBuilder builder = device.getCommandBuilder();
        if (builder == null) {
            return;
        }
        Optional<List<String>> resultList = device.execShellCommand(builder.queryLink(linkPath));
        if (resultList.isEmpty() || resultList.get().isEmpty() || resultList.get().getFirst().contains("No such file or directory") || depth > 10) {
            file.setPath(linkPath);
            node.setUserObject(file);
            file.setIsQueriedSymbolicLink(true);
            return;
        }
        for (String hdcResult : resultList.get()) {
            List<String> fileInfoList = Util.getSubstrings(hdcResult);
            if (fileInfoList.size() < 8 || !linkPath.equals(fileInfoList.get(FileInfo.NAME.getIndex()))) continue;
            LinkNodeRefreshOption.repaintSymbolicLinkNode(hdcResult, file, node, editor, depth);
            return;
        }
    }

    private static void repaintSymbolicLinkNode(String hdcResult, FileEntry file, DefaultMutableTreeNode node, DeviceFileExplorerEditor editor, int depth) {
        TreeNode treeNode;
        DefaultTreeModel treeModel;
        List<String> fileInfoList;
        block9: {
            block8: {
                fileInfoList = Util.getSubstrings(hdcResult);
                TreeModel treeModel2 = editor.fileTree.getModel();
                if (!(treeModel2 instanceof DefaultTreeModel)) break block8;
                treeModel = (DefaultTreeModel)treeModel2;
                if (fileInfoList.size() >= 8) break block9;
            }
            return;
        }
        String linkPath = fileInfoList.get(FileInfo.NAME.getIndex());
        if (hdcResult.startsWith("l")) {
            UIUtils.invokeInDispatchThread(() -> node.setUserObject(new FileEntry(hdcResult, linkPath, true, true)));
            LinkNodeRefreshOption.querySymbolicLinks(node, editor, file, depth + 1);
            return;
        }
        if (hdcResult.startsWith("d") && (treeNode = node.getParent()) instanceof DefaultMutableTreeNode) {
            DefaultMutableTreeNode parent = (DefaultMutableTreeNode)treeNode;
            UIUtils.invokeInDispatchThread(() -> {
                treeModel.removeNodeFromParent(node);
                file.setIsFile(false);
                file.setPath(linkPath);
                node.setUserObject(file);
            });
            LinkNodeRefreshOption.updateLinkDirectory(parent, treeModel, node);
            if (parent.getChildCount() == 1) {
                UIUtils.invokeInDispatchThread(() -> editor.fileTree.expandPath(new TreePath(parent.getPath())));
            }
        } else {
            file.setPath(linkPath);
            UIUtils.invokeInDispatchThread(() -> node.setUserObject(file));
        }
        file.setIsQueriedSymbolicLink(true);
    }

    private static void updateLinkDirectory(DefaultMutableTreeNode parent, DefaultTreeModel treeModel, DefaultMutableTreeNode node) {
        Object object = node.getUserObject();
        if (!(object instanceof FileEntry)) {
            return;
        }
        FileEntry fileEntry = (FileEntry)object;
        UIUtils.invokeInDispatchThread(() -> {
            if (parent.getChildCount() == 0) {
                parent.add(node);
            }
        });
        for (int i = 0; i < parent.getChildCount(); ++i) {
            FileEntry tmpFile;
            DefaultMutableTreeNode childNode;
            Object object2 = parent.getChildAt(i);
            if (!(object2 instanceof DefaultMutableTreeNode) || !((object2 = (childNode = (DefaultMutableTreeNode)object2).getUserObject()) instanceof FileEntry) || (tmpFile = (FileEntry)object2).getName().compareToIgnoreCase(fileEntry.getName()) <= 0 && i != parent.getChildCount() - 1 && !tmpFile.isFile()) continue;
            int finalIndex = i;
            UIUtils.invokeInDispatchThread(() -> treeModel.insertNodeInto(node, parent, finalIndex));
            return;
        }
    }
}

