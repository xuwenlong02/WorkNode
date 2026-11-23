/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObservableUiComponent;
import javax.swing.JCheckBox;

public class CheckBoxObservable
extends ObservableUiComponent<Boolean> {
    private final JCheckBox checkBox;

    public CheckBoxObservable(JCheckBox checkBox) {
        this.checkBox = checkBox;
        checkBox.addItemListener(item -> this.onChanged());
    }

    @Override
    public Boolean get() {
        return this.checkBox.isSelected();
    }

    @Override
    public void set(Boolean value) {
        if (this.checkBox.isSelected() == value.booleanValue()) {
            return;
        }
        this.checkBox.setSelected(value);
    }

    @Override
    public void update(Boolean value) {
        this.checkBox.setSelected(value);
    }
}

