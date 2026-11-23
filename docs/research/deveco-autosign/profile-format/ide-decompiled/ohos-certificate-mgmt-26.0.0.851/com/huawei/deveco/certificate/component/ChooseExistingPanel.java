/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.ui.TextFieldWithBrowseButton
 *  com.intellij.ui.JBColor
 *  com.intellij.uiDesigner.core.GridConstraints
 *  com.intellij.uiDesigner.core.GridLayoutManager
 *  com.intellij.uiDesigner.core.Spacer
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.certificate.component;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.common.CertificateIcons;
import com.huawei.deveco.certificate.component.GenerateKeyConfigPanel;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.certificate.manager.CertificateManager;
import com.huawei.deveco.certificate.util.KeyCSRFileUtil;
import com.huawei.deveco.certificate.util.SecureFileUtil;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.ui.TextFieldWithBrowseButton;
import com.intellij.ui.JBColor;
import com.intellij.uiDesigner.core.GridConstraints;
import com.intellij.uiDesigner.core.GridLayoutManager;
import com.intellij.uiDesigner.core.Spacer;
import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Insets;
import java.awt.LayoutManager;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import javax.swing.BorderFactory;
import javax.swing.JButton;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JPasswordField;
import javax.swing.KeyStroke;
import org.jetbrains.annotations.Nullable;

public class ChooseExistingPanel
extends DialogWrapper {
    private static final long serialVersionUID = 7449756359201355438L;
    private JPanel rootPanel;
    private TextFieldWithBrowseButton keyStorePathInput;
    private JPasswordField passwordInput;
    private JPasswordField confirmPasswordInput;
    private JButton okButton;
    private JButton cancelButton;
    private JLabel keyStoreFileLabel;
    private JLabel passwordLabel;
    private JLabel confirmPassLabel;
    private JLabel passwordHelpLabel;
    private final GenerateKeyConfigPanel generateKeyConfigPanel;

    public ChooseExistingPanel(Project project, GenerateKeyConfigPanel generateKeyConfigPanel) {
        super(project, false);
        this.generateKeyConfigPanel = generateKeyConfigPanel;
        this.$$$setupUI$$$();
        this.init();
        this.initPageTexts();
        this.initPageUI();
        this.passwordInput.setBackground((Color)JBColor.WHITE);
        this.confirmPasswordInput.setBackground((Color)JBColor.WHITE);
        this.setModal(true);
        this.getRootPane().setDefaultButton(this.okButton);
        this.rootPanel.registerKeyboardAction(actionEvent -> this.dispose(), KeyStroke.getKeyStroke(27, 0), 1);
        this.keyStorePathInput.addActionListener(click -> KeyCSRFileUtil.excuteChooseExisting(this.keyStorePathInput.getTextField(), project, this.rootPanel));
        this.addOkButtonListener();
        this.addCancelButtonListener();
    }

    private void initPageTexts() {
        this.setTitle(CertificateBundle.message("certificate.name.keyStorePath", new Object[0]));
        this.keyStoreFileLabel.setText(CertificateBundle.message("new.key.store.file.text", new Object[0]));
        this.passwordLabel.setText(CertificateBundle.message("new.key.store.password.text", new Object[0]));
        this.confirmPassLabel.setText(CertificateBundle.message("new.key.store.confirm.password.text", new Object[0]));
        this.okButton.setText(CertificateBundle.message("new.key.store.ok.text", new Object[0]));
        this.cancelButton.setText(CertificateBundle.message("new.key.store.cancel.text", new Object[0]));
    }

    private void initPageUI() {
        this.passwordHelpLabel.setIcon(CertificateIcons.getHelpIcon());
        this.passwordHelpLabel.setToolTipText(CertificateBundle.message("singing.config.password.rule.info", new Object[0]));
        this.confirmPassLabel.setVisible(false);
        this.confirmPasswordInput.setVisible(false);
    }

    private void addOkButtonListener() {
        this.okButton.addActionListener(actionEvent -> {
            try {
                this.checkForm();
                this.generateKeyConfigPanel.backFillKeyStore(this.keyStorePathInput.getText(), this.passwordInput.getPassword());
                this.dispose();
            }
            catch (CertificateException exception) {
                Messages.showErrorDialog((String)exception.getMessage(), (String)exception.getTitle());
            }
        });
    }

    private void addCancelButtonListener() {
        this.cancelButton.addActionListener(actionEvent -> this.dispose());
    }

    public void checkForm() throws CertificateException {
        SecureFileUtil.checkKeyStorePathValid(this.keyStorePathInput.getText());
        if (!Files.exists(Path.of(this.keyStorePathInput.getText(), new String[0]), new LinkOption[0])) {
            throw new CertificateException(CertificateBundle.message("certificate.csr.check.keyStorePath.exist", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        this.verifyP12Password();
    }

    public void verifyP12Password() throws CertificateException {
        if (this.passwordInput.getPassword() == null || this.passwordInput.getPassword().length == 0) {
            throw new CertificateException(CertificateBundle.message("certificate.please.insert.keyStorePassword", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        if (!SecureFileUtil.fileExist(this.keyStorePathInput.getText())) {
            throw new CertificateException(CertificateBundle.message("certificate.csr.check.keyStorePath.exist", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        if (!this.keyStorePathInput.getText().endsWith(".p12")) {
            throw new CertificateException(CertificateBundle.message("certificate.check.keyStoreFile", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        CertificateManager.getKeyStore(this.keyStorePathInput.getText(), this.passwordInput.getPassword());
    }

    @Nullable
    protected JComponent createCenterPanel() {
        return this.rootPanel;
    }

    protected JComponent createSouthPanel() {
        return null;
    }

    private /* synthetic */ void $$$setupUI$$$() {
        JLabel jLabel;
        JButton jButton;
        JButton jButton2;
        JPasswordField jPasswordField;
        JLabel jLabel2;
        JLabel jLabel3;
        JPasswordField jPasswordField2;
        TextFieldWithBrowseButton textFieldWithBrowseButton;
        JLabel jLabel4;
        JPanel jPanel;
        this.rootPanel = jPanel = new JPanel();
        jPanel.setLayout(new BorderLayout(0, 0));
        JPanel jPanel2 = new JPanel();
        jPanel2.setLayout((LayoutManager)new GridLayoutManager(4, 8, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel.add((Component)jPanel2, "Center");
        jPanel2.setBorder(BorderFactory.createTitledBorder(BorderFactory.createEmptyBorder(), null, 0, 0, null, null));
        this.keyStoreFileLabel = jLabel4 = new JLabel();
        jLabel4.setText("Key store file:");
        jPanel2.add((Component)jLabel4, new GridConstraints(0, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.keyStorePathInput = textFieldWithBrowseButton = new TextFieldWithBrowseButton();
        textFieldWithBrowseButton.setForeground(new Color(-16777216));
        textFieldWithBrowseButton.setText("");
        textFieldWithBrowseButton.setToolTipText("");
        jPanel2.add((Component)textFieldWithBrowseButton, new GridConstraints(0, 4, 1, 3, 0, 1, 6, 0, new Dimension(215, -1), null, null));
        this.passwordInput = jPasswordField2 = new JPasswordField();
        jPanel2.add((Component)jPasswordField2, new GridConstraints(1, 4, 1, 3, 8, 1, 6, 0, new Dimension(1, -1), new Dimension(150, -1), null));
        this.passwordLabel = jLabel3 = new JLabel();
        jLabel3.setText("Password:");
        jPanel2.add((Component)jLabel3, new GridConstraints(1, 2, 1, 2, 8, 0, 0, 0, null, null, null));
        this.confirmPassLabel = jLabel2 = new JLabel();
        jLabel2.setText("Confirm password:");
        jPanel2.add((Component)jLabel2, new GridConstraints(2, 2, 1, 2, 8, 0, 0, 0, null, null, null));
        this.confirmPasswordInput = jPasswordField = new JPasswordField();
        jPanel2.add((Component)jPasswordField, new GridConstraints(2, 4, 1, 3, 8, 1, 6, 0, new Dimension(1, -1), new Dimension(150, -1), null));
        Spacer spacer = new Spacer();
        jPanel2.add((Component)spacer, new GridConstraints(0, 0, 1, 1, 0, 1, 6, 1, null, null, null));
        Spacer spacer2 = new Spacer();
        jPanel2.add((Component)spacer2, new GridConstraints(0, 7, 1, 1, 0, 1, 6, 1, null, null, null));
        this.okButton = jButton2 = new JButton();
        jButton2.setText("OK");
        jPanel2.add((Component)jButton2, new GridConstraints(3, 6, 1, 1, 0, 1, 3, 0, null, null, null));
        Spacer spacer3 = new Spacer();
        jPanel2.add((Component)spacer3, new GridConstraints(3, 4, 1, 1, 0, 1, 6, 1, null, null, null));
        Spacer spacer4 = new Spacer();
        jPanel2.add((Component)spacer4, new GridConstraints(3, 3, 1, 1, 0, 1, 6, 1, null, null, null));
        this.cancelButton = jButton = new JButton();
        jButton.setText("Cancel");
        jPanel2.add((Component)jButton, new GridConstraints(3, 5, 1, 1, 0, 1, 3, 0, null, null, null));
        this.passwordHelpLabel = jLabel = new JLabel();
        jLabel.setText("");
        jPanel2.add((Component)jLabel, new GridConstraints(1, 7, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        JLabel jLabel5 = new JLabel();
        ((Component)jLabel5).setForeground(new Color(-2402208));
        jLabel5.setText("*");
        jPanel2.add((Component)jLabel5, new GridConstraints(0, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        JLabel jLabel6 = new JLabel();
        ((Component)jLabel6).setForeground(new Color(-2402208));
        jLabel6.setText("*");
        jPanel2.add((Component)jLabel6, new GridConstraints(1, 1, 1, 1, 8, 0, 0, 0, null, null, null));
    }

    public /* synthetic */ JComponent $$$getRootComponent$$$() {
        return this.rootPanel;
    }
}

