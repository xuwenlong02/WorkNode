/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.icons.AllIcons$Actions
 *  com.intellij.icons.AllIcons$Nodes
 *  com.intellij.util.ui.JBUI$Borders
 *  com.intellij.util.ui.UIUtil
 */
package com.huawei.deveco.debugger.explorer.ui.history;

import com.huawei.deveco.debugger.explorer.ui.history.InputRecord;
import com.intellij.icons.AllIcons;
import com.intellij.util.ui.JBUI;
import com.intellij.util.ui.UIUtil;
import java.awt.BorderLayout;
import java.awt.Component;
import javax.swing.JLabel;
import javax.swing.JList;
import javax.swing.JPanel;
import javax.swing.ListCellRenderer;
import javax.swing.border.Border;

public class HistoryCellRenderer
extends JPanel
implements ListCellRenderer<InputRecord> {
    public static final int STAR_WIDTH = 24;
    public static final int DELETE_WIDTH = 24;
    private final JLabel favoriteLabel = new JLabel();
    private final JLabel textLabel = new JLabel();
    private final JLabel deleteLabel = new JLabel();
    private int hoverIndex = -1;

    public HistoryCellRenderer() {
        this.setLayout(new BorderLayout());
        JPanel left = new JPanel(new BorderLayout());
        left.setOpaque(false);
        left.add(this.favoriteLabel);
        JPanel right = new JPanel(new BorderLayout());
        right.setOpaque(false);
        right.add(this.deleteLabel);
        this.add((Component)left, "West");
        this.add((Component)this.textLabel, "Center");
        this.add((Component)right, "East");
        this.setBorder((Border)JBUI.Borders.empty((int)4, (int)6));
    }

    @Override
    public Component getListCellRendererComponent(JList<? extends InputRecord> list, InputRecord value, int index, boolean isSelected, boolean cellHasFocus) {
        if (value == null) {
            return this;
        }
        this.setBorder(null);
        boolean hover = index == this.hoverIndex;
        this.favoriteLabel.setIcon(value.isFavorite() ? AllIcons.Nodes.Favorite : AllIcons.Nodes.NotFavoriteOnHover);
        this.deleteLabel.setIcon(AllIcons.Actions.Close);
        this.textLabel.setText(value.getText());
        if (hover) {
            this.setBackground(UIUtil.getListSelectionBackground((boolean)true));
        } else {
            this.setBackground(UIUtil.getListBackground());
        }
        return this;
    }

    public int getHoverIndex() {
        return this.hoverIndex;
    }

    public void setHoverIndex(int hoverIndex) {
        this.hoverIndex = hoverIndex;
    }
}

