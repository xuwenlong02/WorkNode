/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.ui.JBPopupMenu
 *  com.intellij.openapi.util.Pair
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.Icons;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.NewOhosDeviceEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.FileDownloadOption;
import com.huawei.deveco.debugger.explorer.ui.FileNodeBuilder;
import com.huawei.deveco.debugger.explorer.ui.ListenerBuilder;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import com.huawei.deveco.debugger.explorer.ui.columntree.ColumnTreeUI;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.ui.JBPopupMenu;
import com.intellij.openapi.util.Pair;
import java.awt.Cursor;
import java.awt.Point;
import java.awt.Rectangle;
import java.awt.event.MouseEvent;
import java.util.ArrayList;
import java.util.List;
import javax.swing.JComponent;
import javax.swing.JMenu;
import javax.swing.JMenuItem;
import javax.swing.JPopupMenu;
import javax.swing.JTree;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeModel;
import javax.swing.tree.TreeNode;
import javax.swing.tree.TreePath;

public class MouseOption {
    private static final Logger LOG = Logger.getInstance(MouseOption.class);

    protected static void mouseEvent(DeviceFileExplorerEditor editor, MouseEvent event, JComponent component) {
        Object object;
        if (UIUtils.getTreeExpand(editor.project)) {
            UIUtils.setTreeExpand(editor.project, false);
            return;
        }
        int row = editor.fileTree.getClosestRowForLocation(event.getX(), event.getY());
        if (row < 0 || editor.device == null) {
            return;
        }
        TreePath selectPath = editor.fileTree.getPathForRow(row);
        if (selectPath == null || !((object = selectPath.getLastPathComponent()) instanceof DefaultMutableTreeNode)) {
            return;
        }
        DefaultMutableTreeNode clickNode = (DefaultMutableTreeNode)object;
        if (MouseOption.checkAndDoLink(editor, clickNode, editor.fileTree, event, editor.device)) {
            return;
        }
        if (UIUtils.isRightMouseButton(event) && !editor.fileTree.getSelectionModel().isRowSelected(row)) {
            editor.fileTree.setSelectionRow(row);
        }
        ArrayList<DefaultMutableTreeNode> selectedNodes = new ArrayList<DefaultMutableTreeNode>();
        for (TreePath selectionPath : editor.fileTree.getSelectionModel().getSelectionPaths()) {
            Object object2 = selectionPath.getLastPathComponent();
            if (!(object2 instanceof DefaultMutableTreeNode)) continue;
            DefaultMutableTreeNode selectNode = (DefaultMutableTreeNode)object2;
            selectedNodes.add(selectNode);
        }
        if (event.getClickCount() == 2) {
            MouseOption.doubleClickOperate(clickNode, editor);
        }
        if (UIUtils.isRightMouseButton(event)) {
            MouseOption.showMenu(event.getPoint(), clickNode, component, editor, selectedNodes);
        }
    }

    private static boolean checkAndDoLink(DeviceFileExplorerEditor editor, DefaultMutableTreeNode rowNode, JTree tree, MouseEvent e, DeviceEntry device) {
        LinkInfo linkInfo = MouseOption.getLinkInfo(editor, tree, e);
        if (linkInfo == null) {
            return false;
        }
        if (linkInfo.isOutOfBounds) {
            return true;
        }
        UIUtils.runInSingleThreadPool(() -> MouseOption.expandPath("/mnt/data/100/media_fuse/Photo", tree, device));
        return true;
    }

    protected static void mouseMoved(DeviceFileExplorerEditor editor, MouseEvent event) {
        LinkInfo linkInfo = MouseOption.getLinkInfo(editor, editor.fileTree, event);
        if (linkInfo == null) {
            editor.fileTree.setCursor(Cursor.getDefaultCursor());
            return;
        }
        if (linkInfo.isOutOfBounds) {
            editor.fileTree.setCursor(Cursor.getDefaultCursor());
            return;
        }
        editor.fileTree.setCursor(Cursor.getPredefinedCursor(12));
    }

    private static LinkInfo getLinkInfo(DeviceFileExplorerEditor editor, JTree tree, MouseEvent e) {
        int width;
        boolean isOutOfBounds;
        FileEntry fileEntry;
        DefaultMutableTreeNode node;
        Object object;
        int row = tree.getClosestRowForLocation(e.getX(), e.getY());
        if (row < 0) {
            return null;
        }
        TreePath path = tree.getPathForRow(row);
        if (!(path != null && (object = path.getLastPathComponent()) instanceof DefaultMutableTreeNode && (object = (node = (DefaultMutableTreeNode)object).getUserObject()) instanceof FileEntry && (fileEntry = (FileEntry)object).isUseHyperLink())) {
            return null;
        }
        Rectangle bounds = tree.getRowBounds(row);
        int x = e.getX() - bounds.x;
        boolean bl = isOutOfBounds = x > (width = ColumnTreeUI.getTreeColumnWidth(editor.table) - bounds.x);
        if (isOutOfBounds) {
            return new LinkInfo(fileEntry, true);
        }
        Pair<Integer, Integer> linkLocation = editor.nameCellRenderer.getLinkLocation();
        if (linkLocation == null || x < (Integer)linkLocation.getFirst() || x > (Integer)linkLocation.getSecond()) {
            return new LinkInfo(fileEntry, true);
        }
        return new LinkInfo(fileEntry, false);
    }

    private static void doubleClickOperate(DefaultMutableTreeNode node, DeviceFileExplorerEditor editor) {
        FileEntry fileEntry;
        Object object = node.getUserObject();
        if (object instanceof FileEntry && (fileEntry = (FileEntry)object).isFile()) {
            FileDownloadOption.openFile(editor, fileEntry);
        }
    }

    private static void showMenu(Point point, DefaultMutableTreeNode node, JComponent component, DeviceFileExplorerEditor editor, List<DefaultMutableTreeNode> selectedNodes) {
        FileEntry entry;
        Object object;
        block9: {
            block8: {
                object = node.getUserObject();
                if (!(object instanceof FileEntry)) break block8;
                entry = (FileEntry)object;
                object = editor.fileTree.getModel();
                if (object instanceof DefaultTreeModel) break block9;
            }
            return;
        }
        DefaultTreeModel model = (DefaultTreeModel)object;
        JMenu newMenu = new JMenu(ExplorerMessageBundle.message("new.option", new Object[0]));
        JMenuItem newFile = new JMenuItem(ExplorerMessageBundle.message("new.file", new Object[0]), Icons.NEW_FILE);
        JMenuItem newDirectory = new JMenuItem(ExplorerMessageBundle.message("new.directory", new Object[0]), Icons.NEW_FOLDER);
        newMenu.add(newFile);
        newMenu.add(newDirectory);
        newFile.addActionListener(ListenerBuilder.getNewFileListener(editor, node));
        newDirectory.addActionListener(ListenerBuilder.getNewDirectoryListener(editor, node));
        JMenuItem openFile = new JMenuItem(ExplorerMessageBundle.message("open.file", new Object[0]), Icons.OPEN);
        openFile.addActionListener(ListenerBuilder.getOpenFileListener(editor, entry));
        JMenuItem saveAs = new JMenuItem(ExplorerMessageBundle.message("save.file", new Object[0]), Icons.SAVE);
        saveAs.addActionListener(ListenerBuilder.getSaveListener(editor, selectedNodes));
        if (editor.device.isSandboxView() && !(editor.device instanceof NewOhosDeviceEntry)) {
            saveAs.setEnabled(false);
        }
        String path = entry.getPath();
        JMenuItem upload = new JMenuItem(ExplorerMessageBundle.message("upload.file", new Object[0]), Icons.UPLOAD);
        upload.addActionListener(ListenerBuilder.getUploadListener(editor, entry, node));
        JMenuItem delete = new JMenuItem(ExplorerMessageBundle.message("delete.file", new Object[0]), Icons.DELETE);
        delete.addActionListener(ListenerBuilder.getDeleteListener(editor, selectedNodes, model));
        JMenuItem synchronize = new JMenuItem(ExplorerMessageBundle.message("synchronize.file", new Object[0]), Icons.REFRESH);
        synchronize.addActionListener(ListenerBuilder.getSynchronizeListener(editor, node));
        JMenuItem copyPath = new JMenuItem(ExplorerMessageBundle.message("copy.path", new Object[0]), Icons.COPY);
        copyPath.addActionListener(ListenerBuilder.getCopyPathListener(path));
        JMenuItem favorite = new JMenuItem(ExplorerMessageBundle.message("menu.favorite.path", new Object[0]), Icons.FAVORITE);
        favorite.addActionListener(actionEvent -> editor.favoriteHistoryField.addFavorite(path));
        JPopupMenuBuilder builder = new JPopupMenuBuilder((JPopupMenu)new JBPopupMenu());
        if (selectedNodes.size() > 1) {
            builder.add(saveAs).add(delete).build().show(component, point.x, point.y);
            return;
        }
        if (entry.isFile()) {
            builder.add(openFile);
        } else {
            builder.add(newMenu).addSeparator().add(upload);
        }
        builder.add(saveAs).add(delete).addSeparator().add(synchronize).add(copyPath);
        if (!editor.device.isSandboxView()) {
            builder.add(favorite);
        }
        builder.build().show(component, point.x, point.y);
    }

    public static boolean expandPath(String path, JTree tree, DeviceEntry deviceEntry) {
        FileEntry fileEntry;
        DefaultMutableTreeNode node;
        Object object;
        Object object2 = tree.getModel().getRoot();
        if (!(object2 instanceof DefaultMutableTreeNode)) {
            return false;
        }
        DefaultMutableTreeNode root = (DefaultMutableTreeNode)object2;
        TreePath selectionPath = tree.getSelectionPath();
        if (selectionPath != null && (object = selectionPath.getLastPathComponent()) instanceof DefaultMutableTreeNode && (object = (node = (DefaultMutableTreeNode)object).getUserObject()) instanceof FileEntry && (fileEntry = (FileEntry)object).getPath().equals(path)) {
            UIUtils.runSyncInUIThread(() -> {
                tree.expandPath(selectionPath);
                tree.scrollPathToVisible(selectionPath);
            });
            return true;
        }
        return MouseOption.searchPathChild(path, tree, root, deviceEntry);
    }

    private static boolean searchPathChild(String path, JTree tree, DefaultMutableTreeNode node, DeviceEntry device) {
        if (Thread.currentThread().isInterrupted()) {
            return false;
        }
        for (int i = 0; i < node.getChildCount(); ++i) {
            FileEntry childEntry;
            DefaultMutableTreeNode child;
            Object object;
            if (Thread.currentThread().isInterrupted()) {
                return false;
            }
            TreeNode treeNode = node.getChildAt(i);
            if (!(treeNode instanceof DefaultMutableTreeNode) || !((object = (child = (DefaultMutableTreeNode)treeNode).getUserObject()) instanceof FileEntry) || !path.equals((childEntry = (FileEntry)object).getPath()) && !path.startsWith(childEntry.getPath() + "/")) continue;
            return MouseOption.buildAndExpandPath(path, tree, child, childEntry, device);
        }
        return false;
    }

    private static boolean buildAndExpandPath(String path, JTree tree, DefaultMutableTreeNode node, FileEntry entry, DeviceEntry device) {
        if (Thread.currentThread().isInterrupted()) {
            return false;
        }
        if (!entry.isFile() && !entry.isSearchedChildren()) {
            List<FileEntry> fileEntries = device.getFileList(entry);
            UIUtils.runSyncInUIThread(() -> FileNodeBuilder.uploadChildNode(node, fileEntries));
        }
        UIUtils.runSyncInUIThread(() -> {
            TreePath treePath = new TreePath(node.getPath());
            if (!entry.isFile()) {
                tree.expandPath(treePath);
            }
            tree.setSelectionPath(treePath);
            tree.scrollPathToVisible(treePath);
        });
        if (!entry.getPath().equals(path)) {
            return MouseOption.searchPathChild(path, tree, node, device);
        }
        return true;
    }

    private record LinkInfo(FileEntry fileEntry, boolean isOutOfBounds) {
    }

    private static class JPopupMenuBuilder {
        private final JPopupMenu popupMenu;

        private JPopupMenuBuilder(JPopupMenu popupMenu) {
            this.popupMenu = popupMenu;
        }

        private JPopupMenuBuilder add(JMenuItem menuItem) {
            this.popupMenu.add(menuItem);
            return this;
        }

        private JPopupMenuBuilder addSeparator() {
            this.popupMenu.addSeparator();
            return this;
        }

        private JPopupMenu build() {
            return this.popupMenu;
        }
    }
}

