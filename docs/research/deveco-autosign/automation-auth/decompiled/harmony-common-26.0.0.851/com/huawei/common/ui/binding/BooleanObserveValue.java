/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObservableValue;

public class BooleanObserveValue
extends ObservableValue<Boolean> {
    public BooleanObserveValue(Boolean initValue) {
        super(initValue);
    }

    public BooleanObserveValue() {
        super(false);
    }

    public BooleanObserveValue and(BooleanObserveValue other) {
        BooleanObserveValue result = new BooleanObserveValue((Boolean)other.get() != false && (Boolean)this.get() != false);
        other.addChangeListener(() -> result.set((Boolean)this.get() != false && (Boolean)other.get() != false));
        this.addChangeListener(() -> result.set((Boolean)this.get() != false && (Boolean)other.get() != false));
        return result;
    }

    public BooleanObserveValue not() {
        BooleanObserveValue result = new BooleanObserveValue((Boolean)this.get() == false);
        this.addChangeListener(() -> result.set((Boolean)this.get() == false));
        return result;
    }

    public BooleanObserveValue or(BooleanObserveValue other) {
        BooleanObserveValue result = new BooleanObserveValue((Boolean)this.get() != false || (Boolean)other.get() != false);
        other.addChangeListener(() -> result.set((Boolean)this.get() != false || (Boolean)other.get() != false));
        this.addChangeListener(() -> result.set((Boolean)this.get() != false || (Boolean)other.get() != false));
        return result;
    }
}

