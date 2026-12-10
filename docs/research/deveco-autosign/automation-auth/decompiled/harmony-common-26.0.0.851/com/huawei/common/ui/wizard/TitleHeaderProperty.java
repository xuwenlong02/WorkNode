/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.common.ui.wizard;

import com.huawei.common.ui.binding.ObservableValue;
import com.huawei.common.ui.binding.StringObserveValue;
import javax.swing.Icon;
import org.jetbrains.annotations.NotNull;

public class TitleHeaderProperty {
    private final StringObserveValue title = new StringObserveValue();
    private final ObservableValue<Icon> titleIcon = new ObservableValue();
    private final ObservableValue<Icon> stepIcon = new ObservableValue();

    @NotNull
    public StringObserveValue getTitle() {
        StringObserveValue stringObserveValue = this.title;
        if (stringObserveValue == null) {
            TitleHeaderProperty.$$$reportNull$$$0(0);
        }
        return stringObserveValue;
    }

    @NotNull
    public ObservableValue<Icon> getStepIcon() {
        ObservableValue<Icon> observableValue = this.stepIcon;
        if (observableValue == null) {
            TitleHeaderProperty.$$$reportNull$$$0(1);
        }
        return observableValue;
    }

    public ObservableValue<Icon> getTitleIcon() {
        return this.titleIcon;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[2];
        objectArray2[0] = "com/huawei/common/ui/wizard/TitleHeaderProperty";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "getTitle";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "getStepIcon";
                break;
            }
        }
        throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", objectArray));
    }
}

