/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObservableObject;
import com.huawei.common.ui.binding.ObserveChangeListener;
import java.util.ArrayList;
import java.util.List;

public abstract class ObservableUiComponent<T>
implements ObservableObject<T> {
    private final List<ObserveChangeListener> componentValueChangeListeners = new ArrayList<ObserveChangeListener>();

    public void onChanged() {
        this.componentValueChangeListeners.forEach(ObserveChangeListener::onChange);
    }

    @Override
    public void addChangeListener(ObserveChangeListener listener) {
        this.componentValueChangeListeners.add(listener);
    }

    @Override
    public void dispose() {
        this.componentValueChangeListeners.clear();
    }
}

