/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObservableObject;
import com.huawei.common.ui.binding.ObserveChangeListener;
import com.huawei.common.ui.binding.ObserveUpdateListener;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

public class ObservableValue<T>
implements ObservableObject<T> {
    private T data;
    private final List<ObserveChangeListener> listeners = new ArrayList<ObserveChangeListener>();
    private final List<ObserveUpdateListener<T>> updateListeners = new ArrayList<ObserveUpdateListener<T>>();

    public ObservableValue() {
        this(null);
    }

    public ObservableValue(T initValue) {
        this.data = initValue;
    }

    @Override
    public T get() {
        return this.data;
    }

    public void ifPresent(Consumer<? super T> consumer) {
        if (this.data != null) {
            consumer.accept(this.data);
        }
    }

    @Override
    public void set(T value) {
        if (value != this.data) {
            this.update(value);
            this.listeners.forEach(ObserveChangeListener::onChange);
        }
    }

    @Override
    public void update(T value) {
        Object oldValue = this.data;
        this.data = value;
        this.updateListeners.forEach(updateListener -> updateListener.onUpdate(oldValue, value));
    }

    public void addUpdateListener(ObserveUpdateListener<T> updateListener) {
        this.updateListeners.add(updateListener);
    }

    @Override
    public void addChangeListener(ObserveChangeListener listener) {
        this.listeners.add(listener);
    }

    public boolean isEmpty() {
        return this.data == null;
    }

    public boolean isNotEmpty() {
        return !this.isEmpty();
    }

    @Override
    public void dispose() {
        this.listeners.clear();
        this.updateListeners.clear();
    }
}

