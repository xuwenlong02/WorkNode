/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.util.text.StringUtil
 */
package com.huawei.deveco.certificate.manager;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.certificate.manager.CmdListener;
import com.huawei.deveco.certificate.util.CryptUtil;
import com.huawei.deveco.certificate.util.FilePermissionUtil;
import com.huawei.deveco.certificate.util.KeyCSRFileUtil;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.util.text.StringUtil;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Paths;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Enumeration;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import javax.swing.SwingUtilities;

public class CertificateManager {
    private static final Logger LOG = Logger.getInstance(CertificateManager.class);
    private static final Logger LOGGER = Logger.getInstance(CertificateManager.class);
    private static final int DAYS = 365;
    private static final String STORE_TYPE = "pkcs12";
    private static final String TOOL_PATH = File.separator + "jbr" + File.separator + "bin" + File.separator;
    private static final String MAC_TOOL_PATH = "/jbr/Contents/Home/bin/";

    public static void asyncGenerateKeyOrCSR(Map<String, String> command, String commandOptions, CmdListener cmdListener) {
        ((CompletableFuture)CompletableFuture.supplyAsync(() -> {
            try {
                boolean isSuccess = CertificateManager.generateKeyOrCSR(command, commandOptions);
                return String.valueOf(isSuccess);
            }
            catch (IOException | InterruptedException e) {
                LOGGER.warn(commandOptions + " excute error: " + e.getMessage());
                return String.valueOf(false);
            }
        }).whenComplete((result, e) -> SwingUtilities.invokeLater(() -> {
            if (e != null) {
                cmdListener.isCmdCompleted(false);
                return;
            }
            cmdListener.isCmdCompleted(Boolean.parseBoolean(result));
        }))).exceptionally(e -> {
            LOGGER.warn("Future exception: " + e.getMessage());
            return String.valueOf(false);
        });
    }

    public static boolean generateKeyOrCSR(Map<String, String> command, String commandOptions) throws IOException, InterruptedException {
        boolean isSuccess;
        String keyToolPath = CertificateManager.getKeyToolPath();
        if (StringUtil.isEmpty((String)keyToolPath) || !Paths.get(keyToolPath, new String[0]).toFile().exists()) {
            LOG.warn("No available JDK is found.");
            SwingUtilities.invokeLater(() -> Messages.showWarningDialog((String)CertificateBundle.message("huawei.jdk.path.notFound.error", new Object[0]), (String)""));
            return false;
        }
        if (command.size() == 0) {
            return false;
        }
        ProcessBuilder processBuilder = commandOptions.equals("generateKey") ? new ProcessBuilder(keyToolPath, "-genkeypair", "-alias", command.get("-alias"), "-keyalg", command.get("-keyalg"), "-sigalg", command.get("-sigalg"), "-groupname", command.get("-groupname"), "-dname", command.get("-dname"), "-keypass", CryptUtil.getDecryptStorePassword(command.get("-keypass"), command.get("-keystore")), "-validity", String.valueOf(KeyCSRFileUtil.convertStringToInteger(command.get("-validity")) * 365), "-keystore", command.get("-keystore"), "-storepass", CryptUtil.getDecryptStorePassword(command.get("-storepass"), command.get("-keystore")), "-storetype", STORE_TYPE) : new ProcessBuilder(keyToolPath, "-certreq", "-alias", command.get("-alias"), "-sigalg", command.get("-sigalg"), "-keypass", CryptUtil.getDecryptStorePassword(command.get("-keypass"), command.get("-keystore")), "-keystore", command.get("-keystore"), "-storepass", CryptUtil.getDecryptStorePassword(command.get("-storepass"), command.get("-keystore")), "-storetype", STORE_TYPE, "-file", command.get("-file"));
        processBuilder.redirectErrorStream(true);
        Process process = processBuilder.start();
        try (InputStream is = process.getInputStream();
             InputStreamReader isr = new InputStreamReader(is, StandardCharsets.UTF_8);
             BufferedReader bufferedReader = new BufferedReader(isr);){
            String line = bufferedReader.readLine();
            while (line != null) {
                line = bufferedReader.readLine();
            }
        }
        int exitValue = process.waitFor();
        boolean bl = isSuccess = exitValue == 0;
        if (isSuccess) {
            String filePath = commandOptions.equals("generateKey") ? command.get("-keystore") : command.get("-file");
            FilePermissionUtil.changeFilePermission(filePath);
        }
        return isSuccess;
    }

    private static String getKeyTool() {
        return CertificateManager.isWindows() ? "keytool.exe" : "keytool";
    }

    private static boolean isWindows() {
        return System.getProperty("os.name").startsWith("Windows");
    }

    private static String getKeyToolPath() {
        String jdkPath = FileUtil.toSystemDependentName((String)PathManager.getHomePath()) + TOOL_PATH;
        if (SystemInfo.isMac || SystemInfo.isLinux) {
            jdkPath = FileUtil.toSystemDependentName((String)PathManager.getHomePath()) + MAC_TOOL_PATH;
        }
        if (StringUtil.isEmpty((String)jdkPath)) {
            return "";
        }
        return jdkPath + CertificateManager.getKeyTool();
    }

    public static KeyStore getKeyStore(String keyStorePath, char[] password) throws CertificateException {
        if (!StringUtil.isEmpty((String)keyStorePath) && password != null && password.length != 0) {
            KeyStore keyStore;
            FileInputStream is = new FileInputStream(new File(keyStorePath));
            try {
                KeyStore keyStore2 = KeyStore.getInstance(KeyStore.getDefaultType());
                keyStore2.load(is, password);
                keyStore = keyStore2;
            }
            catch (Throwable throwable) {
                try {
                    try {
                        ((InputStream)is).close();
                    }
                    catch (Throwable throwable2) {
                        throwable.addSuppressed(throwable2);
                    }
                    throw throwable;
                }
                catch (IOException | KeyStoreException | NoSuchAlgorithmException | java.security.cert.CertificateException e) {
                    LOGGER.warn((Throwable)e);
                    throw new CertificateException(CertificateBundle.message("certificate.check.keyStorePassword", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
                }
            }
            ((InputStream)is).close();
            return keyStore;
        }
        return null;
    }

    public static List<String> getAliasNameList(KeyStore keyStore) throws KeyStoreException {
        if (keyStore == null) {
            return Collections.emptyList();
        }
        Enumeration<String> enumeration = keyStore.aliases();
        ArrayList<String> aliasList = new ArrayList<String>();
        while (enumeration.hasMoreElements()) {
            String alias = enumeration.nextElement();
            aliasList.add(alias);
        }
        return aliasList;
    }

    public static boolean deleteAlias(String alias, String keyStorePath, String keyStorePassword) throws IOException, InterruptedException {
        if (StringUtil.isEmpty((String)alias) || StringUtil.isEmpty((String)keyStorePath) || StringUtil.isEmpty((String)keyStorePassword)) {
            return true;
        }
        ProcessBuilder processBuilder = new ProcessBuilder(CertificateManager.getKeyToolPath(), "-delete", "-alias", alias, "-keystore", keyStorePath, "-storepass", CryptUtil.getDecryptStorePassword(keyStorePassword, keyStorePath));
        processBuilder.redirectErrorStream(true);
        Process process = processBuilder.start();
        try (InputStream is = process.getInputStream();
             InputStreamReader isr = new InputStreamReader(is, StandardCharsets.UTF_8);
             BufferedReader bufferedReader = new BufferedReader(isr);){
            String line = bufferedReader.readLine();
            while (line != null) {
                line = bufferedReader.readLine();
            }
        }
        int exitValue = process.waitFor();
        return exitValue == 0;
    }
}

