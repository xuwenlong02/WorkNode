/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.security.util.PasswordValidator
 *  com.huawei.deveco.common.security.util.SecurityException
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.ui.TextFieldWithBrowseButton
 *  com.intellij.ui.HyperlinkLabel
 *  com.intellij.ui.JBColor
 *  com.intellij.ui.components.JBLabel
 *  com.intellij.uiDesigner.core.GridConstraints
 *  com.intellij.uiDesigner.core.GridLayoutManager
 *  com.intellij.uiDesigner.core.Spacer
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.certificate.component;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.common.CertificateIcons;
import com.huawei.deveco.certificate.component.CertificatePathHelper;
import com.huawei.deveco.certificate.component.CertificateRequestFileConfig;
import com.huawei.deveco.certificate.component.ChooseExistingPanel;
import com.huawei.deveco.certificate.component.CommonConfigPanel;
import com.huawei.deveco.certificate.component.SaveDirListener;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.certificate.manager.CertificateManager;
import com.huawei.deveco.certificate.util.CryptUtil;
import com.huawei.deveco.certificate.util.KeyCSRFileUtil;
import com.huawei.deveco.certificate.util.PasswordUtil;
import com.huawei.deveco.certificate.util.SecureFileUtil;
import com.huawei.deveco.common.security.util.PasswordValidator;
import com.huawei.deveco.common.security.util.SecurityException;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.ui.TextFieldWithBrowseButton;
import com.intellij.ui.HyperlinkLabel;
import com.intellij.ui.JBColor;
import com.intellij.ui.components.JBLabel;
import com.intellij.uiDesigner.core.GridConstraints;
import com.intellij.uiDesigner.core.GridLayoutManager;
import com.intellij.uiDesigner.core.Spacer;
import java.awt.BorderLayout;
import java.awt.CardLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Font;
import java.awt.Insets;
import java.awt.LayoutManager;
import java.awt.event.ActionListener;
import java.awt.event.FocusEvent;
import java.awt.event.FocusListener;
import java.awt.event.KeyAdapter;
import java.awt.event.KeyEvent;
import java.io.File;
import java.nio.file.Path;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.function.Consumer;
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
import javax.swing.KeyStroke;
import javax.swing.Timer;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.event.HyperlinkEvent;
import javax.swing.plaf.FontUIResource;
import javax.swing.text.StyleContext;
import org.jetbrains.annotations.Nullable;

public class GenerateKeyConfigPanel
extends DialogWrapper {
    private static final Logger LOGGER = Logger.getInstance(GenerateKeyConfigPanel.class);
    private static final long serialVersionUID = 6487042725394052236L;
    private static final int CHECK_KEY_STORE_DELAY = 200;
    private final CommonConfigPanel commonConfigPanelVO;
    private JTextField keyStoreFileName;
    private JPasswordField keyStorePasswordInput;
    private JButton cancelBtn;
    private JButton nextBtn;
    private JBLabel lbPathHint;
    private HyperlinkLabel chooseExistingLabel;
    private TextFieldWithBrowseButton keyStoreDirInput;
    private JPasswordField confirmPasswordInput;
    private JPanel rootPanel;
    private JPanel backgroundPanel;
    private JPanel commonConfigPanel;
    private JLabel generateKeyLabel;
    private JLabel generateCsrLabel;
    private JLabel keyStorePasswordHelpLabel;
    private JLabel keyStoreFileLabel;
    private JLabel keyStorePasswordLabel;
    private JLabel keyLabel;
    private JLabel keyStoreDirLabel;
    private JLabel confirmPasswordStar;
    private JLabel confirmPasswordLabel;
    private JLabel keyStoreFileStar;
    private JLabel keyStorePasswordLabelStar;
    private JLabel keyStoreFileHelpLabel;
    private KeyStore keystore;
    private final Project project;
    private String csrPath = "";
    private String csrFileName = "";
    private boolean isPasswordCorrect = true;
    private boolean isChooseExisting = false;
    private Color oldColor;
    private boolean isBtnClicked = false;

    public GenerateKeyConfigPanel(Project project) {
        super(project, false);
        this.project = project;
        Consumer<Boolean> consumer = expand -> this.pack();
        this.$$$setupUI$$$();
        this.commonConfigPanelVO = new CommonConfigPanel(consumer);
        this.init();
        this.initPanel();
        this.initPageTexts();
    }

    private void initPanel() {
        Locale locale = new Locale("en");
        JComponent.setDefaultLocale(locale);
        Icon helpIcon = CertificateIcons.getHelpIcon();
        this.keyStorePasswordHelpLabel.setIcon(helpIcon);
        this.keyStoreFileHelpLabel.setIcon(helpIcon);
        this.keyStorePasswordHelpLabel.setToolTipText(CertificateBundle.message("singing.config.password.rule.info", new Object[0]));
        this.keyStoreFileHelpLabel.setToolTipText(CertificateBundle.message("singing.config.file.name.rule.info", new Object[0]));
        this.commonConfigPanel.add(this.commonConfigPanelVO.createComponent());
        this.commonConfigPanelVO.setExistingAliasVisible(false);
        this.setModal(true);
        this.getRootPane().setDefaultButton(this.nextBtn);
        this.setTitle(CertificateBundle.message("generate.keyAndCSR.title", new Object[0]));
        CertificatePathHelper.initPathHintLabel(this.lbPathHint);
        this.addKeyStoreFileName();
        this.addKeyStoreDirInputListener();
        this.addChooseExistingLabalListener();
        this.addKeyStorePasswordListener();
        this.addNextButtonListener();
        this.addCancelButtonListener();
        this.rootPanel.registerKeyboardAction(actionEvent -> this.dispose(), KeyStroke.getKeyStroke(27, 0), 1);
    }

    private void initPageTexts() {
        this.keyStoreFileLabel.setText(CertificateBundle.message("generate.key.key.store.file.text", new Object[0]));
        this.keyStoreDirLabel.setText(CertificateBundle.message("generate.key.key.store.file.path", new Object[0]));
        this.keyStorePasswordLabel.setText(CertificateBundle.message("generate.key.key.store.password.text", new Object[0]));
        this.confirmPasswordLabel.setText(CertificateBundle.message("generate.jet.key.store.confirm.password.text", new Object[0]));
        this.keyLabel.setText(CertificateBundle.message("generate.key.key.text", new Object[0]));
        this.cancelBtn.setText(CertificateBundle.message("generate.key.cancel.text", new Object[0]));
        this.nextBtn.setText(CertificateBundle.message("generate.key.next.text", new Object[0]));
        this.generateKeyLabel.setText(CertificateBundle.message("generate.key.generate.key.text", new Object[0]));
        this.generateCsrLabel.setText(CertificateBundle.message("generate.key.generate.csr.text", new Object[0]));
        this.chooseExistingLabel.setHyperlinkText(CertificateBundle.message("generate.key.before.link.text", new Object[0]), CertificateBundle.message("generate.key.link.text", new Object[0]), "");
    }

    private void addKeyStoreFileName() {
        this.keyStoreFileName.getDocument().addDocumentListener(new DocumentListener(){

            @Override
            public void insertUpdate(DocumentEvent event) {
                GenerateKeyConfigPanel.this.updatePathHint();
            }

            @Override
            public void removeUpdate(DocumentEvent event) {
                GenerateKeyConfigPanel.this.updatePathHint();
            }

            @Override
            public void changedUpdate(DocumentEvent event) {
                LOGGER.info("changedUpdate invoked");
            }
        });
    }

    private void addKeyStoreDirInputListener() {
        this.keyStoreDirInput.getTextField().getDocument().addDocumentListener(new DocumentListener(){

            @Override
            public void insertUpdate(DocumentEvent event) {
                GenerateKeyConfigPanel.this.updatePathHint();
            }

            @Override
            public void removeUpdate(DocumentEvent event) {
                GenerateKeyConfigPanel.this.updatePathHint();
            }

            @Override
            public void changedUpdate(DocumentEvent event) {
                LOGGER.info("changedUpdate invoked");
            }
        });
        this.keyStoreDirInput.addActionListener((ActionListener)new SaveDirListener(this.rootPanel, this.keyStoreDirInput, CertificateBundle.message("directory.chooser.save.path.message", new Object[0])){

            @Override
            protected String getDefaultLocation() {
                GenerateKeyConfigPanel.this.updatePathHint();
                String lastKeystorePath = PropertiesComponent.getInstance((Project)GenerateKeyConfigPanel.this.project).getValue("last_keystore_path");
                Optional<String> lastKeystoreParentPath = KeyCSRFileUtil.getParentPath(lastKeystorePath);
                return lastKeystoreParentPath.orElseGet(() -> GenerateKeyConfigPanel.this.keyStoreDirInput.getText().trim());
            }
        });
    }

    private void updatePathHint() {
        CertificatePathHelper.updatePathHint(this.lbPathHint, this.keyStoreDirInput.getText(), this.keyStoreFileName.getText(), ".p12");
    }

    private void addChooseExistingLabalListener() {
        this.chooseExistingLabel.addHyperlinkListener(click -> {
            this.isBtnClicked = true;
            if (click.getEventType() == HyperlinkEvent.EventType.ACTIVATED) {
                ChooseExistingPanel configurable = new ChooseExistingPanel(this.project, this);
                configurable.show();
            }
            this.isBtnClicked = false;
        });
    }

    private void addKeyStorePasswordListener() {
        this.keyStorePasswordInput.setBackground((Color)JBColor.WHITE);
        this.keyStorePasswordInput.addKeyListener(new KeyAdapter(){

            @Override
            public void keyPressed(KeyEvent event) {
                GenerateKeyConfigPanel.this.commonConfigPanelVO.fillPassword(GenerateKeyConfigPanel.this.keyStorePasswordInput.getPassword());
            }

            @Override
            public void keyReleased(KeyEvent event) {
                GenerateKeyConfigPanel.this.commonConfigPanelVO.fillPassword(GenerateKeyConfigPanel.this.keyStorePasswordInput.getPassword());
            }
        });
        this.keyStorePasswordInput.addFocusListener(new FocusListener(){

            @Override
            public void focusGained(FocusEvent event) {
            }

            @Override
            public void focusLost(FocusEvent event) {
                GenerateKeyConfigPanel.this.checkKeyStorePassword();
            }
        });
    }

    private void checkKeyStorePassword() {
        if (this.keyStorePasswordInput.getPassword().length == 0) {
            this.setKeyStorePasswordBorderStatus(true);
            return;
        }
        try {
            PasswordValidator.checkPasswordStrength((char[])this.keyStorePasswordInput.getPassword());
        }
        catch (SecurityException securityException) {
            this.setKeyStorePasswordBorderStatus(false);
            this.showPasswordErrorDialog(securityException.getMessage());
            return;
        }
        try {
            this.checkPassword();
            this.setKeyStorePasswordBorderStatus(true);
        }
        catch (CertificateException certificateException) {
            this.setKeyStorePasswordBorderStatus(false);
            this.showPasswordErrorDialog(certificateException.getMessage());
        }
    }

    private void showPasswordErrorDialog(String message) {
        Timer focusLostTimer = new Timer(200, event -> {
            if (this.isBtnClicked) {
                return;
            }
            Messages.showErrorDialog((String)message, (String)CertificateBundle.message("certificate.check.error", new Object[0]));
        });
        focusLostTimer.setRepeats(false);
        focusLostTimer.start();
    }

    private void setKeyStorePasswordBorderStatus(boolean isCorrect) {
        if (this.oldColor == null) {
            this.oldColor = this.backgroundPanel.getBackground();
        }
        if (isCorrect == this.isPasswordCorrect) {
            return;
        }
        this.isPasswordCorrect = isCorrect;
        if (isCorrect) {
            this.backgroundPanel.setBackground(this.oldColor);
        } else {
            this.backgroundPanel.setBackground((Color)JBColor.RED);
        }
    }

    private void addCancelButtonListener() {
        this.cancelBtn.addActionListener(actionEvent -> {
            this.isBtnClicked = true;
            this.dispose();
        });
    }

    private void addNextButtonListener() {
        this.nextBtn.addActionListener(actionEvent -> {
            this.isBtnClicked = true;
            try {
                this.checkForm();
                if (this.commonConfigPanelVO.isAliasExist(CertificateManager.getAliasNameList(this.keystore))) {
                    HashMap<String, String> command = new HashMap<String, String>();
                    String dName = this.commonConfigPanelVO.getDName();
                    String encryptPassword = CryptUtil.getEncryptPassword(this.getP12Path(), this.keyStorePasswordInput.getPassword());
                    if ("CN=,OU=,O=,L=,ST=,C=".equals(dName)) {
                        dName = String.format(Locale.ENGLISH, "CN=%s,OU=,O=,L=,ST=,C=", this.commonConfigPanelVO.getAlias());
                    }
                    command.put("-keystore", this.getP12Path());
                    command.put("-storepass", encryptPassword);
                    command.put("-keypass", encryptPassword);
                    command.put("-dname", dName);
                    command.put("-alias", this.commonConfigPanelVO.getAlias());
                    command.put("-validity", this.commonConfigPanelVO.getValidity());
                    command.put("csrPath", this.csrPath);
                    command.put("csrFileName", this.csrFileName);
                    this.dispose();
                    this.navigateToGenerateCsr(command);
                } else {
                    this.prepareGenerateKey();
                }
            }
            catch (CertificateException exception) {
                Messages.showErrorDialog((String)exception.getMessage(), (String)exception.getTitle());
            }
            catch (KeyStoreException exception) {
                Messages.showErrorDialog((String)exception.getMessage(), (String)CertificateBundle.message("certificate.check.error", new Object[0]));
            }
            finally {
                this.isBtnClicked = false;
            }
        });
    }

    public void checkForm() throws CertificateException {
        try {
            this.checkKeyStorePath();
            PasswordUtil.checkPassword(this.keyStorePasswordInput.getPassword(), CertificateBundle.message("certificate.please.insert.keyStorePassword", new Object[0]));
            this.checkPassword();
            PasswordUtil.checkPassword(this.keyStorePasswordInput.getPassword(), this.confirmPasswordInput.getPassword());
            this.commonConfigPanelVO.checkForm();
        }
        catch (CertificateException exception) {
            throw new CertificateException(exception.getMessage(), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }

    public void fillPage(Map<String, String> cmdMap) throws CertificateException, KeyStoreException {
        if (cmdMap == null || cmdMap.isEmpty()) {
            return;
        }
        this.csrPath = cmdMap.get("csrPath");
        this.csrFileName = cmdMap.get("csrFileName");
        String keyStorePath = cmdMap.get("-keystore");
        SecureFileUtil.checkKeyStorePathValid(keyStorePath);
        File file = new File(keyStorePath);
        this.keyStoreDirInput.setText(file.getParent());
        this.keyStoreFileName.setText(file.getName());
        this.keyStorePasswordInput.setText(CryptUtil.getDecryptStorePassword(cmdMap.get("-storepass"), cmdMap.get("-keystore")));
        this.confirmPasswordInput.setText(CryptUtil.getDecryptStorePassword(cmdMap.get("-storepass"), cmdMap.get("-keystore")));
        this.commonConfigPanelVO.fillPage(cmdMap);
    }

    public void backFillKeyStore(String path, char[] passwords) {
        File file = new File(path);
        this.keyStoreDirInput.setText(file.getParent());
        this.keyStoreFileName.setText(file.getName());
        String password = new String(passwords);
        this.keyStorePasswordInput.setText(password);
        this.confirmPasswordInput.setText(password);
        this.commonConfigPanelVO.fillPassword(passwords);
        this.commonConfigPanelVO.fillExistingAliasInput(path);
        this.isChooseExisting = true;
        this.initChooseExistingPanel(this.isChooseExisting);
        Arrays.fill(passwords, '\u0000');
        this.setKeyStorePasswordBorderStatus(true);
    }

    public void checkPassword() throws CertificateException {
        if (!SecureFileUtil.fileExist(this.getP12Path())) {
            this.keystore = null;
            return;
        }
        this.keystore = CertificateManager.getKeyStore(this.getP12Path(), this.keyStorePasswordInput.getPassword());
    }

    private void prepareGenerateKey() throws CertificateException {
        this.nextBtn.setText(CertificateBundle.message("certificate.generate.button.text", new Object[0]));
        this.nextBtn.setEnabled(false);
        CertificateManager.asyncGenerateKeyOrCSR(this.getGenerateKeyCommand(), "generateKey", cmdResult -> {
            this.nextBtn.setText(CertificateBundle.message("generate.key.next.text", new Object[0]));
            this.nextBtn.setEnabled(true);
            if (!cmdResult) {
                Messages.showErrorDialog((String)CertificateBundle.message("generate.key.error", new Object[0]), (String)CertificateBundle.message("generate.key.title", new Object[0]));
                return;
            }
            try {
                Map<String, String> cmdMap = this.getGenerateKeyCommand();
                cmdMap.put("csrPath", this.csrPath);
                cmdMap.put("csrFileName", this.csrFileName);
                this.navigateToGenerateCsr(cmdMap);
            }
            catch (CertificateException exception) {
                Messages.showErrorDialog((String)exception.getMessage(), (String)CertificateBundle.message("generate.key.title", new Object[0]));
            }
        });
    }

    private void navigateToGenerateCsr(Map<String, String> cmdMap) throws CertificateException {
        this.dispose();
        ApplicationManager.getApplication().invokeLater(() -> {
            CertificateRequestFileConfig certificateRequestFileConfig = new CertificateRequestFileConfig(this.project);
            certificateRequestFileConfig.fillPage(cmdMap);
            certificateRequestFileConfig.setIsChooseExisting(this.isChooseExisting);
            certificateRequestFileConfig.show();
        });
        PropertiesComponent.getInstance((Project)this.project).setValue("last_keystore_path", this.getP12Path());
    }

    public Map<String, String> getGenerateKeyCommand() throws CertificateException {
        HashMap<String, String> command = new HashMap<String, String>();
        String aliasValue = this.commonConfigPanelVO.getAlias();
        String keyStoreFile = this.getP12Path();
        String keyPassValue = CryptUtil.getEncryptPassword(keyStoreFile, this.commonConfigPanelVO.getKeyPass());
        String keyStorePassword = CryptUtil.getEncryptPassword(keyStoreFile, this.keyStorePasswordInput.getPassword());
        String dName = this.commonConfigPanelVO.getDName();
        if ("CN=,OU=,O=,L=,ST=,C=".equals(dName)) {
            dName = String.format(Locale.ENGLISH, "CN=%s,OU=,O=,L=,ST=,C=", aliasValue);
        }
        command.put("-alias", aliasValue);
        command.put("-keyalg", "EC");
        command.put("-sigalg", "SHA256withECDSA");
        command.put("-groupname", "secp256r1");
        command.put("-keypass", keyPassValue);
        command.put("-keystore", keyStoreFile);
        command.put("-storepass", keyStorePassword);
        command.put("-validity", this.commonConfigPanelVO.getValidity());
        command.put("-dname", dName);
        return command;
    }

    public void clear() {
        this.keyStoreDirInput.setText(null);
        this.keyStoreFileName.setText(null);
        this.keyStorePasswordInput.setText(null);
        this.commonConfigPanelVO.clear();
    }

    private void checkKeyStorePath() throws CertificateException {
        Object fileName = this.keyStoreFileName.getText();
        if (fileName == null || ((String)fileName).isEmpty()) {
            throw new CertificateException(CertificateBundle.message("certificate.please.insert.keyStoreName", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        if (!((String)fileName).endsWith(".p12")) {
            fileName = (String)fileName + ".p12";
        }
        SecureFileUtil.checkFileNameAndDirValid((String)fileName, this.keyStoreDirInput.getText(), CertificateBundle.message("certificate.please.insert.keyStoreName", new Object[0]));
        String keyStorePath = this.getP12Path();
        if (!SecureFileUtil.parentFileExist(keyStorePath)) {
            throw new CertificateException(CertificateBundle.message("certificate.check.keyStorePath.exist", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        SecureFileUtil.validateParentDirectory(keyStorePath);
    }

    private String getP12Path() throws CertificateException {
        String fileName = this.keyStoreFileName.getText();
        String dirPath = this.keyStoreDirInput.getText();
        Object keyStorePathStr = Path.of(dirPath, fileName).normalize().toString();
        if (!((String)keyStorePathStr).endsWith(".p12")) {
            keyStorePathStr = (String)keyStorePathStr + ".p12";
        }
        return keyStorePathStr;
    }

    public void initChooseExistingPanel(boolean chooseExisting) {
        if (chooseExisting) {
            this.isChooseExisting = true;
            this.keyStorePasswordLabelStar.setVisible(false);
            this.keyStorePasswordLabel.setVisible(false);
            this.keyStorePasswordInput.setVisible(false);
            this.keyStorePasswordHelpLabel.setVisible(false);
            this.confirmPasswordStar.setVisible(false);
            this.confirmPasswordLabel.setVisible(false);
            this.confirmPasswordInput.setVisible(false);
            this.commonConfigPanelVO.setAliasVisible(false);
            this.commonConfigPanelVO.setExistingAliasVisible(true);
            this.chooseExistingLabel.setVisible(false);
            this.lbPathHint.setVisible(false);
            this.keyStoreFileName.setEnabled(false);
            this.keyStoreDirInput.setEnabled(false);
        }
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
        JBLabel jBLabel;
        JPasswordField jPasswordField;
        JLabel jLabel4;
        JLabel jLabel5;
        JLabel jLabel6;
        TextFieldWithBrowseButton textFieldWithBrowseButton;
        JLabel jLabel7;
        JLabel jLabel8;
        JLabel jLabel9;
        JLabel jLabel10;
        JLabel jLabel11;
        JLabel jLabel12;
        HyperlinkLabel hyperlinkLabel;
        JButton jButton;
        JButton jButton2;
        JPasswordField jPasswordField2;
        JPanel jPanel;
        JTextField jTextField;
        JPanel jPanel2;
        JPanel jPanel3;
        this.rootPanel = jPanel3 = new JPanel();
        jPanel3.setLayout(new BorderLayout(0, 0));
        jPanel3.setPreferredSize(new Dimension(500, -1));
        JPanel jPanel4 = new JPanel();
        jPanel4.setLayout((LayoutManager)new GridLayoutManager(12, 5, new Insets(10, 10, 10, 10), -1, -1, false, false));
        jPanel3.add((Component)jPanel4, "Center");
        jPanel4.setBorder(BorderFactory.createTitledBorder(BorderFactory.createEmptyBorder(), null, 0, 0, null, null));
        this.commonConfigPanel = jPanel2 = new JPanel();
        jPanel2.setLayout(new BorderLayout(0, 0));
        jPanel4.add((Component)jPanel2, new GridConstraints(8, 0, 1, 5, 0, 3, 3, 3, null, null, null));
        JPanel jPanel5 = new JPanel();
        jPanel5.setLayout(new CardLayout(0, 0));
        jPanel4.add((Component)jPanel5, new GridConstraints(6, 0, 1, 4, 0, 3, 0, 0, new Dimension(-1, 10), new Dimension(-1, 10), null));
        JPanel jPanel6 = new JPanel();
        jPanel6.setLayout((LayoutManager)new GridLayoutManager(1, 1, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel4.add((Component)jPanel6, new GridConstraints(1, 3, 1, 1, 0, 3, 3, 3, null, null, null));
        this.keyStoreFileName = jTextField = new JTextField();
        jPanel6.add((Component)jTextField, new GridConstraints(0, 0, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        JPanel jPanel7 = new JPanel();
        jPanel7.setLayout((LayoutManager)new GridLayoutManager(1, 1, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel4.add((Component)jPanel7, new GridConstraints(4, 3, 1, 1, 0, 3, 3, 3, null, null, null));
        this.backgroundPanel = jPanel = new JPanel();
        jPanel.setLayout((LayoutManager)new GridLayoutManager(1, 1, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel7.add((Component)jPanel, new GridConstraints(0, 0, 1, 1, 0, 3, 3, 3, null, null, null));
        this.keyStorePasswordInput = jPasswordField2 = new JPasswordField();
        jPanel.add((Component)jPasswordField2, new GridConstraints(0, 0, 1, 1, 8, 1, 6, 0, new Dimension(1, -1), new Dimension(150, -1), null));
        Spacer spacer = new Spacer();
        jPanel4.add((Component)spacer, new GridConstraints(0, 3, 1, 1, 0, 2, 1, 6, null, null, null));
        Spacer spacer2 = new Spacer();
        jPanel4.add((Component)spacer2, new GridConstraints(9, 3, 1, 1, 0, 2, 1, 6, null, null, null));
        JPanel jPanel8 = new JPanel();
        jPanel8.setLayout((LayoutManager)new GridLayoutManager(1, 4, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel4.add((Component)jPanel8, new GridConstraints(10, 0, 1, 5, 0, 3, 3, 3, null, new Dimension(30, -1), null));
        this.nextBtn = jButton2 = new JButton();
        jButton2.setText("Next");
        jPanel8.add((Component)jButton2, new GridConstraints(0, 3, 1, 1, 4, 0, 3, 0, null, null, null));
        this.cancelBtn = jButton = new JButton();
        jButton.setText("Cancel");
        jPanel8.add((Component)jButton, new GridConstraints(0, 2, 1, 1, 0, 0, 3, 3, null, null, null));
        Spacer spacer3 = new Spacer();
        jPanel8.add((Component)spacer3, new GridConstraints(0, 1, 1, 1, 0, 1, 6, 1, null, null, null));
        this.chooseExistingLabel = hyperlinkLabel = new HyperlinkLabel();
        jPanel8.add((Component)hyperlinkLabel, new GridConstraints(0, 0, 1, 1, 0, 0, 3, 3, null, null, null));
        JPanel jPanel9 = new JPanel();
        jPanel9.setLayout((LayoutManager)new GridLayoutManager(1, 5, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel4.add((Component)jPanel9, new GridConstraints(7, 0, 1, 4, 0, 3, 3, 3, null, null, null));
        this.keyLabel = jLabel12 = new JLabel();
        ((Component)jLabel12).setBackground(new Color(-855310));
        Font font = this.$$$getFont$$$(null, -1, -1, jLabel12.getFont());
        if (font != null) {
            jLabel12.setFont(font);
        }
        jLabel12.setText("Key");
        jPanel9.add((Component)jLabel12, new GridConstraints(0, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        JSeparator jSeparator = new JSeparator();
        jSeparator.setAlignmentX(0.5f);
        jSeparator.setAlignmentY(0.5f);
        jPanel9.add((Component)jSeparator, new GridConstraints(0, 1, 1, 1, 0, 1, 6, 6, null, null, null));
        this.keyStorePasswordHelpLabel = jLabel11 = new JLabel();
        jLabel11.setText("");
        jPanel4.add((Component)jLabel11, new GridConstraints(4, 4, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.keyStoreFileLabel = jLabel10 = new JLabel();
        jLabel10.setText("Key store file (*.p12):");
        jPanel4.add((Component)jLabel10, new GridConstraints(1, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.keyStorePasswordLabel = jLabel9 = new JLabel();
        jLabel9.setText("Key store password:");
        jPanel4.add((Component)jLabel9, new GridConstraints(4, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.keyStoreFileStar = jLabel8 = new JLabel();
        ((Component)jLabel8).setForeground(new Color(-2402208));
        jLabel8.setText("*");
        jPanel4.add((Component)jLabel8, new GridConstraints(1, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.keyStorePasswordLabelStar = jLabel7 = new JLabel();
        ((Component)jLabel7).setForeground(new Color(-2402208));
        jLabel7.setText("*");
        jPanel4.add((Component)jLabel7, new GridConstraints(4, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        Spacer spacer4 = new Spacer();
        jPanel4.add((Component)spacer4, new GridConstraints(11, 2, 1, 1, 0, 2, 1, 6, new Dimension(-1, 5), null, null));
        JLabel jLabel13 = new JLabel();
        ((Component)jLabel13).setForeground(new Color(-2402208));
        jLabel13.setText("*");
        jPanel4.add((Component)jLabel13, new GridConstraints(2, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        JPanel jPanel10 = new JPanel();
        jPanel10.setLayout((LayoutManager)new GridLayoutManager(1, 1, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel4.add((Component)jPanel10, new GridConstraints(2, 3, 1, 1, 0, 3, 3, 3, null, null, null));
        this.keyStoreDirInput = textFieldWithBrowseButton = new TextFieldWithBrowseButton();
        jPanel10.add((Component)textFieldWithBrowseButton, new GridConstraints(0, 0, 1, 1, 0, 1, 6, 0, null, null, null));
        this.keyStoreDirLabel = jLabel6 = new JLabel();
        jLabel6.setText("Select file save path:");
        jPanel4.add((Component)jLabel6, new GridConstraints(2, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.confirmPasswordStar = jLabel5 = new JLabel();
        ((Component)jLabel5).setForeground(new Color(-2402208));
        jLabel5.setText("*");
        jPanel4.add((Component)jLabel5, new GridConstraints(5, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.confirmPasswordLabel = jLabel4 = new JLabel();
        jLabel4.setText("Confirm password:");
        jPanel4.add((Component)jLabel4, new GridConstraints(5, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.confirmPasswordInput = jPasswordField = new JPasswordField();
        jPanel4.add((Component)jPasswordField, new GridConstraints(5, 3, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        JLabel jLabel14 = new JLabel();
        jLabel14.setText("");
        jPanel4.add((Component)jLabel14, new GridConstraints(2, 4, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.lbPathHint = jBLabel = new JBLabel();
        jPanel4.add((Component)jBLabel, new GridConstraints(3, 3, 1, 1, 8, 0, 3, 3, null, null, null));
        this.keyStoreFileHelpLabel = jLabel3 = new JLabel();
        jLabel3.setText("");
        jPanel4.add((Component)jLabel3, new GridConstraints(1, 4, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        Spacer spacer5 = new Spacer();
        jPanel3.add((Component)spacer5, "West");
        Spacer spacer6 = new Spacer();
        jPanel3.add((Component)spacer6, "East");
        JPanel jPanel11 = new JPanel();
        jPanel11.setLayout((LayoutManager)new GridLayoutManager(1, 5, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel11.setPreferredSize(new Dimension(421, 40));
        jPanel3.add((Component)jPanel11, "North");
        this.generateKeyLabel = jLabel2 = new JLabel();
        jLabel2.setIcon(new ImageIcon(((Object)((Object)this)).getClass().getResource("/menu_icons/running.png")));
        jLabel2.setText("Generate Key");
        jPanel11.add((Component)jLabel2, new GridConstraints(0, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.generateCsrLabel = jLabel = new JLabel();
        jLabel.setIcon(new ImageIcon(((Object)((Object)this)).getClass().getResource("/menu_icons/loading.png")));
        jLabel.setText("Generate CSR");
        jPanel11.add((Component)jLabel, new GridConstraints(0, 3, 1, 1, 8, 0, 0, 0, null, null, null));
        Spacer spacer7 = new Spacer();
        jPanel11.add((Component)spacer7, new GridConstraints(0, 0, 1, 1, 0, 1, 6, 1, null, null, null));
        Spacer spacer8 = new Spacer();
        jPanel11.add((Component)spacer8, new GridConstraints(0, 4, 1, 1, 0, 1, 6, 1, null, null, null));
        JSeparator jSeparator2 = new JSeparator();
        jPanel11.add((Component)jSeparator2, new GridConstraints(0, 2, 1, 1, 0, 1, 6, 6, null, null, null));
    }

    public /* synthetic */ JComponent $$$getRootComponent$$$() {
        return this.rootPanel;
    }

    private /* synthetic */ Font $$$getFont$$$(String string, int n, int n2, Font font) {
        Font font2;
        if (font == null) {
            return null;
        }
        String string2 = string == null ? font.getName() : ((font2 = new Font(string, 0, 10)).canDisplay('a') && font2.canDisplay('1') ? string : font.getName());
        Font font3 = new Font(string2, n >= 0 ? n : font.getStyle(), n2 >= 0 ? n2 : font.getSize());
        boolean bl = System.getProperty("os.name", "").toLowerCase(Locale.ENGLISH).startsWith("mac");
        Font font4 = bl ? new Font(font3.getFamily(), font3.getStyle(), font3.getSize()) : new StyleContext().getFont(font3.getFamily(), font3.getStyle(), font3.getSize());
        return font4 instanceof FontUIResource ? font4 : new FontUIResource(font4);
    }
}

