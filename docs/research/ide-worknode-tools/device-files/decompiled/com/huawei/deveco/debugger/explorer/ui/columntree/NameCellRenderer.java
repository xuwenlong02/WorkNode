/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.ui.search.SearchUtil
 *  com.intellij.openapi.util.Pair
 *  com.intellij.ui.ColoredTreeCellRenderer
 *  com.intellij.ui.LayeredIcon
 *  com.intellij.ui.SimpleColoredComponent
 *  com.intellij.ui.SimpleTextAttributes
 *  com.intellij.ui.TreeSpeedSearch
 *  com.intellij.util.PlatformIcons
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.ui.columntree;

import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.Icons;
import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.intellij.ide.ui.search.SearchUtil;
import com.intellij.openapi.util.Pair;
import com.intellij.ui.ColoredTreeCellRenderer;
import com.intellij.ui.LayeredIcon;
import com.intellij.ui.SimpleColoredComponent;
import com.intellij.ui.SimpleTextAttributes;
import com.intellij.ui.TreeSpeedSearch;
import com.intellij.util.PlatformIcons;
import java.awt.Color;
import java.util.HashMap;
import java.util.Map;
import javax.swing.Icon;
import javax.swing.JTree;
import javax.swing.tree.DefaultMutableTreeNode;
import org.jetbrains.annotations.NotNull;

public class NameCellRenderer
extends ColoredTreeCellRenderer {
    private Pair<Integer, Integer> linkLocation;
    private final Map<Object, Fragment> fragmentMap;
    private final TreeSpeedSearch treeSpeedSearch;

    public NameCellRenderer(@NotNull TreeSpeedSearch speedSearch) {
        if (speedSearch == null) {
            NameCellRenderer.$$$reportNull$$$0(0);
        }
        this.fragmentMap = new HashMap<Object, Fragment>();
        this.treeSpeedSearch = speedSearch;
    }

    public void customizeCellRenderer(@NotNull JTree tree, Object value, boolean selected, boolean expanded, boolean leaf, int row, boolean hasFocus) {
        DefaultMutableTreeNode node;
        Object object;
        if (tree == null) {
            NameCellRenderer.$$$reportNull$$$0(1);
        }
        if (!(value instanceof DefaultMutableTreeNode) || !((object = (node = (DefaultMutableTreeNode)value).getUserObject()) instanceof FileEntry)) {
            this.append(value.toString());
            return;
        }
        FileEntry fileEntry = (FileEntry)object;
        if (fileEntry.isUseHyperLink()) {
            int linkStart = this.getPreferredSize().width;
            this.setIcon(null);
            this.append(fileEntry.getName(), SimpleTextAttributes.LINK_ATTRIBUTES);
            int linkEnd = this.getPreferredSize().width;
            this.linkLocation = Pair.create((Object)linkStart, (Object)linkEnd);
            return;
        }
        Icon icon = fileEntry.isFile() ? Icons.getFileIcon(fileEntry.getName()) : Icons.FOLDER;
        if (fileEntry.isLink()) {
            icon = new LayeredIcon(new Icon[]{icon, PlatformIcons.SYMLINK_ICON});
        }
        this.setIcon(icon);
        SimpleTextAttributes attr = SimpleTextAttributes.REGULAR_ATTRIBUTES;
        SearchUtil.appendFragments((String)this.treeSpeedSearch.getEnteredPrefix(), (String)fileEntry.getName(), (int)attr.getStyle(), (Color)attr.getFgColor(), (Color)attr.getBgColor(), (SimpleColoredComponent)this);
        if (!fileEntry.isSearchedChildren() && !fileEntry.isFile() && node.getChildCount() == 0) {
            node.add(new DefaultMutableTreeNode(Util.getTmpEntry(ExplorerMessageBundle.message("loading.node.text", new Object[0]))));
        }
    }

    public Map<Object, Fragment> getFragmentMap() {
        return this.fragmentMap;
    }

    public Pair<Integer, Integer> getLinkLocation() {
        return this.linkLocation;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "speedSearch";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "tree";
                break;
            }
        }
        objectArray2[1] = "com/huawei/deveco/debugger/explorer/ui/columntree/NameCellRenderer";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "<init>";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "customizeCellRenderer";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    public record Fragment(int startX, int endX) {
    }
}

