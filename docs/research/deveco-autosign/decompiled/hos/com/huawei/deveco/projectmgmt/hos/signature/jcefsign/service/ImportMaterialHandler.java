/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil
 *  com.huawei.deveco.projectmgmt.ohos.utils.TraceUtils
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.model.sign.CertConfig
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.ModalityState
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.util.text.StringUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil;
import com.huawei.deveco.projectmgmt.ohos.utils.TraceUtils;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.model.sign.CertConfig;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.ModalityState;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.util.text.StringUtil;
import java.awt.Component;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.security.NoSuchAlgorithmException;
import java.security.PublicKey;
import java.security.UnrecoverableKeyException;
import java.security.cert.Certificate;
import java.security.cert.CertificateException;
import java.security.cert.CertificateExpiredException;
import java.security.cert.CertificateNotYetValidException;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import javax.swing.JPanel;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class ImportMaterialHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(ImportMaterialHandler.class);
    private static final String FEATURE_IMPORT_CER = "importcer";
    private static final Pattern CERTIFICATE_PATTERN = Pattern.compile("-----BEGIN CERTIFICATE-----[\\s\\S]*?-----END CERTIFICATE-----");
    private final Project project;
    private final JPanel rootPanel;

    public ImportMaterialHandler(Project project, JPanel rootPanel) {
        this.rootPanel = rootPanel;
        this.project = project;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            ImportMaterialHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            ImportMaterialHandler.$$$reportNull$$$0(1);
        }
        TraceUtils.traceUsage((ProjectModel)ProjectModelManager.getInstance().getTargetProjectModel(this.project), (String)FEATURE_IMPORT_CER);
        ApplicationManager.getApplication().invokeLater(() -> {
            LOGGER.info("upload product query import material");
            if (StringUtil.isEmpty((String)data)) {
                LOGGER.warn("Failed to import material, received data is empty");
                return;
            }
            ImportData importData = this.parseImportData(data, callback);
            if (importData == null) {
                return;
            }
            String errorMsg = this.validateAll(importData);
            if (errorMsg != null) {
                Messages.showErrorDialog((String)errorMsg, (String)HosProjectMgmtBundle.message("import.material.error.dialog.title", new Object[0]));
                return;
            }
            this.applyCertConfig(importData, callback);
        }, ModalityState.stateForComponent((Component)this.rootPanel));
    }

    private ImportData parseImportData(String data, @NotNull CefQueryCallback callback) {
        if (callback == null) {
            ImportMaterialHandler.$$$reportNull$$$0(2);
        }
        try {
            ImportData importData = (ImportData)JSON.parseObject((String)data, ImportData.class);
            if (importData == null) {
                return null;
            }
            if (StringUtil.isEmpty((String)importData.storeFile()) || StringUtil.isEmpty((String)importData.storePassword()) || StringUtil.isEmpty((String)importData.certPath()) || StringUtil.isEmpty((String)importData.keyAlias()) || StringUtil.isEmpty((String)importData.aliasPassword)) {
                LOGGER.warn("Failed to import material: required field is null or empty.");
                return null;
            }
            return importData;
        }
        catch (JSONException e) {
            LOGGER.warn("Failed to import material: parse json failed.");
            return null;
        }
    }

    private String validateAll(ImportData data) {
        KeyStore keyStore;
        if (!new File(data.storeFile()).exists()) {
            return HosProjectMgmtBundle.message("keyStorePath.check.exist", new Object[0]);
        }
        if (!new File(data.certPath()).exists()) {
            return HosProjectMgmtBundle.message("certificate.check.exist", new Object[0]);
        }
        if (!this.checkCertValidate(data.certPath())) {
            return HosProjectMgmtBundle.message("certificate.check.validate", new Object[0]);
        }
        try {
            keyStore = this.loadKeyStore(data.storeFile(), data.storePassword());
        }
        catch (IOException | KeyStoreException | NoSuchAlgorithmException | CertificateException e) {
            return HosProjectMgmtBundle.message("p12.and.storePassword.mismatch", new Object[0]);
        }
        if (!this.validateAlias(keyStore, data.keyAlias())) {
            return HosProjectMgmtBundle.message("sign.config.alias.not.exist", data.keyAlias());
        }
        if (!this.validateAliasPassword(keyStore, data.keyAlias(), data.aliasPassword)) {
            return HosProjectMgmtBundle.message("alias.and.aliasPassword.mismatch", new Object[0]);
        }
        if (!this.validateCertAndP12Match(data.certPath(), keyStore, data.keyAlias())) {
            return HosProjectMgmtBundle.message("cer.and.p12.mismatch", new Object[0]);
        }
        return null;
    }

    private void applyCertConfig(ImportData data, @NotNull CefQueryCallback callback) {
        ProjectModel projectModel;
        if (callback == null) {
            ImportMaterialHandler.$$$reportNull$$$0(3);
        }
        if ((projectModel = ProjectModelManager.getInstance().getTargetProjectModel(this.project)) == null || !(projectModel instanceof HvigorProjectModelV2)) {
            LOGGER.warn("Failed to import material, project is invalid");
            return;
        }
        HvigorProjectModelV2 hvigorProjectModelV2 = (HvigorProjectModelV2)projectModel;
        CertConfig certConfig = new CertConfig(data.storeFile(), data.keyAlias(), data.certPath());
        hvigorProjectModelV2.setCertConfig(certConfig);
        callback.success("");
    }

    private boolean checkCertValidate(String certPath) {
        String certContent = AutoSigningConfigsService.getLocalFileContent(certPath);
        Matcher matcher = CERTIFICATE_PATTERN.matcher(certContent);
        while (matcher.find()) {
            try {
                X509Certificate certificate = AutoSigningConfigsService.decodeBase64ToX509Certificate(matcher.group());
                certificate.checkValidity();
            }
            catch (IOException | CertificateExpiredException | CertificateNotYetValidException e) {
                LOGGER.warn(String.format(Locale.ENGLISH, "checkCertificateInValidityPeriod: %s", e.getMessage()));
                return false;
            }
        }
        return true;
    }

    private boolean validateAlias(KeyStore keyStore, String alias) {
        try {
            return keyStore.containsAlias(alias);
        }
        catch (KeyStoreException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "validateAliasPassword unexpected error: %s", exception.getMessage()));
            return false;
        }
    }

    private boolean validateAliasPassword(KeyStore keyStore, String alias, String aliasPassword) {
        try {
            keyStore.getKey(alias, aliasPassword.toCharArray());
            return true;
        }
        catch (UnrecoverableKeyException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "validateAliasPassword failed: %s", exception.getMessage()));
            return false;
        }
        catch (KeyStoreException | NoSuchAlgorithmException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "validateAliasPassword unexpected error: %s", exception.getMessage()));
            return false;
        }
    }

    private KeyStore loadKeyStore(String storeFile, String storePassword) throws IOException, NoSuchAlgorithmException, CertificateException, KeyStoreException {
        try (FileInputStream fileInputStream = new FileInputStream(storeFile);){
            KeyStore keyStore = KeyStore.getInstance("PKCS12");
            keyStore.load(fileInputStream, storePassword.toCharArray());
            KeyStore keyStore2 = keyStore;
            return keyStore2;
        }
    }

    private boolean validateCertAndP12Match(String certPath, KeyStore keyStore, String keyAlias) {
        File cerFile = new File(SignConfigFuncUtil.convertAbsolutePath((String)certPath));
        if (!cerFile.exists()) {
            return false;
        }
        try {
            Certificate p12Cert = keyStore.getCertificate(keyAlias);
            if (p12Cert == null) {
                return false;
            }
            PublicKey p12PublicKey = p12Cert.getPublicKey();
            if (p12PublicKey == null) {
                return false;
            }
            String cerFileContent = AutoSigningConfigsService.getLocalFileContent(SignConfigFuncUtil.convertAbsolutePath((String)certPath));
            Matcher matcher = CERTIFICATE_PATTERN.matcher(cerFileContent);
            ArrayList<X509Certificate> x509CertificateChain = new ArrayList<X509Certificate>();
            while (matcher.find()) {
                X509Certificate certificate = AutoSigningConfigsService.decodeBase64ToX509Certificate(matcher.group());
                x509CertificateChain.add(certificate);
            }
            byte[] p12PublicKeyEncoded = p12PublicKey.getEncoded();
            X509Certificate matchedCert = x509CertificateChain.stream().filter(cer -> Arrays.equals(p12PublicKeyEncoded, cer.getPublicKey().getEncoded())).findFirst().orElse(null);
            if (matchedCert == null) {
                LOGGER.warn("Public keys do not match between P12 and CER");
                return false;
            }
            return true;
        }
        catch (IOException | KeyStoreException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "validateCertAndP12Match failed: %s", exception.getMessage()));
            return false;
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "data";
                break;
            }
            case 1: 
            case 2: 
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "callback";
                break;
            }
        }
        objectArray2[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/ImportMaterialHandler";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "onQuery";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "parseImportData";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "applyCertConfig";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    private record ImportData(String storeFile, String storePassword, String certPath, String keyAlias, String aliasPassword) {
    }
}

