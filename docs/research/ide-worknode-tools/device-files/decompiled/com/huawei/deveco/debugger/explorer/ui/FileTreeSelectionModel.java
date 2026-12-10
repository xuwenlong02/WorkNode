/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import java.util.ArrayList;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeSelectionModel;
import javax.swing.tree.TreePath;

public class FileTreeSelectionModel
extends DefaultTreeSelectionModel {
    private boolean forbidden(TreePath path) {
        Object object;
        if (path == null || !((object = path.getLastPathComponent()) instanceof DefaultMutableTreeNode)) {
            return false;
        }
        DefaultMutableTreeNode node = (DefaultMutableTreeNode)object;
        Object object2 = node.getUserObject();
        if (!(object2 instanceof FileEntry)) {
            return false;
        }
        FileEntry fileEntry = (FileEntry)object2;
        return fileEntry.isUseHyperLink();
    }

    @Override
    public void setSelectionPath(TreePath path) {
        if (this.forbidden(path)) {
            return;
        }
        super.setSelectionPath(path);
    }

    @Override
    public void setSelectionPaths(TreePath[] paths) {
        if (paths == null) {
            super.setSelectionPaths(null);
            return;
        }
        ArrayList<TreePath> allowed = new ArrayList<TreePath>();
        for (TreePath p : paths) {
            if (this.forbidden(p)) continue;
            allowed.add(p);
        }
        super.setSelectionPaths(allowed.toArray(new TreePath[0]));
    }

    @Override
    public void addSelectionPath(TreePath path) {
        if (this.forbidden(path)) {
            return;
        }
        super.addSelectionPath(path);
    }

    @Override
    public void addSelectionPaths(TreePath[] paths) {
        if (paths == null) {
            super.addSelectionPaths(null);
            return;
        }
        ArrayList<TreePath> allowed = new ArrayList<TreePath>();
        for (TreePath p : paths) {
            if (this.forbidden(p)) continue;
            allowed.add(p);
        }
        super.addSelectionPaths(allowed.toArray(new TreePath[0]));
    }
}

