/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObservableUiComponent;
import javax.swing.AbstractButton;

public class SelectObservable
extends ObservableUiComponent<Boolean> {
    private AbstractButton component;

    public SelectObservable(AbstractButton component) {
        this.component = component;
        component.addItemListener(event -> this.onChanged());
    }

    @Override
    public Boolean get() {
        return this.component.isSelected();
    }

    @Override
    public void set(Boolean value) {
        if (this.component.isSelected() != value.booleanValue()) {
            this.update(value);
        }
    }

    @Override
    public void update(Boolean value) {
        this.component.setSelected(value);
    }
}

