/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObservableUiComponent;
import javax.swing.JComboBox;
import javax.swing.SwingUtilities;

public class ComBoxObservable<T>
extends ObservableUiComponent<T> {
    private final JComboBox<T> comboBox;

    public ComBoxObservable(JComboBox<T> comboBox) {
        this.comboBox = comboBox;
        comboBox.addItemListener(event -> this.onChanged());
    }

    @Override
    public T get() {
        int selectedIndex = this.comboBox.getSelectedIndex();
        return this.comboBox.getItemAt(selectedIndex);
    }

    @Override
    public void set(T value) {
        T selectedItem = this.comboBox.getItemAt(this.comboBox.getSelectedIndex());
        if (selectedItem == value) {
            return;
        }
        this.update(value);
    }

    @Override
    public void update(T value) {
        if (value == null) {
            return;
        }
        int size = this.comboBox.getItemCount();
        for (int i = 0; i < size; ++i) {
            T item = this.comboBox.getItemAt(i);
            if (item == null || !value.toString().equals(item.toString())) continue;
            int selected = i;
            SwingUtilities.invokeLater(() -> this.comboBox.setSelectedIndex(selected));
            break;
        }
    }
}

