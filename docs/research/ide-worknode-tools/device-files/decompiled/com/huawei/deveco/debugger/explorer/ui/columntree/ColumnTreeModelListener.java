/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.ui.columntree;

import javax.swing.JTree;
import javax.swing.event.ChangeEvent;
import javax.swing.event.ListSelectionEvent;
import javax.swing.event.TableColumnModelEvent;
import javax.swing.event.TableColumnModelListener;

public class ColumnTreeModelListener
implements TableColumnModelListener {
    JTree jTree;

    public ColumnTreeModelListener(JTree jTree) {
        this.jTree = jTree;
    }

    @Override
    public void columnAdded(TableColumnModelEvent e) {
    }

    @Override
    public void columnRemoved(TableColumnModelEvent e) {
    }

    @Override
    public void columnMoved(TableColumnModelEvent e) {
    }

    @Override
    public void columnMarginChanged(ChangeEvent e) {
        this.jTree.revalidate();
        this.jTree.repaint();
    }

    @Override
    public void columnSelectionChanged(ListSelectionEvent e) {
    }
}

