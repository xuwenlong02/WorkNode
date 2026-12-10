/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper$IdeModalityType
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.common.ui.wizard;

import com.huawei.common.ui.wizard.HeaderDecorateLayout;
import com.huawei.common.ui.wizard.ModelWizardDialog;
import com.huawei.common.ui.wizard.WizardModel;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Toolkit;
import java.net.URL;
import javax.swing.JComponent;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public final class WizardDialogBuilder {
    private static final float SCREEN_PERCENT = 0.8f;
    @NotNull
    private final WizardModel wizard;
    @NotNull
    private final String title;
    @Nullable
    private Component parent;
    @Nullable
    private Project project;
    @Nullable
    private URL helpUrl;
    @NotNull
    private DialogWrapper.IdeModalityType modalityType;
    @Nullable
    private Dimension minimumSize;
    @Nullable
    private Dimension preferredSize;
    private boolean canCanCelUntilFinish;

    public WizardDialogBuilder(@NotNull WizardModel wizard, @NotNull String title) {
        if (wizard == null) {
            WizardDialogBuilder.$$$reportNull$$$0(0);
        }
        if (title == null) {
            WizardDialogBuilder.$$$reportNull$$$0(1);
        }
        this(wizard, title, null);
    }

    public WizardDialogBuilder(@NotNull WizardModel wizard, @NotNull String title, @Nullable Component parent) {
        if (wizard == null) {
            WizardDialogBuilder.$$$reportNull$$$0(2);
        }
        if (title == null) {
            WizardDialogBuilder.$$$reportNull$$$0(3);
        }
        this.modalityType = DialogWrapper.IdeModalityType.IDE;
        this.canCanCelUntilFinish = false;
        this.wizard = wizard;
        this.title = title;
        this.parent = parent;
    }

    public WizardDialogBuilder setProject(@Nullable Project project) {
        this.project = project;
        return this;
    }

    public WizardDialogBuilder setModalityType(@NotNull DialogWrapper.IdeModalityType modalityType) {
        if (modalityType == null) {
            WizardDialogBuilder.$$$reportNull$$$0(4);
        }
        this.modalityType = modalityType;
        return this;
    }

    public void setMinimumSize(@Nullable Dimension minimumSize) {
        this.minimumSize = minimumSize;
    }

    public WizardDialogBuilder setPreferredSize(@Nullable Dimension preferredSize) {
        this.preferredSize = preferredSize;
        return this;
    }

    public void setHelpUrl(@Nullable URL helpUrl) {
        this.helpUrl = helpUrl;
    }

    public void setCanCelUntilFinish(boolean canCanCelUntilFinish) {
        this.canCanCelUntilFinish = canCanCelUntilFinish;
    }

    public ModelWizardDialog build() {
        HeaderDecorateLayout headerDecorateLayout = new HeaderDecorateLayout();
        if (this.minimumSize == null) {
            this.minimumSize = headerDecorateLayout.getDefaultMinSize();
        }
        if (this.preferredSize == null) {
            this.preferredSize = headerDecorateLayout.getDefaultPreferredSize();
        }
        ModelWizardDialog dialog = new ModelWizardDialog(this.wizard, headerDecorateLayout, this.project, this.parent, this.modalityType);
        dialog.setTitle(this.title);
        dialog.setHelpUrl(this.helpUrl);
        dialog.setCanCelUtilCanFinish(this.canCanCelUntilFinish);
        dialog.initial();
        JComponent contentPanel = dialog.getContentPanel();
        if (contentPanel != null) {
            contentPanel.setMinimumSize(WizardDialogBuilder.getClampedSize(this.minimumSize));
            contentPanel.setPreferredSize(WizardDialogBuilder.getClampedSize(this.preferredSize));
        }
        return dialog;
    }

    @NotNull
    private static Dimension getClampedSize(Dimension size) {
        Dimension screenSize = Toolkit.getDefaultToolkit().getScreenSize();
        return new Dimension(Math.min(size.width, (int)((float)screenSize.width * 0.8f)), Math.min(size.height, (int)((float)screenSize.height * 0.8f)));
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "wizard";
                break;
            }
            case 1: 
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "title";
                break;
            }
            case 4: {
                objectArray2 = objectArray3;
                objectArray3[0] = "modalityType";
                break;
            }
        }
        objectArray2[1] = "com/huawei/common/ui/wizard/WizardDialogBuilder";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "<init>";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[2] = "setModalityType";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

