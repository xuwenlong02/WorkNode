/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.ui.columntree;

import com.intellij.openapi.diagnostic.Logger;
import java.awt.Component;
import java.awt.Container;
import java.awt.Dimension;
import java.awt.Insets;
import java.awt.LayoutManager;
import javax.swing.JTree;
import javax.swing.table.TableColumnModel;
import org.jetbrains.annotations.NotNull;

public class ColumnLayout
implements LayoutManager {
    private static final Logger LOG = Logger.getInstance(ColumnLayout.class);
    @NotNull
    private final JTree jTree;
    @NotNull
    private final TableColumnModel tableColumnModel;

    public ColumnLayout(@NotNull JTree tree, @NotNull TableColumnModel columnModel) {
        if (tree == null) {
            ColumnLayout.$$$reportNull$$$0(0);
        }
        if (columnModel == null) {
            ColumnLayout.$$$reportNull$$$0(1);
        }
        this.jTree = tree;
        this.tableColumnModel = columnModel;
    }

    @Override
    public Dimension preferredLayoutSize(Container parent) {
        return parent.getSize();
    }

    @Override
    public void addLayoutComponent(String name, Component comp) {
    }

    @Override
    public Dimension minimumLayoutSize(Container parent) {
        return parent.getSize();
    }

    @Override
    public void removeLayoutComponent(Component comp) {
    }

    @Override
    public void layoutContainer(Container parent) {
        int columns;
        int size = parent.getComponentCount();
        if (size != (columns = this.tableColumnModel.getColumnCount())) {
            LOG.warn("column count error.");
            return;
        }
        int padding = this.jTree.getWidth();
        for (int i = 0; i < size; ++i) {
            padding -= this.tableColumnModel.getColumn(i).getWidth();
        }
        Insets insets = this.jTree.getInsets();
        int offset = parent.getWidth() - (insets.left + insets.right);
        for (int i = size - 1; i >= 0; --i) {
            int columnWidth = this.tableColumnModel.getColumn(i).getWidth();
            if (i == size - 1) {
                columnWidth -= insets.right;
            }
            int width = i == 0 ? offset : Math.min(columnWidth + padding, offset);
            parent.getComponent(i).setBounds(offset - width, 0, width, parent.getHeight());
            offset -= width;
            padding = 0;
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "tree";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "columnModel";
                break;
            }
        }
        objectArray[1] = "com/huawei/deveco/debugger/explorer/ui/columntree/ColumnLayout";
        objectArray[2] = "<init>";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

