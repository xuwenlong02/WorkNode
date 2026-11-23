/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.collect.ImmutableList
 *  com.intellij.openapi.Disposable
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.common.ui.wizard;

import com.google.common.collect.ImmutableList;
import com.huawei.common.ui.binding.BooleanObserveValue;
import com.huawei.common.ui.wizard.WizardOptionDataModel;
import com.intellij.openapi.Disposable;
import java.util.Collection;
import javax.swing.Action;
import javax.swing.Icon;
import javax.swing.JComponent;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public abstract class WizardModelStep<M extends WizardOptionDataModel>
implements Disposable {
    @NotNull
    private final M model;
    @NotNull
    private final String title;
    @Nullable
    private Icon icon;

    protected WizardModelStep(@NotNull M model, @NotNull String title) {
        if (model == null) {
            WizardModelStep.$$$reportNull$$$0(0);
        }
        if (title == null) {
            WizardModelStep.$$$reportNull$$$0(1);
        }
        this(model, title, null);
    }

    protected WizardModelStep(@NotNull M model, @NotNull String title, @Nullable Icon icon) {
        if (model == null) {
            WizardModelStep.$$$reportNull$$$0(2);
        }
        if (title == null) {
            WizardModelStep.$$$reportNull$$$0(3);
        }
        this.model = model;
        this.title = title;
        this.icon = icon;
    }

    @NotNull
    public final String getTitle() {
        String string = this.title;
        if (string == null) {
            WizardModelStep.$$$reportNull$$$0(4);
        }
        return string;
    }

    @Nullable
    public Icon getIcon() {
        return this.icon;
    }

    protected final void setIcon(@Nullable Icon icon) {
        this.icon = icon;
    }

    @NotNull
    public abstract JComponent getComponent();

    @Nullable
    protected JComponent getPreferredFocusComponent() {
        return null;
    }

    @NotNull
    protected final M getModel() {
        M m = this.model;
        if (m == null) {
            WizardModelStep.$$$reportNull$$$0(5);
        }
        return m;
    }

    @NotNull
    protected Collection<? extends WizardModelStep<?>> createDependentSteps() {
        ImmutableList immutableList = ImmutableList.of();
        if (immutableList == null) {
            WizardModelStep.$$$reportNull$$$0(6);
        }
        return immutableList;
    }

    protected void onWizardStarting() {
    }

    protected void onFinish() {
    }

    protected boolean shouldShow() {
        return true;
    }

    @NotNull
    protected BooleanObserveValue canGoForward() {
        return new BooleanObserveValue(true);
    }

    protected boolean canGoBack() {
        return true;
    }

    protected void onEntering() {
    }

    protected void onProceeding() {
    }

    protected void onBack() {
    }

    @Nullable
    protected Action getExtraAction() {
        return null;
    }

    public void refresh() {
    }

    public boolean isNeedRefresh() {
        return false;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 4, 5, 6 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "model";
                break;
            }
            case 1: 
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "title";
                break;
            }
            case 4: 
            case 5: 
            case 6: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/common/ui/wizard/WizardModelStep";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/common/ui/wizard/WizardModelStep";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[1] = "getTitle";
                break;
            }
            case 5: {
                objectArray = objectArray2;
                objectArray2[1] = "getModel";
                break;
            }
            case 6: {
                objectArray = objectArray2;
                objectArray2[1] = "createDependentSteps";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "<init>";
                break;
            }
            case 4: 
            case 5: 
            case 6: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 4, 5, 6 -> new IllegalStateException(string);
        };
    }

    public static abstract class WithoutModel
    extends WizardModelStep<SimpleModel> {
        public WithoutModel(@NotNull String title) {
            if (title == null) {
                WithoutModel.$$$reportNull$$$0(0);
            }
            super(new SimpleModel(), title);
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "title", "com/huawei/common/ui/wizard/WizardModelStep$WithoutModel", "<init>"));
        }
    }

    protected static class SimpleModel
    extends WizardOptionDataModel {
        protected SimpleModel() {
        }

        @Override
        protected void onFinish() {
        }

        public void dispose() {
        }
    }
}

