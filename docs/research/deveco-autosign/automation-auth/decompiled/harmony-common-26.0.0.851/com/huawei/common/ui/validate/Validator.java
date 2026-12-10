/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.common.ui.validate;

import com.huawei.common.ui.binding.ObservableValue;
import com.huawei.common.ui.validate.Severity;
import com.huawei.common.ui.validate.Validate;
import com.huawei.common.ui.validate.ValidateFunction;
import com.huawei.common.ui.validate.ValidateResult;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public final class Validator<T> {
    private final ObservableValue<T> value;
    private final List<Validate<T>> validates;
    private final Map<Validate<T>, String> constrains;
    private final List<ValidateFunction<T>> validateFunctions;

    public Validator(@NotNull ObservableValue<T> value) {
        if (value == null) {
            Validator.$$$reportNull$$$0(0);
        }
        this.validates = new ArrayList<Validate<T>>();
        this.constrains = new HashMap<Validate<T>, String>();
        this.validateFunctions = new ArrayList<ValidateFunction<T>>();
        this.value = value;
    }

    @NotNull
    public ObservableValue<T> value() {
        ObservableValue<T> observableValue = this.value;
        if (observableValue == null) {
            Validator.$$$reportNull$$$0(1);
        }
        return observableValue;
    }

    public void addConstrain(Validate<T> validate, String msg) {
        this.constrains.put(validate, msg);
        this.validates.add(validate);
    }

    @Nullable
    public final String validate() {
        for (Validate<T> validate : this.validates) {
            if (!validate.verify(this.value)) continue;
            return this.constrains.get(validate);
        }
        return null;
    }

    public final void addConstrain(ValidateFunction<T> validateFunction) {
        this.validateFunctions.add(validateFunction);
    }

    public final ValidateResult validateSeverity() {
        for (ValidateFunction<T> validateFunction : this.validateFunctions) {
            ValidateResult validate = validateFunction.validate(this.value.get());
            if (validate.getSeverity() == Severity.OK) continue;
            return validate;
        }
        return ValidateResult.correct();
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 1 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "value";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/common/ui/validate/Validator";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/common/ui/validate/Validator";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "value";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "<init>";
                break;
            }
            case 1: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 1 -> new IllegalStateException(string);
        };
    }
}

