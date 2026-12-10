/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.DeviceOption;
import com.huawei.deveco.debugger.explorer.ui.FileDownloadOption;
import com.huawei.deveco.debugger.explorer.ui.FileNodeBuilder;
import com.huawei.deveco.debugger.explorer.ui.FileRefreshOption;
import com.huawei.deveco.debugger.explorer.ui.FileUploadOption;
import com.huawei.deveco.debugger.explorer.ui.LinkNodeRefreshOption;
import com.huawei.deveco.debugger.explorer.ui.MouseOption;
import com.huawei.deveco.debugger.explorer.ui.SimpleFileOption;
import com.huawei.deveco.debugger.explorer.ui.TreeOption;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import java.awt.Toolkit;
import java.awt.datatransfer.StringSelection;
import java.awt.event.ActionListener;
import java.awt.event.ComponentAdapter;
import java.awt.event.ComponentEvent;
import java.awt.event.KeyAdapter;
import java.awt.event.KeyEvent;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.util.List;
import javax.swing.JComboBox;
import javax.swing.event.TreeExpansionEvent;
import javax.swing.event.TreeSelectionListener;
import javax.swing.event.TreeWillExpandListener;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeModel;
import javax.swing.tree.TreeModel;
import javax.swing.tree.TreePath;

public class ListenerBuilder {
    public static ActionListener getDeviceSelectListener(DeviceFileExplorerEditor editor) {
        return event -> DeviceOption.deviceSelectOption(editor);
    }

    public static ActionListener getOpenFileListener(DeviceFileExplorerEditor editor, FileEntry entry) {
        return event -> FileDownloadOption.openFile(editor, entry);
    }

    public static ActionListener getSaveListener(DeviceFileExplorerEditor editor, List<DefaultMutableTreeNode> nodes) {
        return event -> FileDownloadOption.saveOption(editor, nodes);
    }

    public static ActionListener getUploadListener(DeviceFileExplorerEditor editor, FileEntry entry, DefaultMutableTreeNode node) {
        return event -> FileUploadOption.uploadOption(editor, entry, node);
    }

    public static ActionListener getDeleteListener(DeviceFileExplorerEditor editor, List<DefaultMutableTreeNode> nodes, DefaultTreeModel model) {
        return event -> SimpleFileOption.deleteOption(editor, nodes, model);
    }

    private static ActionListener getNewListener(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node, boolean isFile) {
        return event -> SimpleFileOption.createOption(editor, node, isFile);
    }

    public static ActionListener getNewFileListener(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node) {
        return ListenerBuilder.getNewListener(editor, node, true);
    }

    public static ActionListener getNewDirectoryListener(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node) {
        return ListenerBuilder.getNewListener(editor, node, false);
    }

    public static ActionListener getCancelOperationListener(DeviceFileExplorerEditor editor) {
        return event -> editor.device.cancelOperation();
    }

    public static ActionListener getSynchronizeListener(DeviceFileExplorerEditor editor, DefaultMutableTreeNode node) {
        return event -> FileRefreshOption.synchronizeOption(editor, node);
    }

    public static ActionListener getCopyPathListener(String path) {
        return event -> Toolkit.getDefaultToolkit().getSystemClipboard().setContents(new StringSelection(path), null);
    }

    public static TreeWillExpandListener getTreeWillExpandListener(DeviceFileExplorerEditor editor) {
        return new LazyLoadTreeWillExpandListener(editor);
    }

    private static void reloadNode(DeviceFileExplorerEditor editor, FileEntry fileEntry, DefaultMutableTreeNode node, List<FileEntry> fileEntries) {
        FileNodeBuilder.uploadChildNode(node, fileEntries);
        fileEntry.setIsUploadChild(true);
        TreeModel treeModel = editor.fileTree.getModel();
        if (treeModel instanceof DefaultTreeModel) {
            DefaultTreeModel model = (DefaultTreeModel)treeModel;
            TreePath[] selectionPaths = editor.fileTree.getSelectionPaths();
            model.reload(node);
            editor.fileTree.setSelectionPaths(selectionPaths);
        }
        if (fileEntry.isSearchedChildren()) {
            fileEntry.setIsQueriedSymbolicLink(true);
            LinkNodeRefreshOption.queryChildNodeSymbolicLinks(node, editor);
        }
    }

    public static MouseAdapter getTreeMouseAdapter(final DeviceFileExplorerEditor editor) {
        return new MouseAdapter(){

            @Override
            public void mouseClicked(MouseEvent event) {
                TreeOption.clickOption(editor, event, editor.fileTree);
            }

            @Override
            public void mousePressed(MouseEvent event) {
                TreeOption.pressOption(editor, event, editor.fileTree);
            }

            @Override
            public void mouseMoved(MouseEvent e) {
                MouseOption.mouseMoved(editor, e);
            }
        };
    }

    public static TreeSelectionListener getNameTreeSelectionListener(DeviceFileExplorerEditor editor) {
        return event -> TreeOption.treeSelectOption(editor);
    }

    public static KeyAdapter getKeyListener(final DeviceFileExplorerEditor editor) {
        return new KeyAdapter(){

            @Override
            public void keyTyped(KeyEvent event) {
                TreeOption.treeNodeSearchOption(editor, event);
            }
        };
    }

    public static ComponentAdapter getDeviceComboResizeListener(final JComboBox<DeviceEntry> deviceCombo) {
        return new ComponentAdapter(){

            @Override
            public void componentResized(ComponentEvent e) {
                super.componentResized(e);
                if (deviceCombo.isPopupVisible()) {
                    deviceCombo.hidePopup();
                }
            }
        };
    }

    private static class LazyLoadTreeWillExpandListener
    implements TreeWillExpandListener {
        private final DeviceFileExplorerEditor editor;

        private LazyLoadTreeWillExpandListener(DeviceFileExplorerEditor editor) {
            this.editor = editor;
        }

        @Override
        public void treeWillExpand(TreeExpansionEvent event) {
            DefaultMutableTreeNode node;
            UIUtils.setTreeExpand(this.editor.project, true);
            Object object = event.getPath().getLastPathComponent();
            if (!(object instanceof DefaultMutableTreeNode) || !((object = (node = (DefaultMutableTreeNode)object).getUserObject()) instanceof FileEntry)) {
                return;
            }
            FileEntry fileEntry = (FileEntry)object;
            if (fileEntry.isFile() || fileEntry.isSearchedChildren()) {
                return;
            }
            UIUtils.runInSingleThreadPool(() -> {
                List<FileEntry> fileEntries = this.editor.device.getFileList(fileEntry);
                UIUtils.runSyncInUIThread(() -> ListenerBuilder.reloadNode(this.editor, fileEntry, node, fileEntries));
            });
        }

        @Override
        public void treeWillCollapse(TreeExpansionEvent event) {
            UIUtils.setTreeExpand(this.editor.project, true);
        }
    }
}

