/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObserveChangeListener;

public interface ObservableObject<T> {
    public T get();

    public void set(T var1);

    public void update(T var1);

    public void addChangeListener(ObserveChangeListener var1);

    public void dispose();
}

