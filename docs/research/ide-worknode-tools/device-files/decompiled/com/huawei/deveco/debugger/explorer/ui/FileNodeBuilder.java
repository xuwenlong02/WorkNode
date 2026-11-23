/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.ui.TreeOption;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import java.util.Iterator;
import java.util.List;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.TreeNode;

public class FileNodeBuilder {
    public static DefaultMutableTreeNode getRootNode(DeviceEntry device) {
        FileEntry root = Util.getTmpEntry("root");
        root.setIsUploadChild(true);
        DefaultMutableTreeNode rootNode = new DefaultMutableTreeNode(root);
        if (device == null) {
            return rootNode;
        }
        List<FileEntry> result = device.getFileList(root);
        if (result.isEmpty()) {
            return rootNode;
        }
        for (FileEntry entry : result) {
            DefaultMutableTreeNode node = new DefaultMutableTreeNode(entry);
            rootNode.add(node);
        }
        return rootNode;
    }

    public static void uploadChildNode(DefaultMutableTreeNode node, DeviceEntry device) {
        List<FileEntry> result;
        FileEntry fileEntry;
        Object object = node.getUserObject();
        if (!(object instanceof FileEntry) || (fileEntry = (FileEntry)object).isSearchedChildren()) {
            return;
        }
        fileEntry.setIsUploadChild(true);
        if (node.getChildCount() == 1) {
            node.remove(0);
        }
        if ((result = device.getFileList(fileEntry)).isEmpty()) {
            return;
        }
        for (FileEntry entry : result) {
            DefaultMutableTreeNode child = new DefaultMutableTreeNode(entry);
            node.add(child);
        }
    }

    public static void uploadChildNode(DefaultMutableTreeNode node, List<FileEntry> fileEntryList) {
        FileEntry fileEntry;
        Iterator<FileEntry> iterator = node.getUserObject();
        if (!(iterator instanceof FileEntry) || (fileEntry = (FileEntry)((Object)iterator)).isSearchedChildren()) {
            return;
        }
        if (node.getChildCount() == 1) {
            node.remove(0);
        }
        fileEntry.setIsUploadChild(true);
        if (fileEntryList.isEmpty()) {
            return;
        }
        for (FileEntry entry : fileEntryList) {
            DefaultMutableTreeNode child = new DefaultMutableTreeNode(entry);
            node.add(child);
        }
    }

    public static TreeNode getFilterRootNode(DeviceEntry device, Project project) {
        FileEntry root = Util.getTmpEntry(TreeOption.getBundleName(project));
        root.setIsUploadChild(true);
        DefaultMutableTreeNode rootNode = new DefaultMutableTreeNode(root);
        if (device == null) {
            return rootNode;
        }
        List<FileEntry> result = device.getFileList(root);
        if (result.isEmpty()) {
            return rootNode;
        }
        for (FileEntry entry : result) {
            String bundleName;
            DefaultMutableTreeNode node = new DefaultMutableTreeNode(entry);
            if (project == null || !StringUtil.equals((CharSequence)(bundleName = TreeOption.getBundleName(project)), (CharSequence)entry.getName())) continue;
            rootNode.add(node);
        }
        return rootNode;
    }
}

