/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.plugins.newui.ListPluginComponent
 *  com.intellij.ui.ColoredListCellRenderer
 *  com.intellij.ui.JBColor
 *  com.intellij.ui.SimpleTextAttributes
 *  com.intellij.ui.paint.RectanglePainter
 *  com.intellij.util.ui.JBInsets
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.screenmirroring.ui.component;

import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxItem;
import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxLabel;
import com.huawei.deveco.screenmirroring.common.model.DeviceInfo;
import com.intellij.ide.plugins.newui.ListPluginComponent;
import com.intellij.ui.ColoredListCellRenderer;
import com.intellij.ui.JBColor;
import com.intellij.ui.SimpleTextAttributes;
import com.intellij.ui.paint.RectanglePainter;
import com.intellij.util.ui.JBInsets;
import java.awt.Color;
import java.awt.Component;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.Insets;
import java.awt.Paint;
import java.awt.RenderingHints;
import javax.swing.JList;
import org.jetbrains.annotations.NotNull;

public class DeviceComboBoxCellRender
extends ColoredListCellRenderer<DeviceComboBoxItem> {
    private static final int ICON_TEXT_GAP = 8;
    private static final int LINE_OFFSET = 15;
    private static final int LINE_Y_OFFSET = 2;
    private static final int LINE_X_OFFSET = 5;
    private static final int TEXT_OFFSET = 8;
    private static final int TEXT_Y_OFFSET_DIVIDER = 4;
    private DeviceComboBoxItem curValue;

    public Component getListCellRendererComponent(JList<? extends DeviceComboBoxItem> list, DeviceComboBoxItem value, int index, boolean selected, boolean hasFocus) {
        this.curValue = value;
        boolean isSelect = selected;
        if (value instanceof DeviceComboBoxLabel) {
            isSelect = false;
        }
        return super.getListCellRendererComponent(list, (Object)value, index, isSelect, hasFocus);
    }

    protected void customizeCellRenderer(@NotNull JList<? extends DeviceComboBoxItem> list, DeviceComboBoxItem value, int index, boolean selected, boolean hasFocus) {
        if (list == null) {
            DeviceComboBoxCellRender.$$$reportNull$$$0(0);
        }
        if (value == null) {
            return;
        }
        this.setIconTextGap(8);
        if (value instanceof DeviceComboBoxLabel) {
            DeviceComboBoxLabel deviceLabel = (DeviceComboBoxLabel)value;
            this.append(deviceLabel.getDisplayName(), new SimpleTextAttributes(0, ListPluginComponent.GRAY_COLOR));
            this.setForeground((Color)JBColor.GRAY);
            return;
        }
        if (value instanceof DeviceInfo) {
            DeviceInfo deviceInfo = (DeviceInfo)value;
            this.setIcon(deviceInfo.getIcon());
        }
        this.append(value.getDisplayName());
    }

    public Insets getInsets() {
        return JBInsets.create((int)0, (int)0);
    }

    protected void paintComponent(Graphics gr) {
        String component = this.curValue.getDisplayName();
        if (!DeviceComboBoxLabel.HARMONY_DEVICE.equals(this.curValue)) {
            super.paintComponent(gr);
            return;
        }
        if (!(gr instanceof Graphics2D)) {
            super.paintComponent(gr);
            return;
        }
        this.drawComponent(gr, component);
    }

    private void drawComponent(Graphics gr, String component) {
        int xOffset = 0;
        int yOffset = 0;
        int yLineOffset = 2;
        int xLineOffset = xOffset + 5;
        gr.setColor(this.getBackground());
        if (gr instanceof Graphics2D) {
            Graphics2D g2d = (Graphics2D)gr;
            RectanglePainter.FILL.paint(g2d, xOffset, yOffset, this.getWidth(), this.getHeight(), null);
            int lineWidth = 1;
            gr.setColor(this.getForeground());
            RectanglePainter.FILL.paint(g2d, xLineOffset, yLineOffset, this.getWidth() - 15, lineWidth, null);
            yOffset = this.getHeight();
            int xStrOffset = xOffset + 8;
            int yStrOffset = yOffset - (yOffset - yLineOffset) / 4;
            g2d.setPaint((Paint)JBColor.GRAY);
            g2d.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
            g2d.drawString(component, xStrOffset, yStrOffset);
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "list", "com/huawei/deveco/screenmirroring/ui/component/DeviceComboBoxCellRender", "customizeCellRenderer"));
    }
}

