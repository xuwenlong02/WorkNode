/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.options.Configurable
 *  com.intellij.openapi.ui.ComboBox
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.ui.dsl.builder.impl.CollapsibleTitledSeparatorImpl
 *  com.intellij.uiDesigner.core.GridConstraints
 *  com.intellij.uiDesigner.core.GridLayoutManager
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.certificate.component;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.common.CertificateIcons;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.certificate.manager.CertificateManager;
import com.huawei.deveco.certificate.util.CryptUtil;
import com.huawei.deveco.certificate.util.KeyCSRFileUtil;
import com.huawei.deveco.certificate.util.PasswordUtil;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.options.Configurable;
import com.intellij.openapi.ui.ComboBox;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.ui.dsl.builder.impl.CollapsibleTitledSeparatorImpl;
import com.intellij.uiDesigner.core.GridConstraints;
import com.intellij.uiDesigner.core.GridLayoutManager;
import java.awt.BorderLayout;
import java.awt.CardLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Insets;
import java.awt.LayoutManager;
import java.awt.event.ActionListener;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Consumer;
import java.util.regex.Pattern;
import javax.swing.BorderFactory;
import javax.swing.ComboBoxEditor;
import javax.swing.Icon;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JPasswordField;
import javax.swing.JSpinner;
import javax.swing.JTextField;
import javax.swing.SpinnerNumberModel;
import javax.swing.Timer;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.text.JTextComponent;
import org.jetbrains.annotations.Nullable;

public class CommonConfigPanel
implements Configurable {
    private static final Logger LOGGER = Logger.getInstance(CommonConfigPanel.class);
    private static final Pattern REG_ALIAS = Pattern.compile("[a-zA-Z0-9-_.\\s]{1,64}");
    private static final Pattern REG_VALID = Pattern.compile("[^`\"\\\\]{1,64}");
    private static final Pattern REG_COUNTRY_CODE = Pattern.compile("[^`\"\\\\]{2}");
    private static final int DELAY_TIME = 300;
    private final Timer debounceTimer;
    private JPanel rootPanel;
    private JPanel advancedSettingPanel;
    private JPanel advancedSetting;
    private JPasswordField passwordInput;
    private JPasswordField confirmPasswordInput;
    private JSpinner validityInput;
    private JTextField aliasInput;
    private JTextField firstAndLastNameInput;
    private JTextField organizationalUnitInput;
    private JTextField organizationInput;
    private JTextField cityOrLocalityInput;
    private JTextField stateOrProvinceInput;
    private JTextField countryCodeInput;
    private JLabel aliasHelpLabel;
    private JLabel passWordHelpLabel;
    private JLabel confirmPasswordLabel;
    private JLabel confirmPasswordStar;
    private JLabel aliasLabel;
    private JLabel passwordLabel;
    private JLabel validity;
    private JLabel firstAndLastName;
    private JLabel organizationalUnit;
    private JLabel organization;
    private JLabel cityOrLocality;
    private JLabel stateOrProvince;
    private JLabel countryCode;
    private JLabel firstAndLastNameLabel;
    private JLabel organizationalUnitLabel;
    private JLabel organizationLabel;
    private JLabel cityLabel;
    private JLabel stateLabel;
    private JLabel countryLabel;
    private JLabel passwordStar;
    private JLabel existingAliasLabel;
    private JLabel aliasStar;
    private JLabel existingAliasStar;
    private JLabel existingAliasHelpLabel;
    private ComboBox existingAliasInput;
    private String encryptedPassword;
    private String keyStoreFile;
    private KeyStore keyStore;

    public CommonConfigPanel(Consumer<Boolean> dialogResize) {
        ActionListener actionListener = event -> this.executeTextChangeLogic();
        this.$$$setupUI$$$();
        this.debounceTimer = new Timer(300, actionListener);
        SpinnerNumberModel model = new SpinnerNumberModel(25, 1, 100, 1);
        this.validityInput.setModel(model);
        this.initGenerateKeyPageUI();
        this.initPageTexts();
        this.addExistingAliasInputListener();
        this.addAliasInputListener();
        CollapsibleTitledSeparatorImpl separator = new CollapsibleTitledSeparatorImpl(CertificateBundle.message("certificate.advance.setting.separator.title", new Object[0]));
        separator.setExpanded(false);
        this.advancedSetting.setVisible(false);
        separator.onAction(expand -> {
            this.advancedSetting.setVisible((boolean)expand);
            ApplicationManager.getApplication().invokeLater(() -> dialogResize.accept((Boolean)expand));
            return null;
        });
        this.advancedSettingPanel.add((Component)separator, "Center");
    }

    private void initGenerateKeyPageUI() {
        this.passwordStar.setVisible(false);
        this.passwordLabel.setVisible(false);
        this.passwordInput.setVisible(false);
        this.passWordHelpLabel.setVisible(false);
        this.confirmPasswordLabel.setVisible(false);
        this.confirmPasswordStar.setVisible(false);
        this.confirmPasswordInput.setVisible(false);
        this.passwordInput.setEnabled(false);
        this.passWordHelpLabel.setToolTipText(CertificateBundle.message("singing.config.password.info", new Object[0]));
        this.existingAliasInput.setEditable(true);
        Icon helpIcon = CertificateIcons.getHelpIcon();
        this.aliasHelpLabel.setIcon(helpIcon);
        this.existingAliasHelpLabel.setIcon(helpIcon);
        this.passWordHelpLabel.setIcon(helpIcon);
        this.firstAndLastNameLabel.setIcon(helpIcon);
        this.organizationalUnitLabel.setIcon(helpIcon);
        this.organizationLabel.setIcon(helpIcon);
        this.cityLabel.setIcon(helpIcon);
        this.stateLabel.setIcon(helpIcon);
        this.countryLabel.setIcon(helpIcon);
    }

    private void initPageTexts() {
        this.aliasLabel.setText(CertificateBundle.message("common.alias.text", new Object[0]));
        this.existingAliasLabel.setText(CertificateBundle.message("common.alias.text", new Object[0]));
        this.passwordLabel.setText(CertificateBundle.message("common.password.text", new Object[0]));
        this.confirmPasswordLabel.setText(CertificateBundle.message("common.confirm.password.text", new Object[0]));
        this.validity.setText(CertificateBundle.message("common.validity.text", new Object[0]));
        this.firstAndLastName.setText(CertificateBundle.message("common.first.and.last.name.text", new Object[0]));
        this.organizationalUnit.setText(CertificateBundle.message("common.organizational.unit.text", new Object[0]));
        this.organization.setText(CertificateBundle.message("common.organization.text", new Object[0]));
        this.cityOrLocality.setText(CertificateBundle.message("common.city.or.locality", new Object[0]));
        this.stateOrProvince.setText(CertificateBundle.message("common.state.or.province", new Object[0]));
        this.countryCode.setText(CertificateBundle.message("common.country.code.text", new Object[0]));
        this.aliasHelpLabel.setToolTipText(CertificateBundle.message("certificate.alias.only.lowercase", new Object[0]));
        this.existingAliasHelpLabel.setToolTipText(CertificateBundle.message("certificate.alias.only.lowercase", new Object[0]));
        this.passWordHelpLabel.setToolTipText(CertificateBundle.message("singing.config.password.rule.info", new Object[0]));
        this.firstAndLastNameLabel.setToolTipText(CertificateBundle.message("singing.config.firstAndLastName.info", new Object[0]));
        this.organizationalUnitLabel.setToolTipText(CertificateBundle.message("singing.config.organizationalUnit.info", new Object[0]));
        this.organizationLabel.setToolTipText(CertificateBundle.message("singing.config.organization.info", new Object[0]));
        this.cityLabel.setToolTipText(CertificateBundle.message("singing.config.cityOrLocality.info", new Object[0]));
        this.stateLabel.setToolTipText(CertificateBundle.message("singing.config.stateOrProvince.info", new Object[0]));
        this.countryLabel.setToolTipText(CertificateBundle.message("singing.config.countryCode.info", new Object[0]));
    }

    private void addExistingAliasInputListener() {
        ComboBoxEditor comboBoxEditor = this.existingAliasInput.getEditor();
        if (comboBoxEditor == null || comboBoxEditor.getEditorComponent() == null) {
            return;
        }
        Component editorComp = this.existingAliasInput.getEditor().getEditorComponent();
        if (editorComp instanceof JTextComponent) {
            final JTextComponent editor = (JTextComponent)editorComp;
            editor.getDocument().addDocumentListener(new DocumentListener(){

                @Override
                public void insertUpdate(DocumentEvent event) {
                    CommonConfigPanel.this.aliasInput.setText(editor.getText());
                }

                @Override
                public void removeUpdate(DocumentEvent event) {
                    CommonConfigPanel.this.aliasInput.setText(editor.getText());
                }

                @Override
                public void changedUpdate(DocumentEvent event) {
                }
            });
        }
    }

    private void addAliasInputListener() {
        this.aliasInput.getDocument().addDocumentListener(new DocumentListener(){

            @Override
            public void insertUpdate(DocumentEvent event) {
                CommonConfigPanel.this.onAliasTextChanged();
            }

            @Override
            public void removeUpdate(DocumentEvent event) {
                CommonConfigPanel.this.onAliasTextChanged();
            }

            @Override
            public void changedUpdate(DocumentEvent event) {
            }
        });
    }

    private void onAliasTextChanged() {
        if (this.debounceTimer.isRunning()) {
            this.debounceTimer.stop();
        }
        this.debounceTimer.start();
    }

    private void executeTextChangeLogic() {
        try {
            this.setAdvancedSettingEnabled(!this.isAliasExist(CertificateManager.getAliasNameList(this.keyStore)));
        }
        catch (KeyStoreException exception) {
            Messages.showErrorDialog((String)CertificateBundle.message("certificate.check.alias.not.exists", new Object[0]), (String)CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }

    public String getDisplayName() {
        return CertificateBundle.message("create.new.key.title", new Object[0]);
    }

    @Nullable
    public JComponent createComponent() {
        return this.rootPanel;
    }

    public boolean isModified() {
        return true;
    }

    public void apply() {
    }

    public void checkForm() throws CertificateException {
        this.checkAlias();
        PasswordUtil.checkPassword(this.passwordInput.getPassword(), this.confirmPasswordInput.getPassword());
        try {
            this.checkCertificateForm();
        }
        catch (CertificateException e) {
            throw new CertificateException(e.getMessage(), e.getTitle());
        }
    }

    public boolean isAliasExist(List<String> aliasList) {
        return !aliasList.isEmpty() && aliasList.contains(this.aliasInput.getText().toLowerCase(Locale.ROOT));
    }

    public void checkCertificateMethod(String str, String message, Pattern reg) throws CertificateException {
        if (StringUtil.isNotEmpty((String)str) && !reg.matcher(str).matches()) {
            throw new CertificateException(message, CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }

    public String getAlias() {
        return this.aliasInput.getText();
    }

    public char[] getKeyPass() {
        return this.passwordInput.getPassword();
    }

    public String getDName() {
        return "CN=" + this.escape(this.firstAndLastNameInput.getText()) + ",OU=" + this.escape(this.organizationalUnitInput.getText()) + ",O=" + this.escape(this.organizationInput.getText()) + ",L=" + this.escape(this.cityOrLocalityInput.getText()) + ",ST=" + this.escape(this.stateOrProvinceInput.getText()) + ",C=" + this.escape(this.countryCodeInput.getText());
    }

    private String escape(String original) {
        return original.replace(",", "\\,").replace("+", "\\+").replace(";", "\\;").replace(">", "\\>").replace(" ", "\\ ").replace("<", "\\<");
    }

    public String getValidity() {
        return this.validityInput.getValue().toString();
    }

    public void clear() {
        this.aliasInput.setText(null);
        this.passwordInput.setText(null);
        this.confirmPasswordInput.setText(null);
        this.validityInput.setValue(25);
        this.firstAndLastNameInput.setText(null);
        this.organizationalUnitInput.setText(null);
        this.organizationInput.setText(null);
        this.cityOrLocalityInput.setText(null);
        this.stateOrProvinceInput.setText(null);
        this.countryCodeInput.setText(null);
    }

    private void setAdvancedSettingEnabled(boolean isEditable) {
        this.validityInput.setEnabled(isEditable);
        this.firstAndLastNameInput.setEnabled(isEditable);
        this.organizationalUnitInput.setEnabled(isEditable);
        this.organizationInput.setEnabled(isEditable);
        this.cityOrLocalityInput.setEnabled(isEditable);
        this.stateOrProvinceInput.setEnabled(isEditable);
        this.countryCodeInput.setEnabled(isEditable);
    }

    public void fillPassword(char[] keyStorePassword) {
        this.passwordInput.setText(new String(keyStorePassword));
        this.confirmPasswordInput.setText(new String(keyStorePassword));
    }

    public void fillExistingAliasInput(String keyStoreFile) {
        this.keyStoreFile = keyStoreFile;
        try {
            this.keyStore = CertificateManager.getKeyStore(keyStoreFile, this.passwordInput.getPassword());
            List<String> aliasList = CertificateManager.getAliasNameList(this.keyStore);
            if (aliasList == null || aliasList.isEmpty()) {
                return;
            }
            this.existingAliasInput.removeAllItems();
            for (String alias : aliasList) {
                this.existingAliasInput.addItem((Object)alias);
            }
        }
        catch (CertificateException | KeyStoreException exception) {
            Messages.showErrorDialog((String)exception.getMessage(), (String)CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }

    public void fillPage(Map<String, String> cmdMap) throws CertificateException, KeyStoreException {
        if (cmdMap == null || cmdMap.isEmpty()) {
            return;
        }
        String password = CryptUtil.getDecryptStorePassword(cmdMap.get("-keypass"), cmdMap.get("-keystore"));
        this.passwordInput.setText(password);
        this.aliasInput.setText(cmdMap.get("-alias"));
        this.fillExistingAliasInput(cmdMap.get("-keystore"));
        this.keyStore = CertificateManager.getKeyStore(cmdMap.get("-keystore"), this.passwordInput.getPassword());
        List<String> aliasList = CertificateManager.getAliasNameList(this.keyStore);
        int index = !aliasList.contains(cmdMap.get("-alias").toLowerCase(Locale.ROOT)) ? 0 : aliasList.indexOf(cmdMap.get("-alias"));
        this.existingAliasInput.setSelectedIndex(index);
        this.validityInput.setValue(KeyCSRFileUtil.convertStringToInteger(cmdMap.get("-validity")));
        this.confirmPasswordInput.setText(password);
        String dbName = cmdMap.get("-dname");
        this.parseAndFillDbName(dbName);
    }

    public void setAliasVisible(Boolean enableVisable) {
        this.aliasStar.setVisible(enableVisable);
        this.aliasLabel.setVisible(enableVisable);
        this.aliasInput.setVisible(enableVisable);
        this.aliasHelpLabel.setVisible(enableVisable);
    }

    public void setExistingAliasVisible(Boolean enableVisable) {
        this.existingAliasStar.setVisible(enableVisable);
        this.existingAliasLabel.setVisible(enableVisable);
        this.existingAliasInput.setVisible(enableVisable.booleanValue());
        this.existingAliasHelpLabel.setVisible(enableVisable);
    }

    private void checkCertificateForm() throws CertificateException {
        try {
            this.checkCertificateMethod(this.firstAndLastNameInput.getText(), CertificateBundle.message("certificate.check.firstAndLastName", new Object[0]), REG_VALID);
            this.checkCertificateMethod(this.organizationalUnitInput.getText(), CertificateBundle.message("certificate.check.organizationalUnit", new Object[0]), REG_VALID);
            this.checkCertificateMethod(this.organizationInput.getText(), CertificateBundle.message("certificate.check.organization", new Object[0]), REG_VALID);
            this.checkCertificateMethod(this.cityOrLocalityInput.getText(), CertificateBundle.message("certificate.check.cityOrLocality", new Object[0]), REG_VALID);
            this.checkCertificateMethod(this.stateOrProvinceInput.getText(), CertificateBundle.message("certificate.check.stateOrProvince", new Object[0]), REG_VALID);
            this.checkCertificateMethod(this.countryCodeInput.getText(), CertificateBundle.message("certificate.check.countryCode", new Object[0]), REG_COUNTRY_CODE);
        }
        catch (CertificateException e) {
            throw new CertificateException(e.getMessage(), e.getTitle());
        }
    }

    private void checkAlias() throws CertificateException {
        if (StringUtil.isEmpty((String)this.aliasInput.getText())) {
            throw new CertificateException(CertificateBundle.message("certificate.please.insert.alias", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        if (!REG_ALIAS.matcher(this.aliasInput.getText()).matches()) {
            throw new CertificateException(CertificateBundle.message("certificate.check.alias", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }

    private void parseAndFillDbName(String dbName) {
        String[] elements = dbName.split(",");
        HashMap<String, String> map = new HashMap<String, String>();
        for (String str : elements) {
            int index = str.indexOf(61);
            if (index == -1) {
                LOGGER.warn("parse dbName failed" + str);
                continue;
            }
            String key = str.substring(0, index);
            String value = str.substring(index + 1);
            map.put(key, value);
        }
        this.firstAndLastNameInput.setText((String)map.get("CN"));
        this.organizationalUnitInput.setText((String)map.get("OU"));
        this.organizationInput.setText((String)map.get("O"));
        this.cityOrLocalityInput.setText((String)map.get("L"));
        this.stateOrProvinceInput.setText((String)map.get("ST"));
        this.countryCodeInput.setText((String)map.get("C"));
    }

    private /* synthetic */ void $$$setupUI$$$() {
        JLabel jLabel;
        ComboBox comboBox;
        JLabel jLabel2;
        JLabel jLabel3;
        JLabel jLabel4;
        JLabel jLabel5;
        JLabel jLabel6;
        JLabel jLabel7;
        JLabel jLabel8;
        JLabel jLabel9;
        JLabel jLabel10;
        JLabel jLabel11;
        JLabel jLabel12;
        JSpinner jSpinner;
        JLabel jLabel13;
        JTextField jTextField;
        JTextField jTextField2;
        JTextField jTextField3;
        JLabel jLabel14;
        JTextField jTextField4;
        JLabel jLabel15;
        JTextField jTextField5;
        JLabel jLabel16;
        JLabel jLabel17;
        JLabel jLabel18;
        JTextField jTextField6;
        JLabel jLabel19;
        JPanel jPanel;
        JPanel jPanel2;
        JLabel jLabel20;
        JLabel jLabel21;
        JPasswordField jPasswordField;
        JPasswordField jPasswordField2;
        JLabel jLabel22;
        JLabel jLabel23;
        JTextField jTextField7;
        JLabel jLabel24;
        JPanel jPanel3;
        this.rootPanel = jPanel3 = new JPanel();
        jPanel3.setLayout(new BorderLayout(0, 0));
        jPanel3.setPreferredSize(new Dimension(420, 378));
        JPanel jPanel4 = new JPanel();
        jPanel4.setLayout((LayoutManager)new GridLayoutManager(6, 6, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel4.setToolTipText("");
        jPanel3.add((Component)jPanel4, "Center");
        jPanel4.setBorder(BorderFactory.createTitledBorder(BorderFactory.createEmptyBorder(), null, 0, 0, null, null));
        this.passwordLabel = jLabel24 = new JLabel();
        jLabel24.setText("Password:");
        jPanel4.add((Component)jLabel24, new GridConstraints(2, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.aliasInput = jTextField7 = new JTextField();
        jTextField7.setText("");
        jPanel4.add((Component)jTextField7, new GridConstraints(0, 3, 1, 2, 0, 1, 6, 0, null, new Dimension(1, -1), null));
        this.aliasLabel = jLabel23 = new JLabel();
        jLabel23.setText("Alias:");
        jPanel4.add((Component)jLabel23, new GridConstraints(0, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.confirmPasswordLabel = jLabel22 = new JLabel();
        jLabel22.setText("Confirm password:");
        jPanel4.add((Component)jLabel22, new GridConstraints(3, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.passwordInput = jPasswordField2 = new JPasswordField();
        jPasswordField2.setText("");
        jPanel4.add((Component)jPasswordField2, new GridConstraints(2, 3, 1, 2, 8, 1, 6, 0, new Dimension(1, -1), new Dimension(1, -1), null));
        this.confirmPasswordInput = jPasswordField = new JPasswordField();
        jPanel4.add((Component)jPasswordField, new GridConstraints(3, 3, 1, 2, 8, 1, 6, 0, new Dimension(1, -1), new Dimension(1, -1), null));
        this.aliasHelpLabel = jLabel21 = new JLabel();
        jLabel21.setText("");
        jPanel4.add((Component)jLabel21, new GridConstraints(0, 5, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        JPanel jPanel5 = new JPanel();
        jPanel5.setLayout(new CardLayout(0, 0));
        jPanel4.add((Component)jPanel5, new GridConstraints(0, 0, 5, 1, 0, 3, 3, 3, null, new Dimension(8, -1), null));
        this.passWordHelpLabel = jLabel20 = new JLabel();
        jLabel20.setText("");
        jPanel4.add((Component)jLabel20, new GridConstraints(2, 5, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.advancedSettingPanel = jPanel2 = new JPanel();
        jPanel2.setLayout(new BorderLayout(0, 0));
        jPanel4.add((Component)jPanel2, new GridConstraints(4, 1, 1, 4, 0, 3, 3, 0, null, null, null));
        this.advancedSetting = jPanel = new JPanel();
        jPanel.setLayout((LayoutManager)new GridLayoutManager(7, 3, new Insets(0, 0, 0, 0), -1, -1, false, false));
        ((Component)jPanel).setVisible(true);
        jPanel4.add((Component)jPanel, new GridConstraints(5, 2, 1, 4, 0, 3, 3, 3, null, null, null));
        this.firstAndLastName = jLabel19 = new JLabel();
        jLabel19.setText("First and last name:");
        jPanel.add((Component)jLabel19, new GridConstraints(1, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.firstAndLastNameInput = jTextField6 = new JTextField();
        jPanel.add((Component)jTextField6, new GridConstraints(1, 1, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.organizationalUnit = jLabel18 = new JLabel();
        jLabel18.setText("Organizational unit:");
        jPanel.add((Component)jLabel18, new GridConstraints(2, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.organization = jLabel17 = new JLabel();
        jLabel17.setText("Organization:");
        jPanel.add((Component)jLabel17, new GridConstraints(3, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.cityOrLocality = jLabel16 = new JLabel();
        jLabel16.setText("City or locality:");
        jPanel.add((Component)jLabel16, new GridConstraints(4, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.cityOrLocalityInput = jTextField5 = new JTextField();
        jPanel.add((Component)jTextField5, new GridConstraints(4, 1, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.stateOrProvince = jLabel15 = new JLabel();
        jLabel15.setText("State or province:");
        jPanel.add((Component)jLabel15, new GridConstraints(5, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.stateOrProvinceInput = jTextField4 = new JTextField();
        jPanel.add((Component)jTextField4, new GridConstraints(5, 1, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.countryCode = jLabel14 = new JLabel();
        jLabel14.setText("Country code(XX):");
        jPanel.add((Component)jLabel14, new GridConstraints(6, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.countryCodeInput = jTextField3 = new JTextField();
        jPanel.add((Component)jTextField3, new GridConstraints(6, 1, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.organizationalUnitInput = jTextField2 = new JTextField();
        jPanel.add((Component)jTextField2, new GridConstraints(2, 1, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.organizationInput = jTextField = new JTextField();
        jPanel.add((Component)jTextField, new GridConstraints(3, 1, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.validity = jLabel13 = new JLabel();
        jLabel13.setText("Validity(years):");
        jPanel.add((Component)jLabel13, new GridConstraints(0, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.validityInput = jSpinner = new JSpinner();
        jSpinner.setToolTipText("");
        jPanel.add((Component)jSpinner, new GridConstraints(0, 1, 1, 1, 8, 0, 6, 0, null, new Dimension(20, -1), null));
        this.firstAndLastNameLabel = jLabel12 = new JLabel();
        jLabel12.setHorizontalTextPosition(2);
        jLabel12.setText("");
        jPanel.add((Component)jLabel12, new GridConstraints(1, 2, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.organizationalUnitLabel = jLabel11 = new JLabel();
        jLabel11.setText("");
        jPanel.add((Component)jLabel11, new GridConstraints(2, 2, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.organizationLabel = jLabel10 = new JLabel();
        jLabel10.setText("");
        jPanel.add((Component)jLabel10, new GridConstraints(3, 2, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.stateLabel = jLabel9 = new JLabel();
        jLabel9.setText("");
        jPanel.add((Component)jLabel9, new GridConstraints(5, 2, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.countryLabel = jLabel8 = new JLabel();
        jLabel8.setText("");
        jPanel.add((Component)jLabel8, new GridConstraints(6, 2, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.cityLabel = jLabel7 = new JLabel();
        jLabel7.setText("");
        jPanel.add((Component)jLabel7, new GridConstraints(4, 2, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
        this.passwordStar = jLabel6 = new JLabel();
        ((Component)jLabel6).setForeground(new Color(-2402208));
        jLabel6.setText("*");
        jPanel4.add((Component)jLabel6, new GridConstraints(2, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.aliasStar = jLabel5 = new JLabel();
        ((Component)jLabel5).setForeground(new Color(-2402208));
        jLabel5.setHorizontalAlignment(2);
        jLabel5.setText("*");
        jPanel4.add((Component)jLabel5, new GridConstraints(0, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.confirmPasswordStar = jLabel4 = new JLabel();
        ((Component)jLabel4).setForeground(new Color(-2402208));
        jLabel4.setText("*");
        jPanel4.add((Component)jLabel4, new GridConstraints(3, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.existingAliasStar = jLabel3 = new JLabel();
        ((Component)jLabel3).setForeground(new Color(-2402208));
        jLabel3.setText("*");
        jPanel4.add((Component)jLabel3, new GridConstraints(1, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.existingAliasLabel = jLabel2 = new JLabel();
        jLabel2.setText("Alias:");
        jPanel4.add((Component)jLabel2, new GridConstraints(1, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.existingAliasInput = comboBox = new ComboBox();
        jPanel4.add((Component)comboBox, new GridConstraints(1, 3, 1, 2, 0, 1, 6, 0, null, null, null));
        this.existingAliasHelpLabel = jLabel = new JLabel();
        jLabel.setText("");
        jPanel4.add((Component)jLabel, new GridConstraints(1, 5, 1, 1, 8, 0, 0, 0, new Dimension(24, 24), new Dimension(24, 24), new Dimension(24, 24)));
    }

    public /* synthetic */ JComponent $$$getRootComponent$$$() {
        return this.rootPanel;
    }
}

