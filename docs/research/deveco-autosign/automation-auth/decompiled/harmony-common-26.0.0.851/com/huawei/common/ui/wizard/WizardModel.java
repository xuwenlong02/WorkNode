/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.wm.IdeFocusManager
 *  com.intellij.util.containers.Stack
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.common.ui.wizard;

import com.huawei.common.ui.binding.Bindings;
import com.huawei.common.ui.binding.BooleanObserveValue;
import com.huawei.common.ui.binding.ObservableValue;
import com.huawei.common.ui.wizard.TitleHeaderProperty;
import com.huawei.common.ui.wizard.WizardModelStep;
import com.huawei.common.ui.wizard.WizardOptionDataModel;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.wm.IdeFocusManager;
import com.intellij.util.containers.Stack;
import java.awt.CardLayout;
import java.awt.Component;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import javax.swing.Action;
import javax.swing.JComponent;
import javax.swing.JPanel;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class WizardModel
implements Disposable {
    private final List<WizardModelStep<?>> steps;
    private final Map<WizardModelStep<?>, WizardModelStep<?>> stepOwners;
    private final Bindings bindings;
    private final BooleanObserveValue canRefresh;
    private final BooleanObserveValue canGoBack;
    private final BooleanObserveValue canGoForward;
    private final BooleanObserveValue onLastStep;
    private final ObservableValue<Action> extraAction;
    private final Stack<WizardModelStep<?>> prevSteps;
    private final TitleHeaderProperty titleHeader;
    private final CardLayout contentLayout;
    private final JPanel contentPanel;
    private final List<WizardListener> wizardListeners;
    private int currIndex;

    public WizardModel(@NotNull Collection<WizardModelStep<?>> steps) {
        boolean bl;
        if (steps == null) {
            WizardModel.$$$reportNull$$$0(0);
        }
        this.stepOwners = new HashMap();
        this.bindings = new Bindings();
        this.canRefresh = new BooleanObserveValue();
        this.canGoBack = new BooleanObserveValue();
        this.canGoForward = new BooleanObserveValue();
        this.onLastStep = new BooleanObserveValue();
        this.extraAction = new ObservableValue();
        this.prevSteps = new Stack();
        this.titleHeader = new TitleHeaderProperty();
        this.contentLayout = new CardLayout();
        this.wizardListeners = new ArrayList<WizardListener>(1);
        this.currIndex = -1;
        Objects.requireNonNull(steps, "wizard steps should not be null");
        this.contentPanel = new JPanel(this.contentLayout);
        this.steps = new ArrayList(steps.size());
        for (WizardModelStep<?> wizardModelStep : steps) {
            this.addStep(wizardModelStep);
        }
        this.canGoForward.addChangeListener(() -> {
            if (((Boolean)this.canGoForward.get()).booleanValue()) {
                this.onLastStep.set(this.isOnLastVisibleStep());
            }
        });
        HashSet seenModels = new HashSet();
        for (WizardModelStep<?> wizardModelStep : steps) {
            Disposer.register((Disposable)this, wizardModelStep);
            Object model = wizardModelStep.getModel();
            if (!seenModels.add(model)) continue;
            Disposer.register((Disposable)this, model);
        }
        boolean bl2 = false;
        for (WizardModelStep<?> step : steps) {
            step.onWizardStarting();
            if (bl || !this.shouldShowStep(step)) continue;
            bl = true;
        }
        if (!bl) {
            this.currIndex = 1;
            Disposer.dispose((Disposable)this);
            throw new IllegalStateException("Trying to create a wizard but no steps are visible");
        }
        this.moveForward();
    }

    @NotNull
    public BooleanObserveValue canRefresh() {
        BooleanObserveValue booleanObserveValue = this.canRefresh;
        if (booleanObserveValue == null) {
            WizardModel.$$$reportNull$$$0(1);
        }
        return booleanObserveValue;
    }

    @NotNull
    public BooleanObserveValue canGoBack() {
        BooleanObserveValue booleanObserveValue = this.canGoBack;
        if (booleanObserveValue == null) {
            WizardModel.$$$reportNull$$$0(2);
        }
        return booleanObserveValue;
    }

    @NotNull
    public BooleanObserveValue canGoForward() {
        BooleanObserveValue booleanObserveValue = this.canGoForward;
        if (booleanObserveValue == null) {
            WizardModel.$$$reportNull$$$0(3);
        }
        return booleanObserveValue;
    }

    @NotNull
    public BooleanObserveValue onLastStep() {
        BooleanObserveValue booleanObserveValue = this.onLastStep;
        if (booleanObserveValue == null) {
            WizardModel.$$$reportNull$$$0(4);
        }
        return booleanObserveValue;
    }

    @NotNull
    public TitleHeaderProperty getTitleHeader() {
        TitleHeaderProperty titleHeaderProperty = this.titleHeader;
        if (titleHeaderProperty == null) {
            WizardModel.$$$reportNull$$$0(5);
        }
        return titleHeaderProperty;
    }

    @Nullable
    public JComponent getPreferredFocusComponent() {
        if (this.isFinished()) {
            return null;
        }
        WizardModelStep<?> step = this.getCurrentStep();
        return step.getPreferredFocusComponent();
    }

    private void addStep(WizardModelStep<?> step) {
        Objects.requireNonNull(step, "wizard step should not be null");
        this.contentPanel.add((Component)step.getComponent(), Integer.toString(this.steps.size()));
        this.steps.add(step);
        for (WizardModelStep<?> subStep : step.createDependentSteps()) {
            this.stepOwners.put(subStep, step);
            this.addStep(subStep);
        }
    }

    @NotNull
    public WizardModelStep<?> getCurrentStep() {
        if (this.currIndex >= 0 && this.currIndex < this.steps.size()) {
            WizardModelStep<?> wizardModelStep = this.steps.get(this.currIndex);
            if (wizardModelStep == null) {
                WizardModel.$$$reportNull$$$0(6);
            }
            return wizardModelStep;
        }
        WizardModelStep<?> wizardModelStep = this.steps.get(0);
        if (wizardModelStep == null) {
            WizardModel.$$$reportNull$$$0(7);
        }
        return wizardModelStep;
    }

    @NotNull
    public ObservableValue<Action> getExtraAction() {
        ObservableValue<Action> observableValue = this.extraAction;
        if (observableValue == null) {
            WizardModel.$$$reportNull$$$0(8);
        }
        return observableValue;
    }

    @NotNull
    public JPanel getContentPanel() {
        JPanel jPanel = this.contentPanel;
        if (jPanel == null) {
            WizardModel.$$$reportNull$$$0(9);
        }
        return jPanel;
    }

    private void moveForward() {
        if (this.isFinished()) {
            return;
        }
        WizardModelStep<?> currStep = null;
        if (this.currIndex >= 0) {
            currStep = this.steps.get(this.currIndex);
            if (!((Boolean)this.canGoForward.get()).booleanValue()) {
                return;
            }
            currStep.onProceeding();
        }
        WizardModelStep<?> nextStep = null;
        int nextIndex = this.currIndex;
        while (++nextIndex < this.steps.size()) {
            WizardModelStep<?> step = this.steps.get(nextIndex);
            if (!this.shouldShowStep(step)) continue;
            nextStep = step;
            break;
        }
        if (currStep != null) {
            this.prevSteps.add(currStep);
        }
        if (nextStep != null) {
            nextStep.onEntering();
            this.currIndex = nextIndex;
            this.updateNavigationProperties();
            this.showCurrentStep();
        } else {
            this.handleFinished(WizardResult.FINISHED);
        }
    }

    public void goForward() {
        this.moveForward();
    }

    public void goBack() {
        this.ensureWizardIsRunning();
        if (this.prevSteps.empty()) {
            throw new IllegalStateException("Calling back on wizard without any previous pages");
        }
        if (!((Boolean)this.canGoBack.get()).booleanValue()) {
            return;
        }
        WizardModelStep pop = (WizardModelStep)this.prevSteps.pop();
        this.currIndex = this.steps.indexOf(pop);
        this.updateNavigationProperties();
        this.showCurrentStep();
        pop.onBack();
    }

    public void cancel() {
        this.ensureWizardIsRunning();
        this.handleFinished(WizardResult.CANCELLED);
    }

    public void addResultListener(@NotNull WizardListener listener) {
        if (listener == null) {
            WizardModel.$$$reportNull$$$0(10);
        }
        this.wizardListeners.add(listener);
    }

    public void removeResultListener(@NotNull WizardListener listener) {
        if (listener == null) {
            WizardModel.$$$reportNull$$$0(11);
        }
        this.wizardListeners.remove(listener);
    }

    public boolean isFinished() {
        return this.currIndex >= this.steps.size();
    }

    private void ensureWizardIsRunning() {
        if (this.isFinished()) {
            throw new IllegalStateException("Invalid operation attempted after wizard already finished");
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void handleFinished(@NotNull WizardResult result) {
        if (result == null) {
            WizardModel.$$$reportNull$$$0(12);
        }
        try {
            if (result != WizardResult.FINISHED) {
                return;
            }
            HashSet seenModels = new HashSet();
            for (WizardModelStep<?> step : this.prevSteps) {
                Object model = step.getModel();
                if (!seenModels.add(model)) continue;
                ((WizardOptionDataModel)model).onFinish();
            }
            for (WizardModelStep<?> step : this.steps) {
                step.onFinish();
            }
        }
        finally {
            this.currIndex = this.steps.size();
            this.prevSteps.clear();
            this.canGoForward.set(false);
            this.canGoBack.set(false);
            this.onLastStep.set(false);
            this.canRefresh.set(false);
            for (WizardListener listener : this.getWizardListeners()) {
                listener.onWizardFinished(result);
            }
        }
    }

    private List<WizardListener> getWizardListeners() {
        return new ArrayList<WizardListener>(this.wizardListeners);
    }

    private void showCurrentStep() {
        WizardModelStep<?> step = this.getCurrentStep();
        this.titleHeader.getTitle().set(step.getTitle());
        this.titleHeader.getStepIcon().set(step.getIcon());
        this.extraAction.set(step.getExtraAction());
        this.contentLayout.show(this.contentPanel, Integer.toString(this.currIndex));
        JComponent focusedComponent = step.getPreferredFocusComponent();
        if (focusedComponent != null) {
            IdeFocusManager.findInstanceByComponent((Component)focusedComponent).requestFocus((Component)focusedComponent, false);
        }
    }

    private void updateNavigationProperties() {
        this.onLastStep.set(this.isOnLastVisibleStep());
        WizardModelStep<?> step = this.getCurrentStep();
        this.canGoBack.set(!this.prevSteps.empty() && step.canGoBack());
        this.canGoForward.set((Boolean)step.canGoForward().get());
        this.bindings.releaseBindingByDest(this.canGoForward);
        this.bindings.bind(step.canGoForward(), this.canGoForward);
        this.canRefresh.set(step.isNeedRefresh());
    }

    private boolean shouldShowStep(WizardModelStep<?> step) {
        WizardModelStep<?> currStep = step;
        do {
            if (currStep.shouldShow()) continue;
            return false;
        } while ((currStep = this.stepOwners.get(currStep)) != null);
        return true;
    }

    private boolean isOnLastVisibleStep() {
        for (int i = this.currIndex + 1; i < this.steps.size(); ++i) {
            WizardModelStep<?> step = this.steps.get(i);
            if (!this.shouldShowStep(step)) continue;
            return false;
        }
        return true;
    }

    public void dispose() {
        this.bindings.dispose();
        this.wizardListeners.clear();
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 1, 2, 3, 4, 5, 6, 7, 8, 9 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "steps";
                break;
            }
            case 1: 
            case 2: 
            case 3: 
            case 4: 
            case 5: 
            case 6: 
            case 7: 
            case 8: 
            case 9: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/common/ui/wizard/WizardModel";
                break;
            }
            case 10: 
            case 11: {
                objectArray2 = objectArray3;
                objectArray3[0] = "listener";
                break;
            }
            case 12: {
                objectArray2 = objectArray3;
                objectArray3[0] = "result";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/common/ui/wizard/WizardModel";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "canRefresh";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[1] = "canGoBack";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[1] = "canGoForward";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[1] = "onLastStep";
                break;
            }
            case 5: {
                objectArray = objectArray2;
                objectArray2[1] = "getTitleHeader";
                break;
            }
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[1] = "getCurrentStep";
                break;
            }
            case 8: {
                objectArray = objectArray2;
                objectArray2[1] = "getExtraAction";
                break;
            }
            case 9: {
                objectArray = objectArray2;
                objectArray2[1] = "getContentPanel";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "<init>";
                break;
            }
            case 1: 
            case 2: 
            case 3: 
            case 4: 
            case 5: 
            case 6: 
            case 7: 
            case 8: 
            case 9: {
                break;
            }
            case 10: {
                objectArray = objectArray;
                objectArray[2] = "addResultListener";
                break;
            }
            case 11: {
                objectArray = objectArray;
                objectArray[2] = "removeResultListener";
                break;
            }
            case 12: {
                objectArray = objectArray;
                objectArray[2] = "handleFinished";
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 1, 2, 3, 4, 5, 6, 7, 8, 9 -> new IllegalStateException(string);
        };
    }

    public static enum WizardResult {
        FINISHED,
        CANCELLED;


        public boolean isFinished() {
            return this == FINISHED;
        }
    }

    public static interface WizardListener {
        default public void onWizardFinished(@NotNull WizardResult result) {
            if (result == null) {
                WizardListener.$$$reportNull$$$0(0);
            }
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "result", "com/huawei/common/ui/wizard/WizardModel$WizardListener", "onWizardFinished"));
        }
    }
}

