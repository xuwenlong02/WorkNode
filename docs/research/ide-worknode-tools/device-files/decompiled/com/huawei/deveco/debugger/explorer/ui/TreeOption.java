/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.projectmodel.ohos.model.ProductManager
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProductV2
 *  com.intellij.openapi.project.Project
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.MouseOption;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import com.huawei.deveco.projectmodel.ohos.model.ProductManager;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProductV2;
import com.intellij.openapi.project.Project;
import java.awt.event.KeyEvent;
import java.awt.event.KeyListener;
import java.awt.event.MouseEvent;
import java.util.List;
import java.util.Optional;
import javax.swing.JTree;
import javax.swing.event.TreeModelEvent;
import javax.swing.event.TreeModelListener;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeModel;
import javax.swing.tree.TreeModel;
import javax.swing.tree.TreeNode;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class TreeOption {
    protected static boolean isNodeExistAndRefreshNode(DefaultMutableTreeNode node, DeviceEntry device, FileEntry file, @Nullable List<FileEntry> fileEntryList) {
        boolean isExist = false;
        List<FileEntry> fileEntries = fileEntryList == null ? TreeOption.getCurrentNode(node, device) : fileEntryList;
        for (FileEntry fileEntry : fileEntries) {
            if (fileEntry.toString().equals(file.toString())) {
                isExist = true;
                break;
            }
            if (!fileEntry.getName().equals(file.getName()) || !fileEntry.getType().equals(file.getType())) continue;
            isExist = true;
            file.updateFileInfo(fileEntry);
            break;
        }
        return isExist;
    }

    protected static boolean isNodeExist(DefaultMutableTreeNode node, DeviceEntry device, String name, String fileType) {
        boolean isExist = false;
        for (FileEntry fileEntry : TreeOption.getCurrentNode(node, device)) {
            if (!fileEntry.getName().equals(name) || !fileEntry.getType().equals(fileType) && fileType != null) continue;
            isExist = true;
            break;
        }
        return isExist;
    }

    protected static boolean isNodeExist(DefaultMutableTreeNode node, DeviceEntry device, String name) {
        return TreeOption.isNodeExist(node, device, name, null);
    }

    private static List<FileEntry> getCurrentNode(DefaultMutableTreeNode node, DeviceEntry device) {
        DefaultMutableTreeNode parent;
        FileEntry entry = null;
        Object object = node.getParent();
        if (object instanceof DefaultMutableTreeNode && (object = (parent = (DefaultMutableTreeNode)object).getUserObject()) instanceof FileEntry) {
            FileEntry fileEntry;
            entry = fileEntry = (FileEntry)object;
        }
        return device.getFileList(entry);
    }

    public static void insert(boolean isFile, DeviceFileExplorerEditor editor, DefaultMutableTreeNode node, String name) {
        Optional<List<String>> newFileResult;
        Object object = node.getUserObject();
        if (!(object instanceof FileEntry)) {
            return;
        }
        FileEntry entry = (FileEntry)object;
        Optional<List<String>> optional = newFileResult = isFile ? editor.device.newFile(entry.getPath(), name) : editor.device.newDirectory(entry.getPath(), name);
        if (newFileResult.isEmpty()) {
            return;
        }
        UIUtils.infoNotify(newFileResult.get(), editor.project);
        List<FileEntry> fileEntries = editor.device.getFileList(entry);
        if (fileEntries.isEmpty()) {
            return;
        }
        int index = 0;
        for (FileEntry newFileEntry : fileEntries) {
            TreeModel treeModel;
            if (newFileEntry.getName().equals(name) && (treeModel = editor.fileTree.getModel()) instanceof DefaultTreeModel) {
                DefaultTreeModel model = (DefaultTreeModel)treeModel;
                DefaultMutableTreeNode newNode = new DefaultMutableTreeNode(newFileEntry);
                model.insertNodeInto(newNode, node, index);
                break;
            }
            ++index;
        }
    }

    @NotNull
    public static String getBundleName(Project project) {
        if (project == null) {
            return "";
        }
        ProjectModel projectModel = ProjectModelManager.getInstance().getTargetProjectModel(project);
        if (projectModel == null) {
            return "";
        }
        String productBundleName = "";
        HvigorProductV2 currentProduct = ProductManager.getInstance().getCurrentProduct(projectModel);
        if (currentProduct != null) {
            productBundleName = currentProduct.getBundleName();
        }
        if (productBundleName == null || productBundleName.isEmpty()) {
            productBundleName = projectModel.getBundleName();
        }
        String string = productBundleName == null ? "" : productBundleName;
        if (string == null) {
            TreeOption.$$$reportNull$$$0(0);
        }
        return string;
    }

    public static void changeTree(DeviceFileExplorerEditor editor, TreeNode root) {
        editor.treeModel.setRoot(root);
        editor.treeModel.reload();
    }

    public static void updateAppendixTree(DeviceFileExplorerEditor editor) {
        editor.fileTree.updateUI();
    }

    public static void refreshUI(DeviceFileExplorerEditor editor) {
        UIUtils.invokeInDispatchThread(() -> editor.fileTree.updateUI());
        editor.devicePanel.updateUI();
    }

    protected static void clickOption(DeviceFileExplorerEditor editor, MouseEvent event, JTree tree) {
        if (!UIUtils.isRightMouseButton(event)) {
            MouseOption.mouseEvent(editor, event, tree);
        }
    }

    protected static void pressOption(DeviceFileExplorerEditor editor, MouseEvent event, JTree tree) {
        if (UIUtils.isRightMouseButton(event)) {
            MouseOption.mouseEvent(editor, event, tree);
        }
    }

    protected static void treeNodeChangeOption(List<TreeModelListener> listeners, TreeModelEvent event) {
        UIUtils.invokeInDispatchThread(() -> {
            for (TreeModelListener listener : listeners) {
                listener.treeNodesChanged(event);
            }
        });
    }

    protected static void treeNodeInsertOption(List<TreeModelListener> listeners, TreeModelEvent event) {
        UIUtils.invokeInDispatchThread(() -> {
            for (TreeModelListener listener : listeners) {
                listener.treeNodesInserted(event);
            }
        });
    }

    protected static void treeNodeRemoveOption(List<TreeModelListener> listeners, TreeModelEvent event) {
        UIUtils.invokeInDispatchThread(() -> {
            for (TreeModelListener listener : listeners) {
                listener.treeNodesRemoved(event);
            }
        });
    }

    protected static void treeStructureChangeOption(List<TreeModelListener> listeners, TreeModelEvent event) {
        UIUtils.invokeInDispatchThread(() -> {
            for (TreeModelListener listener : listeners) {
                listener.treeStructureChanged(event);
            }
        });
    }

    protected static void treeSelectOption(DeviceFileExplorerEditor editor) {
        UIUtils.invokeInDispatchThread(() -> editor.devicePanel.updateUI());
    }

    protected static void treeNodeSearchOption(DeviceFileExplorerEditor editor, KeyEvent event) {
        UIUtils.invokeInDispatchThread(() -> {
            editor.fileTree.grabFocus();
            for (KeyListener listener : editor.fileTree.getKeyListeners()) {
                listener.keyPressed(event);
            }
        });
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/deveco/debugger/explorer/ui/TreeOption", "getBundleName"));
    }
}

