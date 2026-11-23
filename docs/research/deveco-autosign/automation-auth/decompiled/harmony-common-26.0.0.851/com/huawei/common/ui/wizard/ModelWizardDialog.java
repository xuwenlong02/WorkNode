/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.ide.IdeBundle
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.openapi.ui.DialogWrapper$DialogStyle
 *  com.intellij.openapi.ui.DialogWrapper$DialogWrapperAction
 *  com.intellij.openapi.ui.DialogWrapper$IdeModalityType
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.util.SystemInfo
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.common.ui.wizard;

import com.huawei.common.HarmonyCommonBundle;
import com.huawei.common.ui.binding.BooleanObserveValue;
import com.huawei.common.ui.wizard.DecorateLayout;
import com.huawei.common.ui.wizard.WizardModel;
import com.intellij.ide.BrowserUtil;
import com.intellij.ide.IdeBundle;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.util.SystemInfo;
import java.awt.Component;
import java.awt.Insets;
import java.awt.event.ActionEvent;
import java.net.URL;
import java.util.Objects;
import javax.swing.Action;
import javax.swing.JButton;
import javax.swing.JComponent;
import javax.swing.JPanel;
import javax.swing.JRootPane;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public final class ModelWizardDialog
extends DialogWrapper
implements WizardModel.WizardListener {
    @NotNull
    private final WizardModel wizard;
    @Nullable
    private DecorateLayout decorateLayout;
    @Nullable
    private URL helpUrl;
    private boolean isCanCelUtilCanFinish;

    protected ModelWizardDialog(@NotNull WizardModel wizard, @NotNull DecorateLayout decorateLayout, @Nullable Project project, @Nullable Component parent, @NotNull DialogWrapper.IdeModalityType modalityType) {
        if (wizard == null) {
            ModelWizardDialog.$$$reportNull$$$0(0);
        }
        if (decorateLayout == null) {
            ModelWizardDialog.$$$reportNull$$$0(1);
        }
        if (modalityType == null) {
            ModelWizardDialog.$$$reportNull$$$0(2);
        }
        super(project, parent, true, modalityType);
        this.isCanCelUtilCanFinish = false;
        Objects.requireNonNull(wizard, "wizard should not be null");
        Disposer.register((Disposable)this.getDisposable(), (Disposable)wizard);
        this.wizard = wizard;
        this.wizard.addResultListener(this);
        this.decorateLayout = decorateLayout;
    }

    public void initial() {
        this.init();
    }

    public void setDecorateLayout(@Nullable DecorateLayout decorateLayout) {
        this.decorateLayout = decorateLayout;
    }

    public void setHelpUrl(@Nullable URL helpUrl) {
        this.helpUrl = helpUrl;
    }

    public void setCanCelUtilCanFinish(boolean canCanCelUtilFinish) {
        this.isCanCelUtilCanFinish = canCanCelUtilFinish;
    }

    protected void dispose() {
        super.dispose();
        this.wizard.removeResultListener(this);
    }

    @NotNull
    protected DialogWrapper.DialogStyle getStyle() {
        DialogWrapper.DialogStyle dialogStyle = DialogWrapper.DialogStyle.COMPACT;
        if (dialogStyle == null) {
            ModelWizardDialog.$$$reportNull$$$0(3);
        }
        return dialogStyle;
    }

    @NotNull
    protected JComponent createCenterPanel() {
        JPanel wizardContent = this.wizard.getContentPanel();
        JPanel jPanel = this.decorateLayout == null ? wizardContent : this.decorateLayout.decorate(this.wizard.getTitleHeader(), wizardContent);
        if (jPanel == null) {
            ModelWizardDialog.$$$reportNull$$$0(4);
        }
        return jPanel;
    }

    protected void doHelpAction() {
        if (this.helpUrl != null) {
            BrowserUtil.browse((URL)this.helpUrl);
        }
    }

    public void doCancelAction() {
        this.wizard.cancel();
    }

    public void doOKAction() {
    }

    @Override
    public void onWizardFinished(@NotNull WizardModel.WizardResult result) {
        if (result == null) {
            ModelWizardDialog.$$$reportNull$$$0(5);
        }
        Objects.requireNonNull(result, "wizard result should not be null");
        if (result.isFinished()) {
            super.doOKAction();
        } else {
            super.doCancelAction();
        }
    }

    @NotNull
    protected Action[] createActions() {
        NextAction nextAction = new NextAction();
        PreviousAction prevAction = new PreviousAction();
        FinishAction finishAction = new FinishAction();
        CancelAction cancelAction = new CancelAction(this.isCanCelUtilCanFinish);
        this.getHelpAction().setEnabled(this.helpUrl != null);
        if (this.helpUrl == null) {
            if (SystemInfo.isMac) {
                Action[] actionArray = new Action[]{cancelAction, prevAction, nextAction, finishAction};
                if (actionArray == null) {
                    ModelWizardDialog.$$$reportNull$$$0(6);
                }
                return actionArray;
            }
            Action[] actionArray = new Action[]{prevAction, nextAction, cancelAction, finishAction};
            if (actionArray == null) {
                ModelWizardDialog.$$$reportNull$$$0(7);
            }
            return actionArray;
        }
        if (SystemInfo.isMac) {
            Action[] actionArray = new Action[]{this.getHelpAction(), cancelAction, prevAction, nextAction, finishAction};
            if (actionArray == null) {
                ModelWizardDialog.$$$reportNull$$$0(8);
            }
            return actionArray;
        }
        Action[] actionArray = new Action[]{prevAction, cancelAction, nextAction, finishAction, this.getHelpAction()};
        if (actionArray == null) {
            ModelWizardDialog.$$$reportNull$$$0(9);
        }
        return actionArray;
    }

    @NotNull
    protected Action[] createLeftSideActions() {
        RefreshAction refreshAction = new RefreshAction();
        Action[] actionArray = new Action[]{refreshAction};
        if (actionArray == null) {
            ModelWizardDialog.$$$reportNull$$$0(10);
        }
        return actionArray;
    }

    @Nullable
    public JComponent getPreferredFocusedComponent() {
        return this.wizard.getPreferredFocusComponent();
    }

    protected JButton createJButtonForAction(Action action) {
        JButton button = super.createJButtonForAction(action);
        if (action instanceof ModelWizardDialogAction) {
            ModelWizardDialogAction wizardAction = (ModelWizardDialogAction)((Object)action);
            BooleanObserveValue enableObservable = wizardAction.shouldBeEnabled();
            button.setEnabled((Boolean)enableObservable.get());
            enableObservable.addChangeListener(() -> button.setEnabled((Boolean)enableObservable.get()));
            BooleanObserveValue visibleObservable = wizardAction.shouldBeVisible();
            button.setVisible((Boolean)visibleObservable.get());
            visibleObservable.addChangeListener(() -> button.setVisible((Boolean)visibleObservable.get()));
            BooleanObserveValue shouldBeDefault = wizardAction.shouldBeDefault();
            Runnable shouldBeDefaultRunnable = () -> {
                JRootPane rootPane = this.getRootPane();
                if (rootPane != null && ((Boolean)shouldBeDefault.get()).booleanValue()) {
                    rootPane.setDefaultButton(button);
                }
            };
            shouldBeDefaultRunnable.run();
            shouldBeDefault.addChangeListener(shouldBeDefaultRunnable::run);
        }
        return button;
    }

    protected JButton createHelpButton(@NotNull Insets insets) {
        if (insets == null) {
            ModelWizardDialog.$$$reportNull$$$0(11);
        }
        Action helpAction = this.getHelpAction();
        JButton helpButton = new JButton(helpAction);
        helpButton.setText(HarmonyCommonBundle.message("help.button.text", new Object[0]));
        helpButton.setMargin(insets);
        this.setHelpTooltip(helpButton);
        return helpButton;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 3, 4, 6, 7, 8, 9, 10 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "wizard";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "decorateLayout";
                break;
            }
            case 2: {
                objectArray2 = objectArray3;
                objectArray3[0] = "modalityType";
                break;
            }
            case 3: 
            case 4: 
            case 6: 
            case 7: 
            case 8: 
            case 9: 
            case 10: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/common/ui/wizard/ModelWizardDialog";
                break;
            }
            case 5: {
                objectArray2 = objectArray3;
                objectArray3[0] = "result";
                break;
            }
            case 11: {
                objectArray2 = objectArray3;
                objectArray3[0] = "insets";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/common/ui/wizard/ModelWizardDialog";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[1] = "getStyle";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[1] = "createCenterPanel";
                break;
            }
            case 6: 
            case 7: 
            case 8: 
            case 9: {
                objectArray = objectArray2;
                objectArray2[1] = "createActions";
                break;
            }
            case 10: {
                objectArray = objectArray2;
                objectArray2[1] = "createLeftSideActions";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "<init>";
                break;
            }
            case 3: 
            case 4: 
            case 6: 
            case 7: 
            case 8: 
            case 9: 
            case 10: {
                break;
            }
            case 5: {
                objectArray = objectArray;
                objectArray[2] = "onWizardFinished";
                break;
            }
            case 11: {
                objectArray = objectArray;
                objectArray[2] = "createHelpButton";
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 3, 4, 6, 7, 8, 9, 10 -> new IllegalStateException(string);
        };
    }

    private final class NextAction
    extends ModelWizardDialogAction {
        private static final long serialVersionUID = -274084224579476L;

        NextAction() {
            super(IdeBundle.message((String)"button.wizard.next", (Object[])new Object[0]));
        }

        protected void doAction(ActionEvent e) {
            ModelWizardDialog.this.wizard.goForward();
        }

        @Override
        public BooleanObserveValue shouldBeEnabled() {
            return ModelWizardDialog.this.wizard.canGoForward().and(ModelWizardDialog.this.wizard.onLastStep().not());
        }

        @Override
        public BooleanObserveValue shouldBeVisible() {
            return ModelWizardDialog.this.wizard.onLastStep().not();
        }

        @Override
        public BooleanObserveValue shouldBeDefault() {
            return ModelWizardDialog.this.wizard.canGoForward().and(ModelWizardDialog.this.wizard.onLastStep().not());
        }
    }

    private final class PreviousAction
    extends ModelWizardDialogAction {
        private static final long serialVersionUID = -27672578976L;

        PreviousAction() {
            super(IdeBundle.message((String)"button.wizard.previous", (Object[])new Object[0]));
        }

        protected void doAction(ActionEvent e) {
            ModelWizardDialog.this.wizard.goBack();
        }

        @Override
        @NotNull
        public BooleanObserveValue shouldBeEnabled() {
            BooleanObserveValue booleanObserveValue = ModelWizardDialog.this.wizard.canGoBack();
            if (booleanObserveValue == null) {
                PreviousAction.$$$reportNull$$$0(0);
            }
            return booleanObserveValue;
        }

        @Override
        @NotNull
        public BooleanObserveValue shouldBeVisible() {
            BooleanObserveValue booleanObserveValue = ModelWizardDialog.this.wizard.canGoBack();
            if (booleanObserveValue == null) {
                PreviousAction.$$$reportNull$$$0(1);
            }
            return booleanObserveValue;
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2 = new Object[2];
            objectArray2[0] = "com/huawei/common/ui/wizard/ModelWizardDialog$PreviousAction";
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[1] = "shouldBeEnabled";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[1] = "shouldBeVisible";
                    break;
                }
            }
            throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", objectArray));
        }
    }

    private final class FinishAction
    extends ModelWizardDialogAction {
        private static final long serialVersionUID = -274147685876L;

        FinishAction() {
            super(IdeBundle.message((String)"button.finish", (Object[])new Object[0]));
        }

        protected void doAction(ActionEvent e) {
            ModelWizardDialog.this.wizard.goForward();
        }

        @Override
        public BooleanObserveValue shouldBeEnabled() {
            return ModelWizardDialog.this.wizard.onLastStep().and(ModelWizardDialog.this.wizard.canGoForward());
        }

        @Override
        public BooleanObserveValue shouldBeVisible() {
            return ModelWizardDialog.this.wizard.onLastStep().and(ModelWizardDialog.this.wizard.canGoForward());
        }

        @Override
        @NotNull
        public BooleanObserveValue shouldBeDefault() {
            BooleanObserveValue booleanObserveValue = ModelWizardDialog.this.wizard.onLastStep();
            if (booleanObserveValue == null) {
                FinishAction.$$$reportNull$$$0(0);
            }
            return booleanObserveValue;
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/common/ui/wizard/ModelWizardDialog$FinishAction", "shouldBeDefault"));
        }
    }

    private final class CancelAction
    extends ModelWizardDialogAction {
        private static final long serialVersionUID = -242118079476L;
        private final boolean canCancelUtilCanFinish;

        private CancelAction(boolean canCancelUtilCanFinish) {
            super(IdeBundle.message((String)"button.cancel", (Object[])new Object[0]));
            this.canCancelUtilCanFinish = canCancelUtilCanFinish;
        }

        protected void doAction(ActionEvent e) {
            ModelWizardDialog.this.doCancelAction();
        }

        @Override
        public BooleanObserveValue shouldBeEnabled() {
            if (this.canCancelUtilCanFinish) {
                return ModelWizardDialog.this.wizard.onLastStep().and(ModelWizardDialog.this.wizard.canGoForward()).not();
            }
            return new BooleanObserveValue(true);
        }

        @Override
        public BooleanObserveValue shouldBeVisible() {
            if (this.canCancelUtilCanFinish) {
                return ModelWizardDialog.this.wizard.onLastStep().and(ModelWizardDialog.this.wizard.canGoForward()).not();
            }
            return new BooleanObserveValue(false);
        }
    }

    private final class RefreshAction
    extends ModelWizardDialogAction {
        private static final long serialVersionUID = -27408558154353L;

        RefreshAction() {
            super("Refresh");
        }

        protected void doAction(ActionEvent e) {
            ModelWizardDialog.this.wizard.getCurrentStep().refresh();
        }

        @Override
        @NotNull
        public BooleanObserveValue shouldBeEnabled() {
            BooleanObserveValue booleanObserveValue = ModelWizardDialog.this.wizard.canRefresh();
            if (booleanObserveValue == null) {
                RefreshAction.$$$reportNull$$$0(0);
            }
            return booleanObserveValue;
        }

        @Override
        @NotNull
        public BooleanObserveValue shouldBeVisible() {
            BooleanObserveValue booleanObserveValue = ModelWizardDialog.this.wizard.canRefresh();
            if (booleanObserveValue == null) {
                RefreshAction.$$$reportNull$$$0(1);
            }
            return booleanObserveValue;
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2 = new Object[2];
            objectArray2[0] = "com/huawei/common/ui/wizard/ModelWizardDialog$RefreshAction";
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[1] = "shouldBeEnabled";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[1] = "shouldBeVisible";
                    break;
                }
            }
            throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", objectArray));
        }
    }

    private abstract class ModelWizardDialogAction
    extends DialogWrapper.DialogWrapperAction {
        private static final long serialVersionUID = -2322368815679476L;

        ModelWizardDialogAction(String name) {
            if (name == null) {
                ModelWizardDialogAction.$$$reportNull$$$0(0);
            }
            super((DialogWrapper)ModelWizardDialog.this, name);
        }

        public abstract BooleanObserveValue shouldBeEnabled();

        @NotNull
        public BooleanObserveValue shouldBeVisible() {
            return new BooleanObserveValue(true);
        }

        @NotNull
        public BooleanObserveValue shouldBeDefault() {
            return new BooleanObserveValue(false);
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "name", "com/huawei/common/ui/wizard/ModelWizardDialog$ModelWizardDialogAction", "<init>"));
        }
    }
}

