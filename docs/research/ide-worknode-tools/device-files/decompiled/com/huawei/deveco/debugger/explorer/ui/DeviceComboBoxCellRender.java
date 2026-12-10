/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.plugins.newui.ListPluginComponent
 *  com.intellij.ui.ColoredListCellRenderer
 *  com.intellij.ui.SimpleTextAttributes
 *  com.intellij.util.ui.JBInsets
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceTypeEntry;
import com.intellij.ide.plugins.newui.ListPluginComponent;
import com.intellij.ui.ColoredListCellRenderer;
import com.intellij.ui.SimpleTextAttributes;
import com.intellij.util.ui.JBInsets;
import java.awt.Component;
import java.awt.Insets;
import javax.swing.JList;
import org.jetbrains.annotations.NotNull;

public class DeviceComboBoxCellRender
extends ColoredListCellRenderer<DeviceEntry> {
    private static final int ICON_TEXT_GAP = 8;

    public Component getListCellRendererComponent(JList<? extends DeviceEntry> list, DeviceEntry value, int index, boolean selected, boolean hasFocus) {
        boolean isSelect = selected;
        if (value instanceof DeviceTypeEntry) {
            isSelect = false;
        }
        return super.getListCellRendererComponent(list, (Object)value, index, isSelect, hasFocus);
    }

    protected void customizeCellRenderer(@NotNull JList<? extends DeviceEntry> list, DeviceEntry value, int index, boolean selected, boolean hasFocus) {
        if (list == null) {
            DeviceComboBoxCellRender.$$$reportNull$$$0(0);
        }
        if (value == null) {
            return;
        }
        this.setIconTextGap(8);
        if (value instanceof DeviceTypeEntry) {
            DeviceTypeEntry deviceType = (DeviceTypeEntry)value;
            this.append(deviceType.toString(), new SimpleTextAttributes(0, ListPluginComponent.GRAY_COLOR));
            return;
        }
        this.setIcon(value.getIcon());
        this.append(value.getName());
    }

    public Insets getInsets() {
        return JBInsets.create((int)0, (int)0);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "list", "com/huawei/deveco/debugger/explorer/ui/DeviceComboBoxCellRender", "customizeCellRenderer"));
    }
}

