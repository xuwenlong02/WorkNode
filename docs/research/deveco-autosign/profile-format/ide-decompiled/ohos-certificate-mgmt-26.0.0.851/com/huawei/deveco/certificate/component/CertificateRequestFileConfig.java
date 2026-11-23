/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.options.ConfigurationException
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.ui.TextFieldWithBrowseButton
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.ui.components.JBLabel
 *  com.intellij.uiDesigner.core.GridConstraints
 *  com.intellij.uiDesigner.core.GridLayoutManager
 *  com.intellij.uiDesigner.core.Spacer
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.certificate.component;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.common.CertificateIcons;
import com.huawei.deveco.certificate.component.CertificatePathHelper;
import com.huawei.deveco.certificate.component.GenerateKeyConfigPanel;
import com.huawei.deveco.certificate.component.SaveDirListener;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.certificate.manager.CertificateManager;
import com.huawei.deveco.certificate.util.CryptUtil;
import com.huawei.deveco.certificate.util.KeyCSRFileUtil;
import com.huawei.deveco.certificate.util.SecureFileUtil;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.options.ConfigurationException;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.ui.TextFieldWithBrowseButton;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.ui.components.JBLabel;
import com.intellij.uiDesigner.core.GridConstraints;
import com.intellij.uiDesigner.core.GridLayoutManager;
import com.intellij.uiDesigner.core.Spacer;
import java.awt.BorderLayout;
import java.awt.CardLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Insets;
import java.awt.LayoutManager;
import java.awt.event.ActionListener;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import javax.swing.BorderFactory;
import javax.swing.Icon;
import javax.swing.ImageIcon;
import javax.swing.JButton;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JPasswordField;
import javax.swing.JSeparator;
import javax.swing.JTextField;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public final class CertificateRequestFileConfig
extends DialogWrapper {
    private static final Logger LOGGER = Logger.getInstance(CertificateRequestFileConfig.class);
    private static final long serialVersionUID = -5904001825345565697L;
    private JPanel rootPanel;
    private TextFieldWithBrowseButton certificateDirInput;
    private JTextField keyStoreInput;
    private JTextField keyAliasInput;
    private JTextField csrFileNameInput;
    private JPasswordField keyPasswordField;
    private JPasswordField keyStorePasswordField;
    private JButton cancelBtn;
    private JButton finishBtn;
    private JButton chooseExistingKeyStoreBtn;
    private JButton previousBtn;
    private JLabel generateKeyLabel;
    private JLabel passWordHelpLabel;
    private JLabel keyStorePassWordHelpLabel;
    private JLabel generateCsrLabel;
    private JLabel keyStoreFileLabel;
    private JLabel keyStorePasswordLabel;
    private JLabel keyAliasLabel;
    private JLabel keyPasswordLabel;
    private JLabel csrDirLabel;
    private JLabel csrFileName;
    private JBLabel lbPathHint;
    private JLabel csrFileNameHelpLabel;
    private KeyStore keyStore;
    private final Project project;
    private Map<String, String> previousData;
    private boolean isChooseExisting;

    public CertificateRequestFileConfig(Project project) {
        super(project, false);
        this.project = project;
        this.$$$setupUI$$$();
        this.init();
        this.initPanel();
        this.initPageTexts();
    }

    public void fillPage(Map<String, String> cmdMap) {
        this.previousData = new HashMap<String, String>(cmdMap);
        this.keyStoreInput.setText(cmdMap.get("-keystore"));
        this.keyStorePasswordField.setText(CryptUtil.getDecryptStorePassword(cmdMap.get("-storepass"), cmdMap.get("-keystore")));
        this.keyAliasInput.setText(cmdMap.get("-alias"));
        this.keyPasswordField.setText(CryptUtil.getDecryptStorePassword(cmdMap.get("-keypass"), cmdMap.get("-keystore")));
        this.csrFileNameInput.setText(cmdMap.get("csrFileName"));
        this.certificateDirInput.setText(cmdMap.get("csrPath"));
        this.chooseExistingKeyStoreBtn.setVisible(false);
        this.keyAliasInput.setEnabled(false);
        this.keyStoreInput.setEnabled(false);
        this.keyStorePasswordField.setEnabled(false);
        this.keyPasswordField.setEnabled(false);
        this.generateKeyLabel.setIcon(CertificateIcons.SUCCESS_ICON);
        Dimension preferredSize = this.getRootPane().getPreferredSize();
        preferredSize.height -= 8;
        this.getRootPane().setPreferredSize(preferredSize);
    }

    public void setIsChooseExisting(boolean isChooseExisting) {
        this.isChooseExisting = isChooseExisting;
    }

    public Map<String, String> getCsrCommand() throws CertificateException {
        HashMap<String, String> command = new HashMap<String, String>();
        command.put("-alias", this.keyAliasInput.getText());
        command.put("-sigalg", "SHA256withECDSA");
        command.put("-keypass", CryptUtil.getEncryptPassword(this.keyStoreInput.getText(), this.keyPasswordField.getPassword()));
        command.put("-keystore", this.keyStoreInput.getText());
        command.put("-storepass", CryptUtil.getEncryptPassword(this.keyStoreInput.getText(), this.keyStorePasswordField.getPassword()));
        command.put("-file", this.getCsrPath());
        return command;
    }

    public void initPanel() {
        this.setModal(true);
        this.getRootPane().setDefaultButton(this.finishBtn);
        CertificatePathHelper.initPathHintLabel(this.lbPathHint);
        this.addCsrDirInputListener();
        this.addCsrFileNameInputListener();
        this.addBottomButtonListener();
        Icon helpIcon = CertificateIcons.getHelpIcon();
        this.passWordHelpLabel.setIcon(helpIcon);
        this.csrFileNameHelpLabel.setIcon(helpIcon);
        this.keyStorePassWordHelpLabel.setIcon(helpIcon);
    }

    private void initPageTexts() {
        this.setTitle(CertificateBundle.message("generate.keyAndCSR.title", new Object[0]));
        this.passWordHelpLabel.setToolTipText(CertificateBundle.message("singing.config.key.password.info", new Object[0]));
        this.csrFileNameHelpLabel.setToolTipText(CertificateBundle.message("singing.config.file.name.rule.info", new Object[0]));
        this.keyStorePassWordHelpLabel.setToolTipText(CertificateBundle.message("singing.config.password.rule.info", new Object[0]));
        this.keyStoreFileLabel.setText(CertificateBundle.message("certificate.key.store.file.text", new Object[0]));
        this.keyStorePasswordLabel.setText(CertificateBundle.message("certificate.key.store.password.text", new Object[0]));
        this.keyAliasLabel.setText(CertificateBundle.message("certificate.key.alias.text", new Object[0]));
        this.keyPasswordLabel.setText(CertificateBundle.message("certificate.key.password.text", new Object[0]));
        this.csrFileName.setText(CertificateBundle.message("certificate.csr.file.text", new Object[0]));
        this.csrDirLabel.setText(CertificateBundle.message("certificate.csr.dir.text", new Object[0]));
        this.chooseExistingKeyStoreBtn.setText(CertificateBundle.message("certificate.choose.existing.button.text", new Object[0]));
        this.cancelBtn.setText(CertificateBundle.message("certificate.cancel.button.text", new Object[0]));
        this.previousBtn.setText(CertificateBundle.message("certificate.previous.button.text", new Object[0]));
        this.finishBtn.setText(CertificateBundle.message("certificate.finish.button.text", new Object[0]));
        this.generateKeyLabel.setText(CertificateBundle.message("generate.key.generate.key.text", new Object[0]));
        this.generateCsrLabel.setText(CertificateBundle.message("generate.key.generate.csr.text", new Object[0]));
    }

    private void addCsrFileNameInputListener() {
        this.csrFileNameInput.getDocument().addDocumentListener(new DocumentListener(){

            @Override
            public void insertUpdate(DocumentEvent event) {
                CertificateRequestFileConfig.this.updatePathHint();
            }

            @Override
            public void removeUpdate(DocumentEvent event) {
                CertificateRequestFileConfig.this.updatePathHint();
            }

            @Override
            public void changedUpdate(DocumentEvent event) {
                LOGGER.info("changedUpdate invoked");
            }
        });
    }

    private void addCsrDirInputListener() {
        this.certificateDirInput.getTextField().getDocument().addDocumentListener(new DocumentListener(){

            @Override
            public void insertUpdate(DocumentEvent event) {
                CertificateRequestFileConfig.this.updatePathHint();
            }

            @Override
            public void removeUpdate(DocumentEvent event) {
                CertificateRequestFileConfig.this.updatePathHint();
            }

            @Override
            public void changedUpdate(DocumentEvent event) {
                LOGGER.info("changedUpdate invoked");
            }
        });
        this.certificateDirInput.addActionListener((ActionListener)new SaveDirListener(this.rootPanel, this.certificateDirInput, CertificateBundle.message("directory.chooser.save.path.message", new Object[0])){

            @Override
            @NotNull
            protected String getDefaultLocation() throws CertificateException {
                CertificateRequestFileConfig.this.updatePathHint();
                String string = CertificateRequestFileConfig.this.getRecommondCSRPath();
                if (string == null) {
                    3.$$$reportNull$$$0(0);
                }
                return string;
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/deveco/certificate/component/CertificateRequestFileConfig$3", "getDefaultLocation"));
            }
        });
    }

    private void updatePathHint() {
        CertificatePathHelper.updatePathHint(this.lbPathHint, this.certificateDirInput.getText(), this.csrFileNameInput.getText(), ".csr");
    }

    private String getRecommondCSRPath() throws CertificateException {
        if (StringUtil.isNotEmpty((String)this.certificateDirInput.getText()) && SecureFileUtil.fileExist(this.certificateDirInput.getText().trim())) {
            return this.certificateDirInput.getText().trim();
        }
        String lastCsrPath = PropertiesComponent.getInstance((Project)this.project).getValue("last_csr_path");
        Optional<String> lastCsrParentPath = KeyCSRFileUtil.getParentPath(lastCsrPath);
        if (lastCsrParentPath.isPresent()) {
            return lastCsrParentPath.get();
        }
        Optional<String> p12ParentPath = KeyCSRFileUtil.getParentPath(this.keyStoreInput.getText().trim());
        return p12ParentPath.orElse("");
    }

    private void addBottomButtonListener() {
        this.finishBtn.addActionListener(actionEvent -> {
            try {
                this.checkKeyStoreAndPassword();
                this.checkAliasAndPassword();
                this.checkCertificatePath();
                this.createCsr();
            }
            catch (CertificateException | ConfigurationException | KeyStoreException exception) {
                Messages.showErrorDialog((String)exception.getMessage(), (String)CertificateBundle.message("generate.csr.title", new Object[0]));
            }
        });
        this.cancelBtn.addActionListener(actionEvent -> {
            this.updateUI();
            this.dispose();
        });
        this.addPreviousButtonListener();
    }

    private void addPreviousButtonListener() {
        this.previousBtn.addActionListener(actionEvent -> {
            this.cancelBtn.setEnabled(false);
            this.finishBtn.setEnabled(false);
            if (this.previousData != null && !this.previousData.isEmpty()) {
                this.previousData.put("csrPath", this.certificateDirInput.getText());
                this.previousData.put("csrFileName", this.csrFileNameInput.getText());
            }
            try {
                this.returnPreviousPage();
            }
            catch (CertificateException | KeyStoreException exception) {
                Messages.showErrorDialog((String)exception.getMessage(), (String)CertificateBundle.message("generate.csr.title", new Object[0]));
            }
        });
    }

    private void returnPreviousPage() throws CertificateException, KeyStoreException {
        this.dispose();
        GenerateKeyConfigPanel configPanel = new GenerateKeyConfigPanel(this.project);
        configPanel.initChooseExistingPanel(this.isChooseExisting);
        configPanel.fillPage(this.previousData);
        configPanel.show();
    }

    private void checkKeyStoreAndPassword() throws ConfigurationException {
        String keyStorePath = this.keyStoreInput.getText();
        if (StringUtil.isEmpty((String)keyStorePath)) {
            throw new ConfigurationException(CertificateBundle.message("certificate.please.insert.keyStorePath", new Object[0]), CertificateBundle.message("generate.csr.title", new Object[0]));
        }
        if (keyStorePath.length() > 256) {
            throw new ConfigurationException(CertificateBundle.message("certificate.check.keyStorePath", new Object[0]), CertificateBundle.message("generate.csr.title", new Object[0]));
        }
        if (!SecureFileUtil.fileExist(keyStorePath)) {
            throw new ConfigurationException(CertificateBundle.message("certificate.csr.check.keyStorePath.exist", new Object[0]), CertificateBundle.message("generate.csr.title", new Object[0]));
        }
        char[] password = this.keyStorePasswordField.getPassword();
        if (password == null || password.length == 0) {
            throw new ConfigurationException(CertificateBundle.message("certificate.please.insert.keyStorePassword", new Object[0]), CertificateBundle.message("generate.csr.title", new Object[0]));
        }
        try {
            this.keyStore = CertificateManager.getKeyStore(keyStorePath, password);
        }
        catch (CertificateException e) {
            throw new ConfigurationException(e.getMessage(), CertificateBundle.message("generate.csr.title", new Object[0]));
        }
    }

    private void checkAliasAndPassword() throws ConfigurationException, KeyStoreException {
        List<String> aliasNameList;
        if (StringUtil.isEmpty((String)this.keyAliasInput.getText())) {
            throw new ConfigurationException(CertificateBundle.message("certificate.please.insert.alias", new Object[0]), CertificateBundle.message("generate.csr.title", new Object[0]));
        }
        if (this.keyStore == null) {
            this.checkKeyStoreAndPassword();
        }
        if (!(aliasNameList = CertificateManager.getAliasNameList(this.keyStore)).contains(this.keyAliasInput.getText().toLowerCase(Locale.ROOT))) {
            throw new ConfigurationException(CertificateBundle.message("certificate.check.alias.not.exists", new Object[0]), CertificateBundle.message("generate.csr.title", new Object[0]));
        }
        String keyPassword = new String(this.keyPasswordField.getPassword());
        if (StringUtil.isEmpty((String)keyPassword)) {
            throw new ConfigurationException(CertificateBundle.message("certificate.please.insert.password", new Object[0]), CertificateBundle.message("generate.csr.title", new Object[0]));
        }
        String keyStorePassword = new String(this.keyStorePasswordField.getPassword());
        if (!keyPassword.equals(keyStorePassword)) {
            Messages.showWarningDialog((String)CertificateBundle.message("certificate.keyPassword.not.equal.to.keyStorePassword", new Object[0]), (String)CertificateBundle.message("generate.csr.warning.title", new Object[0]));
        }
    }

    private String getCsrPath() throws CertificateException {
        Object fileName = this.csrFileNameInput.getText();
        if (fileName == null || ((String)fileName).isEmpty()) {
            throw new CertificateException(CertificateBundle.message("certificate.please.insert.csrFileName", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        if (!((String)fileName).endsWith(".csr")) {
            fileName = (String)fileName + ".csr";
        }
        String dirPath = this.certificateDirInput.getText();
        SecureFileUtil.checkFileNameAndDirValid((String)fileName, dirPath, CertificateBundle.message("certificate.please.insert.csrFileName", new Object[0]));
        Path basePath = Paths.get(dirPath, new String[0]).toAbsolutePath().normalize();
        Path normalizedPath = Paths.get(dirPath, new String[]{fileName}).toAbsolutePath().normalize();
        if (!normalizedPath.startsWith(basePath)) {
            throw new CertificateException(CertificateBundle.message("certificate.file.path.format.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        return normalizedPath.toString();
    }

    private void checkCertificatePath() throws CertificateException {
        String certificatePathStr = this.getCsrPath();
        if (!SecureFileUtil.parentFileExist(certificatePathStr)) {
            throw new CertificateException(CertificateBundle.message("certificate.check.certificate.directory.exist", new Object[0]), CertificateBundle.message("generate.csr.title", new Object[0]));
        }
        SecureFileUtil.validateParentDirectory(certificatePathStr);
    }

    private void createCsr() throws CertificateException {
        this.finishBtn.setText(CertificateBundle.message("certificate.generate.button.text", new Object[0]));
        this.finishBtn.setEnabled(false);
        CertificateManager.asyncGenerateKeyOrCSR(this.getCsrCommand(), "generateCSR", cmdResult -> {
            this.finishBtn.setText(CertificateBundle.message("certificate.finish.button.text", new Object[0]));
            this.finishBtn.setEnabled(true);
            if (!cmdResult) {
                Messages.showErrorDialog((String)CertificateBundle.message("generate.csr.error", new Object[0]), (String)CertificateBundle.message("generate.csr.title", new Object[0]));
                return;
            }
            try {
                Messages.showInfoMessage((String)String.format(Locale.ENGLISH, CertificateBundle.message("generate.csr.success.info", new Object[0]), this.getCsrPath()), (String)CertificateBundle.message("generate.csr.success.title", new Object[0]));
                this.dispose();
                PropertiesComponent.getInstance((Project)this.project).setValue("last_keystore_path", this.keyStoreInput.getText());
                PropertiesComponent.getInstance((Project)this.project).setValue("last_csr_path", this.getCsrPath());
            }
            catch (CertificateException exception) {
                Messages.showErrorDialog((String)exception.getMessage(), (String)CertificateBundle.message("generate.csr.title", new Object[0]));
            }
        });
    }

    private void updateUI() {
        this.keyAliasInput.updateUI();
        this.certificateDirInput.updateUI();
        this.keyStoreInput.updateUI();
        this.keyStorePasswordField.updateUI();
        this.keyPasswordField.updateUI();
        this.rootPanel.updateUI();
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
        JLabel jLabel2;
        JLabel jLabel3;
        JLabel jLabel4;
        JBLabel jBLabel;
        JTextField jTextField;
        JTextField jTextField2;
        JLabel jLabel5;
        JLabel jLabel6;
        JLabel jLabel7;
        JLabel jLabel8;
        JLabel jLabel9;
        JLabel jLabel10;
        JLabel jLabel11;
        TextFieldWithBrowseButton textFieldWithBrowseButton;
        JButton jButton;
        JButton jButton2;
        JButton jButton3;
        JButton jButton4;
        JPasswordField jPasswordField;
        JPasswordField jPasswordField2;
        JTextField jTextField3;
        JPanel jPanel;
        this.rootPanel = jPanel = new JPanel();
        jPanel.setLayout(new BorderLayout(0, 0));
        jPanel.setPreferredSize(new Dimension(500, -1));
        JPanel jPanel2 = new JPanel();
        jPanel2.setLayout((LayoutManager)new GridLayoutManager(11, 6, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel2.putClientProperty("html.disable", Boolean.TRUE);
        jPanel.add((Component)jPanel2, "Center");
        jPanel2.setBorder(BorderFactory.createTitledBorder(BorderFactory.createEmptyBorder(), null, 0, 0, null, null));
        this.keyStoreInput = jTextField3 = new JTextField();
        jPanel2.add((Component)jTextField3, new GridConstraints(1, 3, 1, 2, 0, 1, 6, 0, new Dimension(215, -1), new Dimension(215, -1), null));
        this.keyStorePasswordField = jPasswordField2 = new JPasswordField();
        jPanel2.add((Component)jPasswordField2, new GridConstraints(3, 3, 1, 2, 8, 1, 6, 0, new Dimension(1, -1), new Dimension(150, -1), null));
        this.keyPasswordField = jPasswordField = new JPasswordField();
        jPanel2.add((Component)jPasswordField, new GridConstraints(5, 3, 1, 2, 8, 1, 6, 0, new Dimension(1, -1), new Dimension(150, -1), null));
        JPanel jPanel3 = new JPanel();
        jPanel3.setLayout((LayoutManager)new GridLayoutManager(2, 6, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel2.add((Component)jPanel3, new GridConstraints(10, 1, 1, 5, 0, 3, 3, 3, null, new Dimension(30, -1), null));
        this.finishBtn = jButton4 = new JButton();
        jButton4.setText("Finish");
        jPanel3.add((Component)jButton4, new GridConstraints(0, 4, 1, 1, 4, 0, 3, 0, null, null, null));
        Spacer spacer = new Spacer();
        jPanel3.add((Component)spacer, new GridConstraints(0, 1, 1, 1, 0, 1, 6, 1, null, null, null));
        JPanel jPanel4 = new JPanel();
        jPanel4.setLayout(new CardLayout(0, 0));
        jPanel3.add((Component)jPanel4, new GridConstraints(0, 5, 1, 1, 0, 3, 3, 3, null, null, null));
        Spacer spacer2 = new Spacer();
        jPanel3.add((Component)spacer2, new GridConstraints(1, 0, 1, 1, 0, 2, 1, 6, new Dimension(-1, 15), null, null));
        this.previousBtn = jButton3 = new JButton();
        jButton3.setText("Previous");
        jPanel3.add((Component)jButton3, new GridConstraints(0, 3, 1, 1, 0, 0, 3, 3, null, null, null));
        this.cancelBtn = jButton2 = new JButton();
        jButton2.setText("Cancel");
        jPanel3.add((Component)jButton2, new GridConstraints(0, 2, 1, 1, 0, 0, 3, 3, null, null, null));
        JPanel jPanel5 = new JPanel();
        jPanel5.setLayout((LayoutManager)new GridLayoutManager(1, 1, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel2.add((Component)jPanel5, new GridConstraints(2, 1, 1, 4, 0, 3, 3, 3, null, new Dimension(30, -1), null));
        this.chooseExistingKeyStoreBtn = jButton = new JButton();
        jButton.setText("Choose Existing");
        jPanel5.add((Component)jButton, new GridConstraints(0, 0, 1, 1, 4, 0, 3, 0, null, null, null));
        this.certificateDirInput = textFieldWithBrowseButton = new TextFieldWithBrowseButton();
        jPanel2.add((Component)textFieldWithBrowseButton, new GridConstraints(7, 3, 1, 2, 0, 1, 6, 0, new Dimension(215, -1), null, null));
        Spacer spacer3 = new Spacer();
        jPanel2.add((Component)spacer3, new GridConstraints(0, 3, 1, 1, 0, 1, 6, 1, null, null, null));
        Spacer spacer4 = new Spacer();
        jPanel2.add((Component)spacer4, new GridConstraints(9, 4, 1, 1, 0, 2, 1, 6, null, null, null));
        JPanel jPanel6 = new JPanel();
        jPanel6.setLayout(new CardLayout(0, 0));
        jPanel2.add((Component)jPanel6, new GridConstraints(0, 0, 10, 1, 0, 3, 3, 3, null, null, null));
        Spacer spacer5 = new Spacer();
        jPanel2.add((Component)spacer5, new GridConstraints(0, 4, 1, 1, 0, 2, 1, 6, new Dimension(-1, 5), null, null));
        this.keyStorePassWordHelpLabel = jLabel11 = new JLabel();
        jLabel11.setText("");
        jPanel2.add((Component)jLabel11, new GridConstraints(3, 5, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.keyStorePasswordLabel = jLabel10 = new JLabel();
        jLabel10.setText("Key store password:");
        jPanel2.add((Component)jLabel10, new GridConstraints(3, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.keyStoreFileLabel = jLabel9 = new JLabel();
        jLabel9.setText("Key store file (*.p12):");
        jPanel2.add((Component)jLabel9, new GridConstraints(1, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.keyAliasLabel = jLabel8 = new JLabel();
        jLabel8.setText("Key alias:");
        jPanel2.add((Component)jLabel8, new GridConstraints(4, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.keyPasswordLabel = jLabel7 = new JLabel();
        jLabel7.setText("Key password:");
        jPanel2.add((Component)jLabel7, new GridConstraints(5, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.csrDirLabel = jLabel6 = new JLabel();
        jLabel6.setText("Select file save path");
        jPanel2.add((Component)jLabel6, new GridConstraints(7, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        JLabel jLabel12 = new JLabel();
        ((Component)jLabel12).setForeground(new Color(-2402208));
        jLabel12.setText("*");
        jPanel2.add((Component)jLabel12, new GridConstraints(1, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        JLabel jLabel13 = new JLabel();
        ((Component)jLabel13).setForeground(new Color(-2402208));
        jLabel13.setText("*");
        jPanel2.add((Component)jLabel13, new GridConstraints(3, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        JLabel jLabel14 = new JLabel();
        ((Component)jLabel14).setForeground(new Color(-2402208));
        jLabel14.setText("*");
        jPanel2.add((Component)jLabel14, new GridConstraints(4, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        JLabel jLabel15 = new JLabel();
        ((Component)jLabel15).setForeground(new Color(-2402208));
        jLabel15.setText("*");
        jPanel2.add((Component)jLabel15, new GridConstraints(5, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        JLabel jLabel16 = new JLabel();
        ((Component)jLabel16).setForeground(new Color(-2402208));
        jLabel16.setText("*");
        jPanel2.add((Component)jLabel16, new GridConstraints(7, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        JLabel jLabel17 = new JLabel();
        ((Component)jLabel17).setForeground(new Color(-2402208));
        jLabel17.setText("*");
        jPanel2.add((Component)jLabel17, new GridConstraints(6, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.csrFileName = jLabel5 = new JLabel();
        jLabel5.setText("CSR file name(*.csr):");
        jPanel2.add((Component)jLabel5, new GridConstraints(6, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.csrFileNameInput = jTextField2 = new JTextField();
        jPanel2.add((Component)jTextField2, new GridConstraints(6, 3, 1, 2, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.keyAliasInput = jTextField = new JTextField();
        jPanel2.add((Component)jTextField, new GridConstraints(4, 3, 1, 2, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.lbPathHint = jBLabel = new JBLabel();
        jPanel2.add((Component)jBLabel, new GridConstraints(8, 3, 1, 1, 8, 0, 3, 3, null, null, null));
        this.csrFileNameHelpLabel = jLabel4 = new JLabel();
        jLabel4.setText("");
        jPanel2.add((Component)jLabel4, new GridConstraints(6, 5, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.passWordHelpLabel = jLabel3 = new JLabel();
        jLabel3.setText("");
        jPanel2.add((Component)jLabel3, new GridConstraints(5, 5, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        Spacer spacer6 = new Spacer();
        jPanel.add((Component)spacer6, "East");
        Spacer spacer7 = new Spacer();
        jPanel.add((Component)spacer7, "West");
        JPanel jPanel7 = new JPanel();
        jPanel7.setLayout((LayoutManager)new GridLayoutManager(1, 5, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel7.setPreferredSize(new Dimension(360, 40));
        jPanel.add((Component)jPanel7, "North");
        this.generateKeyLabel = jLabel2 = new JLabel();
        jLabel2.setIcon(new ImageIcon(((Object)((Object)this)).getClass().getResource("/menu_icons/loading.png")));
        jLabel2.setText("Generate Key");
        jPanel7.add((Component)jLabel2, new GridConstraints(0, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.generateCsrLabel = jLabel = new JLabel();
        jLabel.setIcon(new ImageIcon(((Object)((Object)this)).getClass().getResource("/menu_icons/running.png")));
        jLabel.setText("Generate CSR");
        jPanel7.add((Component)jLabel, new GridConstraints(0, 3, 1, 1, 8, 0, 0, 0, null, null, null));
        Spacer spacer8 = new Spacer();
        jPanel7.add((Component)spacer8, new GridConstraints(0, 0, 1, 1, 0, 1, 6, 1, null, null, null));
        Spacer spacer9 = new Spacer();
        jPanel7.add((Component)spacer9, new GridConstraints(0, 4, 1, 1, 0, 1, 6, 1, null, null, null));
        JSeparator jSeparator = new JSeparator();
        jPanel7.add((Component)jSeparator, new GridConstraints(0, 2, 1, 1, 0, 1, 6, 6, null, null, null));
        Spacer spacer10 = new Spacer();
        jPanel.add((Component)spacer10, "South");
    }

    public /* synthetic */ JComponent $$$getRootComponent$$$() {
        return this.rootPanel;
    }
}

