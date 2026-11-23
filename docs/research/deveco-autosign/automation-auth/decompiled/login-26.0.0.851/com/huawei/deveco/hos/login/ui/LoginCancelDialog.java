/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.CommonBundle
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.openapi.ui.DialogWrapper$DialogWrapperAction
 *  com.intellij.openapi.util.NlsContexts$Label
 *  com.intellij.ui.components.JBLabel
 *  com.intellij.util.ui.JBFont
 *  com.intellij.util.ui.JBUI$Borders
 *  com.intellij.util.ui.JBUI$Panels
 *  org.jetbrains.annotations.NonNls
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.hos.login.ui;

import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.util.Icons;
import com.intellij.CommonBundle;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.util.NlsContexts;
import com.intellij.ui.components.JBLabel;
import com.intellij.util.ui.JBFont;
import com.intellij.util.ui.JBUI;
import java.awt.Component;
import java.awt.event.ActionEvent;
import javax.swing.Box;
import javax.swing.JComponent;
import javax.swing.border.Border;
import org.jetbrains.annotations.NonNls;
import org.jetbrains.annotations.Nullable;

public class LoginCancelDialog
extends DialogWrapper {
    public LoginCancelDialog(Project project) {
        super(project, false);
        this.setResizable(false);
        this.initPanel();
        this.setModal(true);
        this.getWindow().setIconImage(Icons.getCancelLogoutLogo());
        this.init();
    }

    private void onOK() {
        HiAiLoginService.setCancel(true);
        this.close(0);
    }

    protected void createDefaultActions() {
        super.createDefaultActions();
        this.myCancelAction = new DialogWrapper.DialogWrapperAction(I18nBundle.message("HELP", new Object[0])){
            {
                this.putValue("ShortDescription", I18nBundle.message("HELP", new Object[0]));
            }

            protected void doAction(ActionEvent event) {
                CommonUtils.openURL(IdeProperties.getLoginFaqUrl());
            }
        };
        this.myOKAction = new DialogWrapper.DialogWrapperAction(CommonBundle.getOkButtonText()){
            {
                this.putValue("DefaultAction", Boolean.TRUE);
            }

            protected void doAction(ActionEvent event) {
                LoginCancelDialog.this.onOK();
            }
        };
    }

    private void addLine(JComponent panel, @NlsContexts.Label String text) {
        this.addLine(panel, text, LoginCancelDialog.getDefaultTextFont());
    }

    private void addLine(JComponent panel, @NlsContexts.Label String text, JBFont font) {
        JBLabel label = new JBLabel(text).withFont(font);
        panel.add((Component)label);
    }

    private static void addEmptyLine(Box box) {
        box.add(Box.createVerticalStrut(18));
    }

    private static JBFont getDefaultTextFont() {
        return JBFont.medium();
    }

    private void initPanel() {
        this.setTitle(I18nBundle.message("AI_LOGIN_CANCEL_TITLE", new Object[0]));
    }

    @NonNls
    private Box getText() {
        Box lines = Box.createVerticalBox();
        this.addLine(lines, I18nBundle.message("REASON_TOP", new Object[0]));
        LoginCancelDialog.addEmptyLine(lines);
        return lines;
    }

    @Nullable
    protected JComponent createCenterPanel() {
        Box box = this.getText();
        box.setBorder((Border)JBUI.Borders.empty((int)20, (int)50, (int)0, (int)70));
        return JBUI.Panels.simplePanel().addToCenter((Component)box);
    }
}

