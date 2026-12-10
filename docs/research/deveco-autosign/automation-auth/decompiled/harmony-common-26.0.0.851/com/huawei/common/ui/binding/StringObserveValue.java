/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.util.text.StringUtil
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObservableValue;
import com.intellij.openapi.util.text.StringUtil;

public class StringObserveValue
extends ObservableValue<String> {
    public StringObserveValue(String initValue) {
        super(initValue);
    }

    public StringObserveValue() {
        this("");
    }

    @Override
    public void set(String value) {
        if (!StringUtil.equals((CharSequence)((CharSequence)this.get()), (CharSequence)value)) {
            super.set(value);
        }
    }
}

