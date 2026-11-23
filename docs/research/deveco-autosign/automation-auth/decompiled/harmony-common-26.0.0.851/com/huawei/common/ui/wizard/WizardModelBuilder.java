/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.collect.Lists
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.common.ui.wizard;

import com.google.common.collect.Lists;
import com.huawei.common.ui.wizard.WizardModel;
import com.huawei.common.ui.wizard.WizardModelStep;
import java.util.List;
import org.jetbrains.annotations.NotNull;

public class WizardModelBuilder {
    private final List<WizardModelStep<?>> steps = Lists.newArrayList();

    public void addStep(@NotNull WizardModelStep<?> step) {
        if (step == null) {
            WizardModelBuilder.$$$reportNull$$$0(0);
        }
        this.steps.add(step);
    }

    public WizardModel build() {
        return new WizardModel(this.steps);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "step", "com/huawei/common/ui/wizard/WizardModelBuilder", "addStep"));
    }
}

