/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.util.ui.UIUtil
 *  com.intellij.util.ui.tree.WideSelectionTreeUI
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.debugger.explorer.ui.columntree;

import com.intellij.util.ui.UIUtil;
import com.intellij.util.ui.tree.WideSelectionTreeUI;
import java.awt.Graphics;
import java.awt.Insets;
import java.awt.Rectangle;
import java.util.ArrayList;
import java.util.List;
import javax.swing.Icon;
import javax.swing.JComponent;
import javax.swing.JTable;
import javax.swing.plaf.basic.BasicTreeUI;
import javax.swing.tree.AbstractLayoutCache;
import javax.swing.tree.TreePath;
import org.jetbrains.annotations.Nullable;

public class ColumnTreeUI
extends WideSelectionTreeUI {
    protected static final String LAST_TREE_PREFERRED_WIDTH = "last.tree.width";
    private int width = -1;
    private int treeColumnWidth = -1;
    private ArrayList<Integer> treeWidths = new ArrayList();
    private final JTable jTable;

    ColumnTreeUI(@Nullable JTable table) {
        this.jTable = table;
    }

    public void paint(Graphics g, JComponent c) {
        if (this.width != c.getWidth() || this.treeColumnWidth != ColumnTreeUI.getTreeColumnWidth(this.jTable)) {
            this.treeState.invalidateSizes();
            this.width = c.getWidth();
            this.treeColumnWidth = ColumnTreeUI.getTreeColumnWidth(this.jTable);
        }
        if (this.jTable != null && this.jTable.getShowVerticalLines()) {
            g.setColor(this.jTable.getGridColor());
            this.getColumnGridLocation().forEach(gridLocation -> g.drawLine((int)gridLocation, 0, (int)gridLocation, c.getHeight()));
        }
        super.paint(g, c);
    }

    protected AbstractLayoutCache.NodeDimensions createNodeDimensions() {
        return new ColumnTreeNodeDimensionsHandler();
    }

    protected void paintExpandControl(Graphics g, Rectangle clipBounds, Insets insets, Rectangle bounds, TreePath path, int row, boolean isExpanded, boolean hasBeenExpanded, boolean isLeaf) {
        if (bounds.x >= ColumnTreeUI.getTreeColumnWidth(this.jTable) - 1) {
            return;
        }
        boolean isPathSelected = this.tree.getSelectionModel().isPathSelected(path);
        if (!this.isLeaf(row)) {
            this.setExpandedIcon(UIUtil.getTreeNodeIcon((boolean)true, (boolean)isPathSelected, (boolean)this.tree.hasFocus()));
            this.setCollapsedIcon(UIUtil.getTreeNodeIcon((boolean)false, (boolean)isPathSelected, (boolean)this.tree.hasFocus()));
        }
        if (isLeaf) {
            return;
        }
        boolean leftToRight = this.tree.getComponentOrientation().isLeftToRight();
        int middleXOfIcon = leftToRight ? bounds.x - this.getRightChildIndent() + 1 : bounds.x + bounds.width + this.getRightChildIndent() - 1;
        int middleYOfIcon = bounds.y + bounds.height / 2;
        if (isExpanded) {
            Icon expandedIcon = this.getExpandedIcon();
            if (expandedIcon != null) {
                this.drawCentered(this.tree, g, expandedIcon, middleXOfIcon, middleYOfIcon);
            }
        } else {
            Icon collapsedIcon = this.getCollapsedIcon();
            if (collapsedIcon != null) {
                this.drawCentered(this.tree, g, collapsedIcon, middleXOfIcon, middleYOfIcon);
            }
        }
    }

    private List<Integer> getColumnGridLocation() {
        if (this.jTable == null || this.jTable.getColumnModel() == null) {
            return List.of();
        }
        ArrayList<Integer> gridLocations = new ArrayList<Integer>();
        int location = 0;
        for (int i = 0; i < this.jTable.getColumnModel().getColumnCount() - 1; ++i) {
            gridLocations.add((location += this.jTable.getColumnModel().getColumn(i).getWidth()) - 1);
        }
        return gridLocations;
    }

    public static int getTreeColumnWidth(JTable table) {
        if (table == null || table.getColumnModel() == null || table.getColumnModel().getColumnCount() == 0) {
            return 0;
        }
        return table.getColumnModel().getColumn(0).getWidth();
    }

    private class ColumnTreeNodeDimensionsHandler
    extends BasicTreeUI.NodeDimensionsHandler {
        private ColumnTreeNodeDimensionsHandler() {
            super((BasicTreeUI)((Object)ColumnTreeUI.this));
        }

        @Override
        public Rectangle getNodeDimensions(Object value, int row, int depth, boolean expanded, Rectangle size) {
            int secondColumnStart;
            Object object;
            ColumnTreeUI.this.tree.putClientProperty(ColumnTreeUI.LAST_TREE_PREFERRED_WIDTH, null);
            Rectangle dimensions = super.getNodeDimensions(value, row, depth, expanded, size);
            dimensions.width = ColumnTreeUI.this.tree.getWidth() - this.getRowX(row, depth);
            if (row >= 0 && ColumnTreeUI.this.tree.getClientProperty(ColumnTreeUI.LAST_TREE_PREFERRED_WIDTH) != null && (object = ColumnTreeUI.this.tree.getClientProperty(ColumnTreeUI.LAST_TREE_PREFERRED_WIDTH)) instanceof Integer) {
                Integer widthProperty = (Integer)object;
                int realWidth = this.getRowX(row, depth) + widthProperty;
                while (ColumnTreeUI.this.treeWidths.size() <= row) {
                    ColumnTreeUI.this.treeWidths.add(0);
                }
                ColumnTreeUI.this.treeWidths.set(row, realWidth);
            }
            if ((secondColumnStart = ColumnTreeUI.getTreeColumnWidth(ColumnTreeUI.this.jTable) - ((ColumnTreeUI)ColumnTreeUI.this).tree.getInsets().left) < dimensions.x) {
                dimensions.width += dimensions.x - secondColumnStart;
                dimensions.x = secondColumnStart;
            }
            return dimensions;
        }
    }
}

