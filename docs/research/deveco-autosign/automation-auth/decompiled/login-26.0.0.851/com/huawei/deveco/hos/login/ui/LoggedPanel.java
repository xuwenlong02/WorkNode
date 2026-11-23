/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.ComboBox
 *  com.intellij.ui.JBColor
 *  com.intellij.ui.components.JBScrollPane
 *  com.intellij.util.ui.UIUtil
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hos.login.ui;

import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.aisdk.adapter.HandMouseAdapter;
import com.huawei.deveco.hos.login.aisdk.base.utils.StyleUtils;
import com.huawei.deveco.hos.login.model.TeamItem;
import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.ChangeTeamTopic;
import com.huawei.deveco.hos.login.ui.LogoutDialog;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.util.Icons;
import com.huawei.deveco.hos.login.util.TeamUtils;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.ComboBox;
import com.intellij.ui.JBColor;
import com.intellij.ui.components.JBScrollPane;
import com.intellij.util.ui.UIUtil;
import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.FlowLayout;
import java.awt.FontMetrics;
import java.awt.GridBagConstraints;
import java.awt.GridBagLayout;
import java.awt.GridLayout;
import java.awt.Window;
import java.awt.event.ActionEvent;
import java.awt.event.ItemEvent;
import java.awt.event.MouseEvent;
import java.util.ArrayList;
import java.util.Map;
import javax.swing.BorderFactory;
import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.Icon;
import javax.swing.JButton;
import javax.swing.JComboBox;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.SwingUtilities;
import javax.swing.UIManager;
import org.apache.commons.lang3.StringUtils;

public class LoggedPanel
extends JPanel {
    private static final Logger LOG = Logger.getInstance(LoggedPanel.class);
    private static final long serialVersionUID = -407200174735567246L;
    private static final int USER_LABEL_VERTICAL_STRUT = 3;
    private static final String COUNTRY_CN = "CN";
    private static final int COMBOBOX_PADDING_WIDTH = 40;
    private final Project project;
    private final int myGeneralFontHeight;
    private final Color myActiveColor;
    private final Dimension myDeveloperLabelDimension;
    private final Dimension myAgcLabelDimension;
    private final JButton logoutButton;
    private final String developerText;
    private final String agcLabelText;
    private JLabel developLabel;
    private JLabel agcLabel;

    public LoggedPanel(Project project) {
        super(new BorderLayout());
        this.project = project;
        this.myActiveColor = UIUtil.isUnderDarcula() ? UIManager.getColor("TextField.background") : Color.WHITE;
        this.developerText = I18nBundle.message("DEVELOPER_TEXT", new Object[0]);
        this.agcLabelText = I18nBundle.message("AGC_LABEL_TEXT", new Object[0]);
        FontMetrics fontMetrics = this.getFontMetrics(StyleUtils.PLAIN12FONT);
        this.myGeneralFontHeight = fontMetrics.getHeight();
        this.myDeveloperLabelDimension = new Dimension(fontMetrics.stringWidth(this.developerText) + 20, this.myGeneralFontHeight);
        this.myAgcLabelDimension = new Dimension(fontMetrics.stringWidth(this.agcLabelText) + 20, this.myGeneralFontHeight);
        JComponent textPanel = this.createActiveTextDisplay();
        JPanel mainPanel = new JPanel(new FlowLayout(0, 10, 10));
        Dimension myActiveMainPanelDimension = new Dimension(250, 116);
        mainPanel.setMinimumSize(myActiveMainPanelDimension);
        mainPanel.setAlignmentX(0.0f);
        mainPanel.setBackground(this.myActiveColor);
        mainPanel.setForeground(UIUtil.getListSelectionForeground((boolean)true));
        Icon image = UIUtil.isUnderDarcula() ? Icons.DEFAULT_AVATAR : Icons.DEFAULT_AVATAR_DARK;
        mainPanel.add(new JLabel(image));
        mainPanel.add(textPanel);
        mainPanel.setBorder(BorderFactory.createMatteBorder(0, 0, 1, 0, JBColor.border()));
        this.logoutButton = new JButton(I18nBundle.message("LOGIN_TITLE_SIGN_OUT", new Object[0]));
        this.logoutButton.setFont(StyleUtils.PLAIN12FONT);
        JPanel buttonPane = new JPanel();
        JBScrollPane listScrollPane = new JBScrollPane((Component)mainPanel, 20, 31);
        buttonPane.setLayout(new BoxLayout(buttonPane, 2));
        buttonPane.add(this.logoutButton);
        buttonPane.add(Box.createHorizontalGlue());
        this.add((Component)listScrollPane, "Center");
        this.add((Component)buttonPane, "Last");
        this.initListener();
    }

    private JComponent createTextDisplay() {
        JPanel panel = new JPanel();
        panel.setLayout(new BoxLayout(panel, 0));
        panel.setBackground(this.myActiveColor);
        panel.setForeground(UIUtil.getListSelectionForeground((boolean)true));
        JLabel nameLabel = new JLabel(LoginAccount.getInstance().getHdxhdxwv());
        nameLabel.setFont(StyleUtils.BOLD24FONT);
        nameLabel.setAlignmentY(0.5f);
        panel.add(nameLabel);
        if (!LoginAccount.getInstance().isRealName()) {
            return panel;
        }
        Map<String, String> teamList = LoginAccount.getInstance().getTeamList();
        if (teamList == null || teamList.isEmpty()) {
            teamList = TeamUtils.getUserTeamList();
            LoginAccount.getInstance().setTeamList(teamList);
        }
        if (!teamList.isEmpty()) {
            panel.add(Box.createHorizontalStrut(8));
            JLabel separetor = new JLabel("|");
            separetor.setBackground(new Color(0, 0, 0, 0));
            separetor.setAlignmentY(0.5f);
            panel.add(separetor);
            panel.add(Box.createHorizontalStrut(8));
            JPanel teamPanel = this.createTeamInfoPanel(teamList);
            panel.add(teamPanel);
        }
        return panel;
    }

    private JPanel createTeamInfoPanel(Map<String, String> teamList) {
        JPanel teamPanel = new JPanel();
        teamPanel.setBackground(this.myActiveColor);
        teamPanel.setLayout(new BoxLayout(teamPanel, 0));
        teamPanel.setOpaque(false);
        Icon icon = JBColor.isBright() ? Icons.TEAM_LOGO_LIGHT : Icons.TEAM_LOGO_DARK;
        JLabel iconLabel = new JLabel(icon);
        iconLabel.setOpaque(false);
        teamPanel.add(iconLabel);
        Object[] teamOptions = this.buildTeamOption(teamList);
        ComboBox comboBox = new ComboBox(teamOptions);
        comboBox.setFont(StyleUtils.PLAIN12FONT);
        comboBox.setBorder(BorderFactory.createEmptyBorder());
        comboBox.setOpaque(false);
        comboBox.setBackground(new Color(0, 0, 0, 0));
        if (teamOptions.length > 0) {
            this.adjustComboBoxWidth((JComboBox<?>)comboBox, (TeamItem)teamOptions[0]);
        }
        comboBox.addActionListener(arg_0 -> LoggedPanel.lambda$createTeamInfoPanel$0((JComboBox)comboBox, arg_0));
        comboBox.addItemListener(arg_0 -> this.lambda$createTeamInfoPanel$1((JComboBox)comboBox, arg_0));
        teamPanel.add((Component)comboBox);
        return teamPanel;
    }

    private void adjustComboBoxWidth(JComboBox<?> comboBox, TeamItem selectedItem) {
        if (selectedItem == null) {
            return;
        }
        String teamName = selectedItem.getTeamName();
        FontMetrics metrics = comboBox.getFontMetrics(comboBox.getFont());
        int textWidth = metrics.stringWidth(teamName);
        comboBox.setPreferredSize(new Dimension(textWidth + 40, comboBox.getPreferredSize().height));
        comboBox.revalidate();
        comboBox.repaint();
    }

    private TeamItem[] buildTeamOption(Map<String, String> teamList) {
        String teamName;
        ArrayList<TeamItem> teamItemList = new ArrayList<TeamItem>();
        String userId = LoginAccount.getInstance().getUserId();
        String currentTeamId = LoginAccount.getInstance().getCurrentTeamId();
        if (StringUtils.isEmpty((CharSequence)currentTeamId)) {
            currentTeamId = userId;
        }
        if (StringUtils.isNotEmpty((CharSequence)(teamName = teamList.get(currentTeamId)))) {
            teamItemList.add(new TeamItem(currentTeamId, teamName));
        }
        for (Map.Entry<String, String> entry : teamList.entrySet()) {
            String teamId = entry.getKey();
            if (StringUtils.equals((CharSequence)teamId, (CharSequence)currentTeamId)) continue;
            teamItemList.add(new TeamItem(teamId, entry.getValue()));
        }
        return teamItemList.toArray(new TeamItem[0]);
    }

    private JComponent createActiveTextDisplay() {
        JPanel mainPanel = new JPanel();
        mainPanel.setLayout(new GridBagLayout());
        mainPanel.setBackground(this.myActiveColor);
        mainPanel.setForeground(UIUtil.getListSelectionForeground((boolean)true));
        JPanel bottomPanel = new JPanel();
        bottomPanel.setLayout(new GridLayout(1, 2, 0, 0));
        bottomPanel.setBackground(this.myActiveColor);
        bottomPanel.setForeground(UIUtil.getListSelectionForeground((boolean)true));
        bottomPanel.setPreferredSize(new Dimension(300, this.myGeneralFontHeight + 3));
        this.developLabel = new JLabel(this.developerText);
        this.developLabel.setFont(StyleUtils.PLAIN12FONT);
        this.developLabel.setForeground((Color)JBColor.BLUE);
        this.developLabel.setPreferredSize(this.myDeveloperLabelDimension);
        bottomPanel.add((Component)this.developLabel, Float.valueOf(1.0f));
        this.agcLabel = new JLabel(this.agcLabelText);
        this.agcLabel.setFont(StyleUtils.PLAIN12FONT);
        this.agcLabel.setForeground((Color)JBColor.BLUE);
        this.agcLabel.setPreferredSize(this.myAgcLabelDimension);
        bottomPanel.add((Component)this.agcLabel, Float.valueOf(1.0f));
        GridBagConstraints topConstraints = new GridBagConstraints();
        topConstraints.gridx = 0;
        topConstraints.gridy = 0;
        topConstraints.anchor = 18;
        GridBagConstraints bottomConstraints = new GridBagConstraints();
        bottomConstraints.gridx = 0;
        bottomConstraints.gridy = 1;
        bottomConstraints.weightx = 1.0;
        bottomConstraints.weighty = 5.0;
        bottomConstraints.anchor = 16;
        mainPanel.add((Component)this.createTextDisplay(), topConstraints);
        mainPanel.add((Component)bottomPanel, bottomConstraints);
        return mainPanel;
    }

    private void initListener() {
        this.logoutButton.addMouseListener(new LogoutHandMouseAdapter());
        this.developLabel.addMouseListener(new DevelopHandMouseAdapter());
        this.agcLabel.addMouseListener(new AgcHandMouseAdapter());
    }

    private void sureSignOut() {
        LogoutDialog logoutDialog = new LogoutDialog(this.project);
        logoutDialog.show();
    }

    private void disposeLoggedPanel() {
        try {
            Window window = SwingUtilities.getWindowAncestor(this);
            if (window != null) {
                window.dispose();
            }
        }
        catch (IllegalArgumentException e) {
            LOG.error("close logged menu panel failed:" + e.getMessage(), (Throwable)e);
        }
    }

    private /* synthetic */ void lambda$createTeamInfoPanel$1(JComboBox comboBox, ItemEvent e) {
        Object selectedTeam = comboBox.getSelectedItem();
        if (e.getStateChange() == 1 && selectedTeam instanceof TeamItem) {
            TeamItem selectedItem = (TeamItem)selectedTeam;
            this.adjustComboBoxWidth(comboBox, selectedItem);
        }
    }

    private static /* synthetic */ void lambda$createTeamInfoPanel$0(JComboBox comboBox, ActionEvent e) {
        Object patt0$temp = comboBox.getSelectedItem();
        if (patt0$temp instanceof TeamItem) {
            TeamItem selectedTeamItem = (TeamItem)patt0$temp;
            LoginAccount.getInstance().setCurrentTeamId(selectedTeamItem.getTeamId());
            ((ChangeTeamTopic)ApplicationManager.getApplication().getMessageBus().syncPublisher(ChangeTeamTopic.TOPIC)).changeTeam();
        }
    }

    private class LogoutHandMouseAdapter
    extends HandMouseAdapter {
        private LogoutHandMouseAdapter() {
        }

        @Override
        public void mouseClicked(MouseEvent event) {
            super.mouseClicked(event);
            LoggedPanel.this.disposeLoggedPanel();
            LoggedPanel.this.sureSignOut();
        }
    }

    private static class DevelopHandMouseAdapter
    extends HandMouseAdapter {
        private static final long serialVersionUID = -7354350315787843923L;

        private DevelopHandMouseAdapter() {
        }

        @Override
        public void mouseClicked(MouseEvent event) {
            super.mouseClicked(event);
            CommonUtils.openURL(IdeProperties.getDevelopConsumerUrl());
        }
    }

    private static class AgcHandMouseAdapter
    extends HandMouseAdapter {
        private static final long serialVersionUID = -451098185174009910L;

        private AgcHandMouseAdapter() {
        }

        @Override
        public void mouseClicked(MouseEvent event) {
            super.mouseClicked(event);
            CommonUtils.openURL(IdeProperties.getAgcUrl(LoginAccount.getInstance().getCountryCode()));
        }
    }

    private static class HagHandMouseAdapter
    extends HandMouseAdapter {
        private HagHandMouseAdapter() {
        }

        @Override
        public void mouseClicked(MouseEvent event) {
            super.mouseClicked(event);
            CommonUtils.openURL(IdeProperties.getHagUrl(LoginAccount.getInstance().getCountryCode()));
        }
    }
}

