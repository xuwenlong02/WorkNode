/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ui.ColoredTreeCellRenderer
 *  com.intellij.util.ui.JBUI
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.ui.columntree;

import com.huawei.deveco.debugger.explorer.CommonConstants;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.intellij.ui.ColoredTreeCellRenderer;
import com.intellij.util.ui.JBUI;
import java.awt.Insets;
import java.util.Locale;
import javax.swing.JTree;
import javax.swing.tree.DefaultMutableTreeNode;
import org.jetbrains.annotations.NotNull;

public class AppendixTreeCellRenderer
extends ColoredTreeCellRenderer {
    private final String name;

    public AppendixTreeCellRenderer(String name) {
        this.name = name;
    }

    public void customizeCellRenderer(@NotNull JTree tree, Object value, boolean selected, boolean expanded, boolean leaf, int row, boolean hasFocus) {
        DefaultMutableTreeNode node;
        Object object;
        if (tree == null) {
            AppendixTreeCellRenderer.$$$reportNull$$$0(0);
        }
        if (!(value instanceof DefaultMutableTreeNode) || !((object = (node = (DefaultMutableTreeNode)value).getUserObject()) instanceof FileEntry)) {
            return;
        }
        FileEntry fileEntry = (FileEntry)object;
        String info = "";
        if (CommonConstants.PERMISSION_TREE_NAME.equals(this.name)) {
            info = fileEntry.getPermissions();
            this.setTextAlign(2);
        }
        if (CommonConstants.DATE_TREE_NAME.equals(this.name)) {
            String date = fileEntry.getDate();
            info = String.format(Locale.ENGLISH, "%s %s", date, fileEntry.getTime());
            this.setTextAlign(2);
        }
        if (CommonConstants.SIZE_TREE_NAME.equals(this.name)) {
            info = fileEntry.getSize();
            this.setTextAlign(4);
        }
        this.append(info);
        this.setIpad((Insets)JBUI.emptyInsets());
        if (fileEntry.isLink()) {
            this.setToolTipText(String.format(Locale.ENGLISH, "%s%s", "Link target: ", fileEntry.getPath()));
        } else {
            this.setToolTipText(null);
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "tree", "com/huawei/deveco/debugger/explorer/ui/columntree/AppendixTreeCellRenderer", "customizeCellRenderer"));
    }
}

