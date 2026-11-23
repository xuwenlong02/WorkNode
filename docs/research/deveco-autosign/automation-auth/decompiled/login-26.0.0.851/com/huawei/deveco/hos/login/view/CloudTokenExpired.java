/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.uiDesigner.core.GridConstraints
 *  com.intellij.uiDesigner.core.GridLayoutManager
 *  com.intellij.uiDesigner.core.Spacer
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.hos.login.view;

import com.huawei.deveco.hos.login.LogSubject;
import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.ui.LogoutDialog;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.uiDesigner.core.GridConstraints;
import com.intellij.uiDesigner.core.GridLayoutManager;
import com.intellij.uiDesigner.core.Spacer;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Insets;
import java.awt.LayoutManager;
import java.awt.Toolkit;
import javax.swing.BorderFactory;
import javax.swing.JButton;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import org.jetbrains.annotations.Nullable;

public class CloudTokenExpired
extends DialogWrapper {
    private static volatile CloudTokenExpired instance;
    private final Project project;
    private JPanel contentPanel;
    private JLabel messageLabel;
    private JButton signInBtn;
    private JButton quitBtn;

    private CloudTokenExpired(Project project) {
        super(project);
        this.project = project;
        Object[] objectArray = new Object[]{};
        this.$$$setupUI$$$();
        this.setTitle(I18nBundle.message("AI_LOGIN_TITLE", objectArray));
        this.setDialogLocationAndSize();
        this.initPanel();
        this.initListener();
        this.signOut();
        this.init();
        this.getContentPanel().setBorder(BorderFactory.createEmptyBorder());
    }

    public static synchronized CloudTokenExpired getInstance(Project project) {
        if (instance == null) {
            instance = new CloudTokenExpired(project);
        }
        return instance;
    }

    private static void setInstance() {
        instance = null;
    }

    private void initListener() {
        if (this.signInBtn != null) {
            this.signInBtn.addActionListener(actionEvent -> {
                HiAiLoginService hiAILoginService = HiAiLoginService.getInstance(this.project);
                hiAILoginService.vmallLogin();
                this.doCancelAction();
                CloudTokenExpired.setInstance();
            });
        }
        if (this.quitBtn != null) {
            this.quitBtn.addActionListener(actionEvent -> {
                this.dispose();
                CloudTokenExpired.setInstance();
            });
        }
    }

    private void signOut() {
        LogoutDialog.unregisterToolWindows();
        LogSubject.signOut();
    }

    private void initPanel() {
        if (this.signInBtn != null) {
            this.signInBtn.setText(I18nBundle.message("AI_LOGIN_AGAIN", new Object[0]));
        }
        if (this.quitBtn != null) {
            this.quitBtn.setText(I18nBundle.message("AI_LOGIN_QUIT", new Object[0]));
        }
        if (this.messageLabel != null) {
            this.messageLabel.setText(I18nBundle.message("AI_TOKEN_EXPIRED", new Object[0]));
        }
    }

    private void setDialogLocationAndSize() {
        this.setModal(true);
        this.setSize(320, 116);
        if (this.contentPanel != null) {
            this.contentPanel.setPreferredSize(new Dimension(320, 116));
            this.contentPanel.setMaximumSize(new Dimension(320, 116));
        }
        Dimension screenSize = Toolkit.getDefaultToolkit().getScreenSize();
        int screenWidth = screenSize.width;
        int screenHeight = screenSize.height;
        int windowWidth = this.getSize().width;
        int windowHeight = this.getSize().height;
        this.setLocation(screenWidth / 2 - windowWidth / 2, screenHeight / 2 - windowHeight / 2);
    }

    @Nullable
    protected JComponent createCenterPanel() {
        return this.contentPanel;
    }

    protected JComponent createSouthPanel() {
        return new SouthJcomponent();
    }

    public void doCancelAction() {
        super.doCancelAction();
        CloudTokenExpired.setInstance();
    }

    private /* synthetic */ void $$$setupUI$$$() {
        JButton jButton;
        JButton jButton2;
        JLabel jLabel;
        JPanel jPanel;
        this.contentPanel = jPanel = new JPanel();
        jPanel.setLayout((LayoutManager)new GridLayoutManager(3, 1, new Insets(0, 0, 0, 0), -1, -1, false, false));
        Spacer spacer = new Spacer();
        jPanel.add((Component)spacer, new GridConstraints(2, 0, 1, 1, 0, 2, 1, 6, null, null, null));
        JPanel jPanel2 = new JPanel();
        jPanel2.setLayout((LayoutManager)new GridLayoutManager(1, 4, new Insets(20, 0, 0, 0), -1, -1, false, false));
        jPanel.add((Component)jPanel2, new GridConstraints(0, 0, 1, 1, 0, 3, 3, 3, null, null, null));
        this.messageLabel = jLabel = new JLabel();
        jLabel.setText("Label");
        jPanel2.add((Component)jLabel, new GridConstraints(0, 2, 1, 1, 0, 0, 0, 0, null, null, null));
        JLabel jLabel2 = new JLabel();
        jLabel2.setText("");
        jPanel2.add((Component)jLabel2, new GridConstraints(0, 1, 1, 1, 0, 0, 0, 0, null, null, null));
        Spacer spacer2 = new Spacer();
        jPanel2.add((Component)spacer2, new GridConstraints(0, 3, 1, 1, 0, 1, 6, 1, null, null, null));
        Spacer spacer3 = new Spacer();
        jPanel2.add((Component)spacer3, new GridConstraints(0, 0, 1, 1, 0, 1, 6, 1, null, null, null));
        JPanel jPanel3 = new JPanel();
        jPanel3.setLayout((LayoutManager)new GridLayoutManager(1, 2, new Insets(10, 80, 0, 80), -1, -1, false, false));
        jPanel.add((Component)jPanel3, new GridConstraints(1, 0, 1, 1, 0, 3, 3, 3, null, null, null));
        this.signInBtn = jButton2 = new JButton();
        jButton2.setText("Button");
        jPanel3.add((Component)jButton2, new GridConstraints(0, 0, 1, 1, 0, 1, 3, 0, null, null, null));
        this.quitBtn = jButton = new JButton();
        jButton.setText("Button");
        jPanel3.add((Component)jButton, new GridConstraints(0, 1, 1, 1, 0, 1, 3, 0, null, null, null));
    }

    public /* synthetic */ JComponent $$$getRootComponent$$$() {
        return this.contentPanel;
    }

    private static class SouthJcomponent
    extends JComponent {
        private static final long serialVersionUID = -2329201553709612317L;

        private SouthJcomponent() {
        }
    }
}

