/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.ui.components.JBLoadingPanel
 *  com.intellij.ui.components.JBScrollPane
 */
package com.huawei.deveco.debugger.explorer.ui.columntree;

import com.huawei.deveco.debugger.explorer.ui.FileTreeSelectionModel;
import com.intellij.openapi.Disposable;
import com.intellij.ui.components.JBLoadingPanel;
import com.intellij.ui.components.JBScrollPane;
import java.awt.BorderLayout;
import java.awt.Component;
import java.awt.LayoutManager;
import javax.swing.BorderFactory;
import javax.swing.JPanel;
import javax.swing.JTable;
import javax.swing.JTree;
import javax.swing.JViewport;
import javax.swing.table.JTableHeader;

public class TreeWrapperPanel
extends JPanel
implements Disposable {
    private static final int UNIT_INCREMENT = 30;
    private final JTree tree;
    private final JTable table;
    private JBLoadingPanel loadingPanel;

    public TreeWrapperPanel(JTable table, JTree tree) {
        super(new BorderLayout());
        this.tree = tree;
        this.table = table;
        JPanel panel = new JPanel(new BorderLayout());
        panel.add((Component)table, "North");
        panel.add((Component)tree, "Center");
        this.tree.setScrollsOnExpand(false);
        this.tree.setBorder(BorderFactory.createEmptyBorder());
        this.tree.setSelectionModel(new FileTreeSelectionModel());
        JBScrollPane scrollPane = new JBScrollPane((Component)panel);
        JViewport viewport = new JViewport();
        JTableHeader header = table.getTableHeader();
        header.setReorderingAllowed(false);
        viewport.setView(header);
        scrollPane.setColumnHeader(viewport);
        scrollPane.setHorizontalScrollBarPolicy(31);
        scrollPane.setBorder(BorderFactory.createEmptyBorder());
        scrollPane.getVerticalScrollBar().setUnitIncrement(30);
        this.loadingPanel = new JBLoadingPanel((LayoutManager)new BorderLayout(), (Disposable)this);
        this.loadingPanel.add((Component)scrollPane);
        this.add((Component)this.loadingPanel, "Center");
    }

    public void startLoading() {
        this.tree.setEnabled(false);
        this.loadingPanel.startLoading();
    }

    public void stopLoading() {
        this.tree.setEnabled(true);
        this.loadingPanel.stopLoading();
    }

    public void dispose() {
        this.tree.removeAll();
    }
}

