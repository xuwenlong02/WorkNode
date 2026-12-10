/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.ui.JBColor
 *  com.intellij.ui.components.JBScrollPane
 */
package com.huawei.deveco.hos.login.ui;

import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.aisdk.adapter.HandMouseAdapter;
import com.huawei.deveco.hos.login.aisdk.base.utils.StyleUtils;
import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.util.TmsUtils;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.ui.JBColor;
import com.intellij.ui.components.JBScrollPane;
import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Window;
import java.awt.event.MouseEvent;
import javax.swing.BorderFactory;
import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JButton;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.SwingUtilities;

public class LoginPanel
extends JPanel {
    private static final Logger LOG = Logger.getInstance(LoginPanel.class);
    private static final int WELCOME_LABEL_NORTH = 15;
    private static final int WELCOME_LABEL_SOUTH = 25;
    private static final int WELCOME_LABEL_EAST = 38;
    private static final long serialVersionUID = 6651113152139785792L;
    private final JButton addAccountButton;
    private final Project project;
    private final String signInText;
    private final String forHelpText;
    private final String huaweiText;
    private JLabel urlLabel;

    public LoginPanel(Project project) {
        super(new BorderLayout());
        this.project = project;
        this.signInText = I18nBundle.message("SIGN_IN_TEXT", new Object[0]);
        this.forHelpText = I18nBundle.message("FOR_HELP_TEXT", new Object[0]);
        this.huaweiText = I18nBundle.message("HUAWEI_TEXT", new Object[0]);
        this.addAccountButton = new JButton(I18nBundle.message("LOGIN_TITLE_SIGN_IN", new Object[0]));
        this.addAccountButton.setFont(StyleUtils.PLAIN12FONT);
        JPanel buttonPane = new JPanel();
        JBScrollPane listScrollPane = new JBScrollPane((Component)this.createNoUserDisplay(), 20, 31);
        buttonPane.setLayout(new BoxLayout(buttonPane, 2));
        buttonPane.add(this.addAccountButton);
        buttonPane.add(Box.createHorizontalGlue());
        this.add((Component)listScrollPane, "Center");
        this.add((Component)buttonPane, "Last");
        this.initListener();
    }

    private void initListener() {
        this.addAccountButton.addMouseListener(new AccountHandMouseAdapter());
        this.urlLabel.addMouseListener(new UrlHandMouseAdapter());
    }

    private JPanel createNoUserDisplay() {
        JPanel mainPanel = new JPanel();
        mainPanel.setLayout(new BoxLayout(mainPanel, 1));
        mainPanel.setBackground((Color)JBColor.WHITE);
        mainPanel.setBorder(BorderFactory.createEmptyBorder(0, 18, 0, 0));
        JLabel myImageLabel = new JLabel(this.huaweiText);
        myImageLabel.setFont(StyleUtils.BOLD14FONT);
        JLabel signInLabel = new JLabel(this.signInText);
        signInLabel.setFont(StyleUtils.PLAIN12FONT);
        Dimension textSize = signInLabel.getPreferredSize();
        signInLabel.setPreferredSize(new Dimension((int)textSize.getWidth() + 38, (int)textSize.getHeight()));
        this.urlLabel = new JLabel(this.forHelpText);
        this.urlLabel.setFont(StyleUtils.PLAIN12FONT);
        this.urlLabel.setForeground((Color)JBColor.BLUE);
        mainPanel.add(Box.createVerticalStrut(19));
        mainPanel.add(myImageLabel);
        mainPanel.add(Box.createVerticalStrut(15));
        mainPanel.add(signInLabel);
        mainPanel.add(this.urlLabel);
        mainPanel.add(Box.createVerticalStrut(25));
        return mainPanel;
    }

    public void disposeLoginPanel() {
        try {
            Window window = SwingUtilities.getWindowAncestor(this);
            if (window != null) {
                window.dispose();
            }
        }
        catch (IllegalArgumentException e) {
            LOG.error("close login menu panel failed:" + e.getMessage(), (Throwable)e);
        }
    }

    public boolean login(boolean addThread) {
        if (!HiAiLoginService.getLoginFlag().booleanValue()) {
            HiAiLoginService hiAILoginService = HiAiLoginService.getInstance(this.project);
            if (addThread) {
                hiAILoginService.vmallLoginWithParentComponentThread(this);
            } else {
                hiAILoginService.vmallLoginWithParentComponent(this);
            }
            if (HiAiLoginService.getLoginFlag().booleanValue() || HiAiLoginService.getCancel().booleanValue()) {
                HiAiLoginService.setCancel(false);
            }
            if (!HiAiLoginService.getLoginFlag().booleanValue()) {
                return true;
            }
            if (!LoginAccount.getInstance().isAgree()) {
                return true;
            }
        }
        if (!LoginAccount.getInstance().isAgree()) {
            TmsUtils.getInstance(this.project).showPrivateDialog();
            return !LoginAccount.getInstance().isAgree();
        }
        return false;
    }

    private class AccountHandMouseAdapter
    extends HandMouseAdapter {
        private AccountHandMouseAdapter() {
        }

        @Override
        public void mouseClicked(MouseEvent event) {
            super.mouseClicked(event);
            LoginPanel.this.disposeLoginPanel();
            if (!HiAiLoginService.getLoginFlag().booleanValue()) {
                HiAiLoginService hiAILoginService = HiAiLoginService.getInstance(LoginPanel.this.project);
                hiAILoginService.vmallLoginWithParentComponentThread(LoginPanel.this);
                if (HiAiLoginService.getLoginFlag().booleanValue() || HiAiLoginService.getCancel().booleanValue()) {
                    HiAiLoginService.setCancel(false);
                }
            }
        }
    }

    private static class UrlHandMouseAdapter
    extends HandMouseAdapter {
        private UrlHandMouseAdapter() {
        }

        @Override
        public void mouseClicked(MouseEvent event) {
            super.mouseClicked(event);
            CommonUtils.openURL(IdeProperties.getLoginFaqUrl());
        }
    }
}

