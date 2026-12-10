/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.errorprone.annotations.concurrent.GuardedBy
 *  com.intellij.icons.AllIcons$General
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.ui.components.JBLabel
 *  com.intellij.util.ui.JBUI$Borders
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.common.ui.validate;

import com.google.errorprone.annotations.concurrent.GuardedBy;
import com.huawei.common.ui.binding.BooleanObserveValue;
import com.huawei.common.ui.binding.ObservableValue;
import com.huawei.common.ui.validate.Severity;
import com.huawei.common.ui.validate.ValidateResult;
import com.huawei.common.ui.validate.Validator;
import com.intellij.icons.AllIcons;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.ui.components.JBLabel;
import com.intellij.util.ui.JBUI;
import java.awt.BorderLayout;
import java.awt.Component;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.border.Border;
import org.jetbrains.annotations.Nullable;

public class ValidatorPanel
extends JPanel
implements Disposable {
    private static final long serialVersionUID = -38274085581463331L;
    private static final String BLANK = "<html></html>";
    private final JLabel validationLabel;
    private final Object lock = new Object();
    @GuardedBy(value="lock")
    private final List<Validator<?>> errorValidators = new ArrayList();
    @GuardedBy(value="lock")
    private final List<Validator<?>> warnValidators = new ArrayList();
    private final BooleanObserveValue hasNotError = new BooleanObserveValue(true);
    private final BooleanObserveValue hasWarn = new BooleanObserveValue(false);

    public ValidatorPanel(JComponent innerPanel) {
        this.setLayout(new BorderLayout());
        this.add((Component)innerPanel, "Center");
        JPanel southPanel = new JPanel(new BorderLayout());
        southPanel.setBorder((Border)JBUI.Borders.empty((int)10, (int)10, (int)0, (int)0));
        this.validationLabel = new JBLabel();
        this.validationLabel.setIcon(null);
        this.validationLabel.setText(BLANK);
        southPanel.add(this.validationLabel);
        this.add((Component)southPanel, "South");
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void addValidator(Validator<?> validator) {
        validator.value().addUpdateListener((oldValue, newValue) -> this.checkValue());
        Object object = this.lock;
        synchronized (object) {
            this.errorValidators.add(validator);
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void addWarnValidator(Validator<ObservableValue<?>> validator) {
        validator.value().addUpdateListener((oldValue, newValue) -> this.checkValue());
        Object object = this.lock;
        synchronized (object) {
            this.warnValidators.add(validator);
        }
    }

    public BooleanObserveValue hasNotError() {
        return this.hasNotError;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private Collection<Validator<?>> getValidators() {
        Object object = this.lock;
        synchronized (object) {
            return new ArrayList(this.errorValidators);
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void checkValue() {
        boolean nowarning = true;
        Collection<Validator<?>> validators = this.getValidators();
        for (Validator<?> errorValidator : validators) {
            ValidateResult validateResult = errorValidator.validateSeverity();
            if (Severity.ERROR == validateResult.getSeverity()) {
                this.validationLabel.setIcon(AllIcons.General.BalloonError);
                this.validationLabel.setText(validateResult.getMessage());
                this.hasNotError.set(false);
                return;
            }
            if (nowarning && Severity.WARNING == validateResult.getSeverity()) {
                nowarning = false;
                this.validationLabel.setIcon(AllIcons.General.BalloonWarning);
                this.validationLabel.setText(validateResult.getMessage());
                this.hasWarn.set(true);
            }
            if (Severity.INFO != validateResult.getSeverity()) continue;
            this.validationLabel.setIcon(AllIcons.General.BalloonInformation);
            this.validationLabel.setText(validateResult.getMessage());
        }
        String msg = this.getValidatorMsg(validators);
        if (StringUtil.isNotEmpty((String)msg)) {
            this.validationLabel.setIcon(AllIcons.General.BalloonError);
            this.validationLabel.setText(msg);
            this.hasNotError.set(false);
            return;
        }
        this.hasNotError.set(true);
        if (!nowarning) {
            return;
        }
        Object object = this.lock;
        synchronized (object) {
            msg = this.getValidatorMsg(this.warnValidators);
        }
        if (StringUtil.isNotEmpty((String)msg)) {
            this.validationLabel.setIcon(AllIcons.General.BalloonWarning);
            this.validationLabel.setText(msg);
            this.hasWarn.set(true);
            return;
        }
        this.hasWarn.set(false);
        this.validationLabel.setIcon(null);
        this.validationLabel.setText(null);
    }

    @Nullable
    private String getValidatorMsg(Collection<Validator<?>> validators) {
        for (Validator<?> validator : validators) {
            String validateMsg = validator.validate();
            if (!StringUtil.isNotEmpty((String)validateMsg)) continue;
            return validateMsg;
        }
        return null;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void dispose() {
        Object object = this.lock;
        synchronized (object) {
            this.warnValidators.clear();
            this.errorValidators.clear();
        }
    }
}

