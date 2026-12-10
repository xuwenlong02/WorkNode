/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObservableObject;
import com.huawei.common.ui.binding.ObservableUiComponent;
import com.huawei.common.ui.binding.ObservableValue;
import java.util.ArrayList;
import java.util.List;

public class Bindings {
    private final List<TwoWayBinding<?>> twoWayBindings = new ArrayList();
    private final List<OneWayBinding<?>> oneWayBindings = new ArrayList();

    public <T> void bind(ObservableUiComponent<T> src, ObservableValue<T> dest) {
        OneWayBinding<T> binding = new OneWayBinding<T>(src, dest);
        this.oneWayBindings.add(binding);
    }

    public <T> void bind(ObservableValue<T> src, ObservableValue<T> dest) {
        OneWayBinding<T> binding = new OneWayBinding<T>(src, dest);
        this.oneWayBindings.add(binding);
    }

    public void releaseBindingByDest(ObservableObject<?> dest) {
        ArrayList removeBinders = new ArrayList();
        for (OneWayBinding<?> binder : this.oneWayBindings) {
            if (binder.dest != dest) continue;
            removeBinders.add(binder);
        }
        removeBinders.forEach(OneWayBinding::dispose);
        this.oneWayBindings.removeAll(removeBinders);
    }

    public void releaseAllBinding(ObservableObject<?> bindObject) {
        ArrayList removeBinders = new ArrayList();
        for (OneWayBinding<?> binder : this.oneWayBindings) {
            if (binder.dest != bindObject && binder.src != bindObject) continue;
            removeBinders.add(binder);
        }
        removeBinders.forEach(OneWayBinding::dispose);
        this.oneWayBindings.removeAll(removeBinders);
    }

    public <T> void releaseBinding(ObservableUiComponent<T> src, ObservableValue<T> dest) {
        ArrayList removeBinders = new ArrayList();
        this.oneWayBindings.forEach(binder -> {
            if (binder != null && binder.src == src && binder.dest == dest) {
                removeBinders.add(binder);
            }
        });
        removeBinders.forEach(OneWayBinding::dispose);
        this.oneWayBindings.removeAll(removeBinders);
    }

    public <T> void bindTwoWay(ObservableUiComponent<T> leftValue, ObservableValue<T> rightValue) {
        TwoWayBinding<T> binding = new TwoWayBinding<T>(leftValue, rightValue);
        this.twoWayBindings.add(binding);
    }

    public <T> void releaseTwoWayBinding(ObservableUiComponent<T> leftValue, ObservableValue<T> rightValue) {
        ArrayList removeBinders = new ArrayList();
        this.twoWayBindings.forEach(binder -> {
            if (binder != null && binder.rightValue == rightValue && binder.leftValue == leftValue) {
                removeBinders.add(binder);
            }
        });
        removeBinders.forEach(TwoWayBinding::dispose);
        this.twoWayBindings.removeAll(removeBinders);
    }

    public void releaseAllTwoWayBinding(ObservableValue<?> bindObject) {
        ArrayList removeBinders = new ArrayList();
        this.twoWayBindings.forEach(binder -> {
            if (binder != null && (binder.leftValue == bindObject || binder.rightValue == bindObject)) {
                removeBinders.add(binder);
            }
        });
        removeBinders.forEach(TwoWayBinding::dispose);
        this.twoWayBindings.removeAll(removeBinders);
    }

    public void dispose() {
        this.twoWayBindings.forEach(TwoWayBinding::dispose);
        this.twoWayBindings.clear();
    }

    private static final class OneWayBinding<T> {
        private final ObservableObject<T> src;
        private final ObservableValue<T> dest;

        public OneWayBinding(ObservableObject<T> src, ObservableValue<T> dest) {
            this.src = src;
            this.dest = dest;
            src.addChangeListener(() -> dest.set(this.src.get()));
        }

        public void dispose() {
            this.src.dispose();
        }
    }

    private static final class TwoWayBinding<T> {
        private final ObservableObject<T> leftValue;
        private final ObservableValue<T> rightValue;

        public TwoWayBinding(ObservableObject<T> leftValue, ObservableValue<T> rightValue) {
            this.leftValue = leftValue;
            this.rightValue = rightValue;
            leftValue.addChangeListener(() -> rightValue.set(this.leftValue.get()));
            rightValue.addChangeListener(() -> leftValue.set(this.rightValue.get()));
        }

        public void dispose() {
            this.leftValue.dispose();
            this.rightValue.dispose();
        }
    }
}

