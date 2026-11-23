/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.common.security.encrypt.CryptoKit
 *  com.huawei.deveco.common.security.encrypt.CryptoKitFactory
 *  com.huawei.deveco.common.security.encrypt.KeyManager
 *  com.huawei.deveco.common.security.exception.CryptoException
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosMaterial
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.huawei.deveco.sdkmanager.core.domain.ApiVersion
 *  com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.apache.commons.codec.binary.Base64
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.ide.PooledThreadExecutor
 */
package com.huawei.deveco.projectmgmt.ohos.signature.utils;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.common.security.encrypt.CryptoKit;
import com.huawei.deveco.common.security.encrypt.CryptoKitFactory;
import com.huawei.deveco.common.security.encrypt.KeyManager;
import com.huawei.deveco.common.security.exception.CryptoException;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.common.ConfigConstant;
import com.huawei.deveco.projectmgmt.ohos.signature.common.OhosSignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.DebugSignConfigFuncUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignFilePermissionUtil;
import com.huawei.deveco.projectmgmt.ohos.template.utils.TemplateConstant;
import com.huawei.deveco.projectmgmt.ohos.utils.StringNormalizer;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosMaterial;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.huawei.deveco.sdkmanager.core.domain.ApiVersion;
import com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.io.BufferedInputStream;
import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.OpenOption;
import java.nio.file.Paths;
import java.security.DrbgParameters;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.security.NoSuchAlgorithmException;
import java.security.PublicKey;
import java.security.SecureRandom;
import java.security.UnrecoverableKeyException;
import java.security.cert.Certificate;
import java.security.cert.CertificateException;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executor;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.ide.PooledThreadExecutor;

public class SignConfigFuncUtil {
    private static final Logger LOG = Logger.getInstance(SignConfigFuncUtil.class);
    private static final ExecutorService EXECUTOR_QUEUE = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-SIGNATURE", (Executor)PooledThreadExecutor.INSTANCE, (int)2);
    private static final int TIME_OUT = 30;
    private static final KeyManager KEY_MANAGER = new KeyManager();
    private static final CryptoKit CRYPTO_KIT = CryptoKitFactory.getInstance((String)OhosSignatureMgmtBundle.message("auto.sign.crypto.algorithm", new Object[0]));
    private static final String DEBUG_PROFILE_TEMPLATE = "UnsgnedReleasedProfileTemplate.json";
    private static final String RELEASE_DEFAULT_ALIAS = "OpenHarmony Application Profile Release";
    private static final String PROFILE_OUTFILE = "-outFile";
    private static final String PROFILE_RELEASE_OUTFILE = "--out";
    private static final String NEWLINE_CHARACTER = "\n";
    private static final String END_CERTIFICATE = "-----END CERTIFICATE-----";
    private static final String ERROR_MESSAGE = "ERROR";
    private static final String ORGANIZATION_NAME = "C=CN,O=Organization,OU=Unit,CN=ide_demo_app";
    private static final String PERMISSION = "--permission";
    private static final int SLEEP_TIME = 6;
    private static final String RELEASE_PROFILE = "distribution-certificate";
    private static final Pattern CERTIFICATE_PATTERN = Pattern.compile("-----BEGIN CERTIFICATE-----[\\s\\S]*?-----END CERTIFICATE-----");
    private static final String EXCEPTION_MESSAGE = "Exception";
    private static final String WHITE_SPACE = "\\s+";

    public static void generateSigningConfigs(String bundleName, String configName) throws SignException {
        AutoSignPathUtil.checkPathIsExist();
        String keyStorePath = AutoSignPathUtil.getKeyStorePath(configName);
        String csrPath = AutoSignPathUtil.getCsrPath(configName);
        String cerPath = AutoSignPathUtil.getCertPath(configName);
        if (!SignConfigFuncUtil.reGenerateSignInfo(bundleName, keyStorePath, cerPath, AutoSignPathUtil.getReleaseProfilePath(configName))) {
            return;
        }
        String signTemplatePath = AutoSignPathUtil.getSignTemplatePath();
        SignConfigManager.getInstance().setRepeatBundleName(bundleName);
        SignConfigFuncUtil.generateKeyFile(keyStorePath, signTemplatePath);
        SignConfigFuncUtil.generateCSRFile(csrPath, keyStorePath, signTemplatePath);
        SignConfigFuncUtil.generateCerFile(csrPath, cerPath, signTemplatePath);
        SignConfigFuncUtil.generateReleaseProfileFile(bundleName, configName, signTemplatePath);
        if (StringUtils.isNotEmpty((CharSequence)SignConfigFuncUtil.verifyDebugProfileFile(AutoSignPathUtil.getReleaseProfilePath(configName)))) {
            LOG.info("Re-execute build.p7b");
            SignConfigFuncUtil.generateReleaseProfileFile(bundleName, configName, signTemplatePath);
        }
    }

    public static void generateKeyFile(String storePath, String signTemplatePath) throws SignException {
        if (!AutoSignPathUtil.validateFilePath(storePath) || !AutoSignPathUtil.validateFilePath(signTemplatePath)) {
            return;
        }
        File storeFile = new File(storePath);
        if (storeFile.exists() && !FileUtil.delete((File)storeFile)) {
            LOG.warn("generateKeyFile failed to delete File.");
            throw new SignException(1101, "");
        }
        List<String> commandList = SignConfigFuncUtil.getGenerateKeyParam(storePath);
        ProcessBuilder processBuilder = new ProcessBuilder(commandList);
        processBuilder.directory(new File(signTemplatePath));
        LOG.info("AutoSign_generateKeyFile");
        List<String> result = SignConfigFuncUtil.executeCommand(new String[commandList.size()], processBuilder);
        SignConfigFuncUtil.setErrorMessage(result);
        SignFilePermissionUtil.changeFilePermission(storePath);
    }

    public static void generateCSRFile(String csrPath, String keyStorePath, String signTemplatePath) throws SignException {
        if (!(AutoSignPathUtil.validateFilePath(csrPath) && AutoSignPathUtil.validateFilePath(keyStorePath) && AutoSignPathUtil.validateFilePath(signTemplatePath))) {
            return;
        }
        File csrFile = new File(csrPath);
        if (csrFile.exists() && !FileUtil.delete((File)csrFile)) {
            LOG.warn("generateCSRFile failed to delete File.");
            throw new SignException(1101, "");
        }
        List<String> commandList = SignConfigFuncUtil.getGenerateCSRParam(keyStorePath, AutoSignPathUtil.compatiblePathSpaces(csrPath));
        ProcessBuilder processBuilder = new ProcessBuilder(commandList);
        processBuilder.directory(new File(signTemplatePath));
        LOG.info("AutoSign_generateCSRFile");
        List<String> result = SignConfigFuncUtil.executeCommand(new String[commandList.size()], processBuilder);
        SignConfigFuncUtil.setErrorMessage(result);
        SignFilePermissionUtil.changeFilePermission(csrPath);
    }

    public static void generateCerFile(String csrPath, String cerPath, String signTemplatePath) throws SignException {
        if (!AutoSignPathUtil.validateFilePath(cerPath) || !AutoSignPathUtil.validateFilePath(signTemplatePath)) {
            LOG.warn("generateCerFile: validate command param failed");
            return;
        }
        List<String> commandList = SignConfigFuncUtil.getGenerateCerParam(csrPath, AutoSignPathUtil.compatiblePathSpaces(cerPath));
        ProcessBuilder processBuilder = new ProcessBuilder(commandList);
        processBuilder.directory(new File(signTemplatePath));
        LOG.info("AutoSign_generateCerFile");
        List<String> result = SignConfigFuncUtil.executeCommand(new String[commandList.size()], processBuilder);
        SignConfigFuncUtil.setErrorMessage(result);
        SignFilePermissionUtil.changeFilePermission(cerPath);
    }

    private static void generateReleaseProfileFile(String bundleName, String configName, String signTemplatePath) throws SignException {
        ApiVersion compileSdkVersion = SignConfigManager.getInstance().getProjectModel().getFullCompileSdkVersion();
        if (ComponentVersionUtil.compareApiVersion((ApiVersion)compileSdkVersion, (ApiVersion)TemplateConstant.FULL_API_VERSION_8) < 0) {
            SignConfigFuncUtil.generateApi7ProfileFile(bundleName, configName, signTemplatePath);
            return;
        }
        String cerFilePath = AutoSignPathUtil.getCertPath(configName);
        SignConfigFuncUtil.writeProfileTemplateFile(bundleName, true, signTemplatePath + DEBUG_PROFILE_TEMPLATE, cerFilePath);
        SignConfigFuncUtil.generateNewProfileFile(bundleName, configName, signTemplatePath);
        SignFilePermissionUtil.changeFilePermission(AutoSignPathUtil.getReleaseProfilePath(configName));
    }

    private static void generateNewProfileFile(String bundleName, String configName, String signTemplatePath) throws SignException {
        AutoSignPathUtil.validateBundleName(bundleName);
        AutoSignPathUtil.validateConfigName(configName);
        if (!AutoSignPathUtil.validateFilePath(signTemplatePath)) {
            LOG.warn("generateNewProfileFile: validate command param failed");
            return;
        }
        String profileFile = AutoSignPathUtil.getReleaseProfilePath(configName);
        if (new File(profileFile).exists() && !FileUtil.delete((File)new File(profileFile))) {
            LOG.warn("generateNewProfileFile failed to delete File.");
        }
        String[] command = new String[]{AutoSignPathUtil.getJavaToolPath()};
        String[] params = OhosSignatureMgmtBundle.message("generate.local.profile", new Object[0]).split(WHITE_SPACE);
        ArrayList<String> paramsList = new ArrayList<String>(Arrays.asList(params));
        paramsList.add(RELEASE_DEFAULT_ALIAS);
        paramsList.add(PROFILE_OUTFILE);
        paramsList.add(AutoSignPathUtil.compatiblePathSpaces(profileFile));
        ArrayList<String> commandList = new ArrayList<String>(Arrays.asList(command));
        commandList.addAll(paramsList);
        ProcessBuilder processBuilder = new ProcessBuilder(commandList);
        processBuilder.directory(new File(signTemplatePath));
        LOG.info("AutoSign_generateReleaseProfileFile");
        List<String> result = SignConfigFuncUtil.executeCommand(params, processBuilder);
        SignConfigFuncUtil.setErrorMessage(result);
    }

    private static void generateApi7ProfileFile(String bundleName, String configName, String signTemplatePath) throws SignException {
        AutoSignPathUtil.validateBundleName(bundleName);
        AutoSignPathUtil.validateConfigName(configName);
        if (!AutoSignPathUtil.validateFilePath(signTemplatePath)) {
            return;
        }
        String[] params = OhosSignatureMgmtBundle.message("generate.api7.profile", bundleName, AutoSignPathUtil.getCertPath(configName)).split(WHITE_SPACE);
        ArrayList<String> paramsList = new ArrayList<String>(Arrays.asList(params));
        paramsList.add(RELEASE_DEFAULT_ALIAS);
        paramsList.add(PROFILE_RELEASE_OUTFILE);
        paramsList.add(AutoSignPathUtil.compatiblePathSpaces(AutoSignPathUtil.getReleaseProfilePath(configName)));
        Set<String> reqPermissions = SignConfigManager.getInstance().getReqPermissions();
        for (String permission : reqPermissions) {
            paramsList.add(PERMISSION);
            paramsList.add(permission);
        }
        String[] command = new String[]{AutoSignPathUtil.getJavaToolPath()};
        ArrayList<String> commandList = new ArrayList<String>(Arrays.asList(command));
        commandList.addAll(paramsList);
        ProcessBuilder processBuilder = new ProcessBuilder(commandList);
        processBuilder.directory(new File(signTemplatePath));
        LOG.info("AutoSign_generateApi7DebugProfileFile");
        List<String> result = SignConfigFuncUtil.executeCommand(params, processBuilder);
        SignConfigFuncUtil.setErrorMessage(result);
    }

    public static void setErrorMessage(List<String> result) throws SignException {
        if (!result.isEmpty() && result.toString().toLowerCase(Locale.ENGLISH).contains(ERROR_MESSAGE.toLowerCase(Locale.ENGLISH))) {
            throw new SignException(1101, "");
        }
    }

    public static List<String> executeCommand(String[] params, ProcessBuilder processBuilder) {
        Process process;
        ArrayList<String> result = new ArrayList<String>();
        processBuilder.redirectErrorStream(true);
        try {
            process = processBuilder.start();
        }
        catch (IOException exception) {
            LOG.warn(String.format(Locale.ENGLISH, "execute cmd error: %s", processBuilder.toString()));
            return result;
        }
        Future<?> submit = EXECUTOR_QUEUE.submit(() -> {
            try (BufferedReader br = new BufferedReader(new InputStreamReader(process.getInputStream(), StandardCharsets.UTF_8));){
                String line;
                while ((line = br.readLine()) != null) {
                    result.add(line);
                }
            }
            catch (IOException e) {
                LOG.warn(String.format(Locale.ROOT, "executeHdcCommand:%s", e.getMessage()));
            }
        });
        try {
            submit.get(30L, TimeUnit.SECONDS);
        }
        catch (InterruptedException | ExecutionException | TimeoutException exception) {
            process.destroy();
            LOG.info(String.format(Locale.ROOT, "Java command %s execution timed out:%s , process destroyed", Arrays.toString(params), exception.getMessage()));
        }
        if (!(params.length == 0 || result.isEmpty() || ((Object)result).toString().contains("verify-profile") || ((Object)result).toString().contains("udid of current device is :"))) {
            LOG.info(String.format(Locale.ROOT, "Command result:%s", ((Object)result).toString()));
        }
        return result;
    }

    public static String getCertificateFile(String filePath) {
        StringBuilder stringBuilder = new StringBuilder();
        File file = new File(filePath);
        if (!file.exists()) {
            return "";
        }
        try (InputStreamReader reader = new InputStreamReader((InputStream)new BufferedInputStream(Files.newInputStream(file.toPath(), new OpenOption[0])), StandardCharsets.UTF_8);
             BufferedReader bufferedReader = new BufferedReader(reader);){
            String line = bufferedReader.readLine();
            while (line != null) {
                stringBuilder.append(line + NEWLINE_CHARACTER);
                if (END_CERTIFICATE.equals(line)) {
                    break;
                }
                line = bufferedReader.readLine();
            }
        }
        catch (IOException e) {
            LOG.info(String.format(Locale.ROOT, "getCertificateFile:%s", e.getMessage()));
            return "";
        }
        return stringBuilder.toString();
    }

    public static void writeProfileTemplateFile(String bundleName, boolean isRelease, String profileTemplate, String cerFilePath) throws SignException {
        int errorCode;
        String jsonStr = SignConfigFuncUtil.readFile(profileTemplate);
        int n = errorCode = isRelease ? 1102 : 1104;
        if (StringUtil.isEmpty((String)jsonStr)) {
            LOG.info("getProfileTemplate read fail");
            throw new SignException(errorCode, "");
        }
        try {
            JSONObject tempJsonObject = JSON.parseObject((String)jsonStr);
            JSONObject jsonBundleInfo = tempJsonObject.getJSONObject("bundle-info");
            if (jsonBundleInfo == null) {
                LOG.info("getProfileTemplate read fail");
                throw new SignException(errorCode, "");
            }
            jsonBundleInfo.put((Object)"bundle-name", (Object)bundleName);
            String certificateContent = SignConfigFuncUtil.getCertificateFile(cerFilePath);
            String certificateTitle = isRelease ? RELEASE_PROFILE : "development-certificate";
            jsonBundleInfo.put((Object)certificateTitle, (Object)certificateContent);
            DebugSignConfigFuncUtil.modifyDebugProfileTemplate(tempJsonObject, isRelease);
            String templateContent = JSON.toJSONString((Object)tempJsonObject, (JSONWriter.Feature[])new JSONWriter.Feature[]{JSONWriter.Feature.PrettyFormat});
            Files.write(Paths.get(profileTemplate, new String[0]), templateContent.getBytes(StandardCharsets.UTF_8), new OpenOption[0]);
        }
        catch (IOException ioException) {
            LOG.info(String.format(Locale.ROOT, "getProfileTemplate read fail:%s", ioException.getMessage()));
            throw new SignException(errorCode, "");
        }
        catch (JSONException e) {
            LOG.warn("getProfileTemplate read fail: parse json failed");
            throw new SignException(errorCode, "");
        }
    }

    public static String getEncryptPassword(String storeFile, String password) {
        if (StringUtil.isEmpty((String)storeFile) || StringUtil.isEmpty((String)password)) {
            return "";
        }
        String materialDir = new File(StringNormalizer.normalize(SignConfigFuncUtil.convertAbsolutePath(storeFile))).getParent();
        if (!new File(materialDir).exists()) {
            LOG.warn("Failed to convert the path. Check the configured path.");
        }
        String encrpyStorePassword = "";
        try {
            byte[] encrpyKey = KEY_MANAGER.readOrCreateKey(materialDir);
            encrpyStorePassword = CRYPTO_KIT.encrypt2Hex(encrpyKey, password);
        }
        catch (CryptoException | ArrayIndexOutOfBoundsException | IllegalArgumentException | IllegalStateException e) {
            LOG.warn(String.format(Locale.ROOT, "%s,%s", ProjectMgmtBundle.message("auto.sign.encryption.exist.error", new Object[0]), e.getMessage()));
        }
        return encrpyStorePassword;
    }

    public static String getDecryptStorePassword(String storeFile, String storePassword) {
        if (StringUtil.isEmpty((String)storeFile)) {
            return "";
        }
        String meterialDir = new File(SignConfigFuncUtil.convertAbsolutePath(storeFile)).getParent();
        String decrptStorePassword = "";
        try {
            byte[] encrpyKey = KEY_MANAGER.readOrCreateKey(meterialDir);
            decrptStorePassword = CRYPTO_KIT.decryptHex2Str(encrpyKey, storePassword);
        }
        catch (CryptoException | ArrayIndexOutOfBoundsException | IllegalArgumentException | IllegalStateException e) {
            LOG.info(String.format(Locale.ROOT, "etDecryptStorePassword error:%s", e.getMessage()));
        }
        return decrptStorePassword;
    }

    public static String convertAbsolutePath(String storeFile) {
        String newStoreFile = storeFile;
        if (storeFile != null && !new File(storeFile).exists()) {
            try {
                if (SignConfigManager.getInstance().getProjectModel() != null && SignConfigManager.getInstance().getProjectModel().getProjectPath() != null) {
                    String parentPath = SignConfigManager.getInstance().getProjectModel().getProjectPath();
                    newStoreFile = new File(parentPath, storeFile).getCanonicalPath();
                }
            }
            catch (IOException ioException) {
                LOG.info(String.format(Locale.ROOT, "convertAbsolutePath fail:%s", ioException.getMessage()));
            }
        }
        return newStoreFile;
    }

    public static KeyStore loadKeyStore(String storeFile, String storePassword) throws IOException, NoSuchAlgorithmException, CertificateException, KeyStoreException {
        try (FileInputStream fileInputStream = new FileInputStream(SignConfigFuncUtil.convertAbsolutePath(storeFile));){
            KeyStore keyStore = KeyStore.getInstance("PKCS12");
            keyStore.load(fileInputStream, storePassword.toCharArray());
            KeyStore keyStore2 = keyStore;
            return keyStore2;
        }
    }

    public static boolean validateStorePassword(String storeFile, String storePassword) {
        try {
            SignConfigFuncUtil.loadKeyStore(storeFile, storePassword);
            return true;
        }
        catch (IOException | KeyStoreException | NoSuchAlgorithmException | CertificateException exception) {
            LOG.warn(String.format(Locale.ENGLISH, "validateStorePassword failed: %s", exception.getMessage()));
            return false;
        }
    }

    public static boolean validateAlias(String storeFile, String storePassword, String alias) {
        try {
            KeyStore keyStore = SignConfigFuncUtil.loadKeyStore(storeFile, storePassword);
            return keyStore.containsAlias(alias);
        }
        catch (IOException | KeyStoreException | NoSuchAlgorithmException | CertificateException exception) {
            LOG.warn(String.format(Locale.ENGLISH, "validateAlias failed: %s", exception.getMessage()));
            return false;
        }
    }

    public static boolean validateAliasPassword(String storeFile, String storePassword, String alias, String aliasPassword) {
        try {
            KeyStore keyStore = SignConfigFuncUtil.loadKeyStore(storeFile, storePassword);
            keyStore.getKey(alias, aliasPassword.toCharArray());
            return true;
        }
        catch (UnrecoverableKeyException exception) {
            LOG.warn(String.format(Locale.ENGLISH, "validateAliasPassword failed: %s", exception.getMessage()));
            return false;
        }
        catch (IOException | KeyStoreException | NoSuchAlgorithmException | CertificateException exception) {
            LOG.warn(String.format(Locale.ENGLISH, "validateAliasPassword unexpected error: %s", exception.getMessage()));
            return false;
        }
    }

    public static String getDebugData() {
        byte[] ivKey = new byte[8];
        try {
            SecureRandom secureRandom = SecureRandom.getInstance("DRBG", DrbgParameters.instantiation(128, DrbgParameters.Capability.RESEED_ONLY, null));
            secureRandom.nextBytes(ivKey);
            return org.apache.commons.codec.binary.Base64.encodeBase64URLSafeString((byte[])ivKey).replaceAll("[-_=]", "");
        }
        catch (NoSuchAlgorithmException e) {
            LOG.info(String.format(Locale.ROOT, "getDebugData fail:%s", e.getMessage()));
            return "";
        }
    }

    private static List<String> getGenerateKeyParam(String storePath) {
        return Stream.of(AutoSignPathUtil.getKeyToolPath(), "-genkeypair", "-alias", "debugKey", "-keyalg", "EC", "-sigalg", "SHA256withECDSA", "-keystore", AutoSignPathUtil.compatiblePathSpaces(storePath), "-storetype", "pkcs12", "-validity", "9125", "-storepass", SignConfigFuncUtil.getKey(storePath), "-keypass", SignConfigFuncUtil.getKey(storePath), "-dname", ORGANIZATION_NAME).collect(Collectors.toList());
    }

    private static List<String> getGenerateCSRParam(String storePath, String csrPath) {
        return Stream.of(AutoSignPathUtil.getKeyToolPath(), "-certreq", "-alias", "debugKey", "-keystore", AutoSignPathUtil.compatiblePathSpaces(storePath), "-storepass", SignConfigFuncUtil.getKey(storePath), "-storetype", "pkcs12", "-file", csrPath).collect(Collectors.toList());
    }

    private static List<String> getGenerateCerParam(String csrParh, String cerFile) {
        return Stream.of(AutoSignPathUtil.getKeyToolPath(), "-gencert", "-infile", AutoSignPathUtil.compatiblePathSpaces(csrParh), "-outfile", cerFile, "-keystore", "OpenHarmony.p12", "-sigalg", "SHA384withECDSA", "-storepass", "123456", "-validity", "3650", "-rfc", "-ext", "KeyUsage:critical=digitalSignature", "-alias", "OpenHarmony Application CA").collect(Collectors.toList());
    }

    public static String readFile(String filePath) {
        StringBuilder jsonContentBuilder = new StringBuilder();
        File file = new File(filePath);
        if (!file.exists()) {
            return "";
        }
        try (InputStreamReader reader = new InputStreamReader((InputStream)new BufferedInputStream(Files.newInputStream(file.toPath(), new OpenOption[0])), StandardCharsets.UTF_8);
             BufferedReader bufferedReader = new BufferedReader(reader);){
            String line = bufferedReader.readLine();
            while (line != null) {
                jsonContentBuilder.append(line);
                line = bufferedReader.readLine();
            }
        }
        catch (IOException e) {
            LOG.info(String.format(Locale.ROOT, "readJsonFile:%s", e.getMessage()));
            return "";
        }
        return jsonContentBuilder.toString();
    }

    public static boolean reGenerateSignInfo(String bundleName, String storeFile, String certPath, String profilePath) throws SignException {
        if (SignConfigFuncUtil.isFileExists(bundleName, storeFile, certPath, profilePath)) {
            return SignConfigFuncUtil.getSameKey(bundleName, storeFile, certPath, profilePath);
        }
        String profileContent = SignConfigFuncUtil.readFile(profilePath);
        String certificateContent = SignConfigFuncUtil.getCertificateFile(certPath);
        if (!(profileContent.contains(RELEASE_PROFILE) && profileContent.contains(bundleName) && profileContent.contains(JSON.toJSONString((Object)certificateContent)))) {
            return SignConfigFuncUtil.getSameKey(bundleName, storeFile, certPath, profilePath);
        }
        if (!SignConfigFuncUtil.checkCurrentSign(bundleName, storeFile, certPath, profilePath, certificateContent) && StringUtils.isEmpty((CharSequence)SignConfigFuncUtil.verifyDebugProfileFile(profilePath))) {
            return false;
        }
        boolean isConsistent = DebugSignConfigFuncUtil.executeCerFingerprint(storeFile, SignConfigFuncUtil.getKey(storeFile), "debugKey");
        if (!isConsistent && StringUtils.isEmpty((CharSequence)SignConfigFuncUtil.checkCertificateInValidityPeriod(storeFile, certificateContent, SignConfigFuncUtil.getKey(storeFile))) && StringUtils.isEmpty((CharSequence)SignConfigFuncUtil.verifyDebugProfileFile(profilePath))) {
            LOG.info("The current signature already exists and does not need to be regenerated.");
            SignConfigManager.getInstance().getRepeatKey().put(storeFile, SignConfigFuncUtil.getKey(storeFile));
            return false;
        }
        return SignConfigFuncUtil.getSameKey(bundleName, storeFile, certPath, profilePath);
    }

    private static boolean checkCurrentSign(String bundleName, String storeFile, String certPath, String profilePath, String certificateContent) {
        HvigorProjectModelV2<?> model = SignConfigManager.getInstance().getProjectModel();
        if (model == null || model.getSigningConfigList() == null) {
            return true;
        }
        for (OhosSigningConfig signingConfig : model.getSigningConfigList()) {
            if (signingConfig.getMaterial() == null || signingConfig.getName() == null || !bundleName.equals(signingConfig.getBundleName()) || SignConfigFuncUtil.checkExitSign(signingConfig, storeFile, certPath, profilePath, certificateContent)) continue;
            return false;
        }
        return true;
    }

    private static boolean isFileExists(String bundleName, String storeFile, String cerFile, String profileFile) {
        String repeatBundleName;
        if (!(new File(storeFile).exists() && new File(cerFile).exists() && new File(profileFile).exists() || !StringUtils.isNotEmpty((CharSequence)(repeatBundleName = SignConfigManager.getInstance().getRepeatBundleName())) || !repeatBundleName.equals(bundleName))) {
            try {
                LOG.info("Start waiting");
                TimeUnit.SECONDS.sleep(6L);
            }
            catch (InterruptedException e) {
                LOG.info("Pausing failed.");
            }
            return !new File(storeFile).exists() || !new File(cerFile).exists() || !new File(profileFile).exists();
        }
        return true;
    }

    private static boolean checkExitSign(OhosSigningConfig signingConfig, String storeFile, String certPath, String profilePath, String certificateContent) {
        boolean isConsistent;
        OhosMaterial material = signingConfig.getMaterial();
        if (storeFile.equals(material.getStoreFile()) && certPath.equals(material.getCertpath()) && profilePath.equals(material.getProfile()) && "debugKey".equals(signingConfig.getMaterial().getKeyAlias()) && !(isConsistent = DebugSignConfigFuncUtil.checkCerFingerprint(storeFile, signingConfig.getMaterial().getStorePassword(), signingConfig.getMaterial().getKeyPassword(), "debugKey"))) {
            SignConfigManager.getInstance().getRepeatKey().put(material.getStoreFile(), SignConfigFuncUtil.getDecryptStorePassword(storeFile, signingConfig.getMaterial().getStorePassword()));
            if (StringUtils.isEmpty((CharSequence)SignConfigFuncUtil.checkCertificateInValidityPeriod(storeFile, certificateContent, SignConfigManager.getInstance().getRepeatKey().get(material.getStoreFile())))) {
                LOG.info("The signature already exists and does not need to be regenerated.");
                return false;
            }
        }
        return true;
    }

    private static String checkCertificateInValidityPeriod(String storeFile, String cerFileContent, String key) {
        Matcher matcher = CERTIFICATE_PATTERN.matcher(cerFileContent);
        ArrayList<X509Certificate> x509CertificateChain = new ArrayList<X509Certificate>();
        while (matcher.find()) {
            X509Certificate certificate = null;
            try {
                certificate = SignConfigFuncUtil.decodeBase64ToX509Certificate(matcher.group());
                certificate.checkValidity();
            }
            catch (IOException | CertificateException e) {
                LOG.info(String.format(Locale.ENGLISH, "checkCertificateInValidityPeriod: %s", e.getMessage()));
                return ProjectMgmtBundle.message("auto.sign.certificate.invalidation", new Object[0]);
            }
            x509CertificateChain.add(certificate);
        }
        PublicKey pubKey = null;
        try (FileInputStream keyStoreStream = new FileInputStream(storeFile);){
            KeyStore keyStore = KeyStore.getInstance("JKS");
            keyStore.load(keyStoreStream, key.toCharArray());
            pubKey = keyStore.getCertificate("debugKey").getPublicKey();
        }
        catch (IOException | KeyStoreException | NoSuchAlgorithmException | CertificateException ioException) {
            LOG.info(String.format(Locale.ENGLISH, "KeyStoreException: %s", ioException.getMessage()));
            return ProjectMgmtBundle.message("auto.sign.certificate.inconsistent", new Object[0]);
        }
        if (pubKey == null) {
            LOG.info("pubKey is null");
            return ProjectMgmtBundle.message("auto.sign.certificate.inconsistent", new Object[0]);
        }
        PublicKey finalPubKey = pubKey;
        X509Certificate certificate = null;
        try {
            certificate = x509CertificateChain.stream().filter(cer -> cer.getPublicKey().equals(finalPubKey)).findFirst().orElseThrow(() -> new IOException());
        }
        catch (IOException exception) {
            LOG.info("Failed to compare certificates.");
            return ProjectMgmtBundle.message("auto.sign.certificate.inconsistent", new Object[0]);
        }
        if (certificate == null) {
            LOG.info("certificate is null");
            return ProjectMgmtBundle.message("auto.sign.certificate.inconsistent", new Object[0]);
        }
        LOG.info("check certificate String invalid success");
        return "";
    }

    public static X509Certificate decodeBase64ToX509Certificate(String encodeString) throws IOException, CertificateException {
        String header = "-----BEGIN CERTIFICATE-----";
        try {
            CertificateFactory cf = CertificateFactory.getInstance("X.509");
            byte[] certificateDatas = encodeString.startsWith(header) ? encodeString.getBytes(StandardCharsets.UTF_8) : Base64.getUrlDecoder().decode(encodeString);
            Certificate certificate = cf.generateCertificate(new ByteArrayInputStream(certificateDatas));
            if (certificate instanceof X509Certificate) {
                return (X509Certificate)certificate;
            }
            throw new IOException("certificate String invalid, can not transform to X509Certificate object");
        }
        catch (CertificateException e) {
            LOG.info(String.format(Locale.ENGLISH, "certificate String invalid, can not transform to X509Certificate object: %s", e.getMessage()));
            throw new CertificateException("certificate String invalid, can not transform to X509Certificate object");
        }
    }

    public static String getKey(String storePath) {
        if (StringUtils.isNotEmpty((CharSequence)SignConfigManager.getInstance().getRepeatKey().get(storePath))) {
            return SignConfigManager.getInstance().getRepeatKey().get(storePath);
        }
        return ConfigConstant.KRY_STORE;
    }

    public static String verifyDebugProfileFile(String profilePath) throws SignException {
        if (!AutoSignPathUtil.validateFilePath(profilePath)) {
            return ProjectMgmtBundle.message("auto.sign.parse.profile.failed", new Object[0]);
        }
        String[] command = new String[]{AutoSignPathUtil.getJavaToolPath()};
        String[] params = OhosSignatureMgmtBundle.message("generate.verify.profile", new Object[0]).split(WHITE_SPACE);
        ArrayList<String> paramsList = new ArrayList<String>(Arrays.asList(params));
        paramsList.add(profilePath);
        String[] commandList = paramsList.toArray(new String[paramsList.size()]);
        ArrayList<String> dataList = new ArrayList<String>(Arrays.asList(command));
        dataList.addAll(paramsList);
        ProcessBuilder processBuilder = new ProcessBuilder(dataList);
        processBuilder.directory(new File(AutoSignPathUtil.getSignTemplatePath()));
        LOG.info("AutoSign_verifyDebugProfileFile");
        List<String> result = SignConfigFuncUtil.executeCommand(commandList, processBuilder);
        if (!result.isEmpty() && result.toString().toLowerCase(Locale.ENGLISH).contains(ERROR_MESSAGE.toLowerCase(Locale.ENGLISH)) || result.toString().toLowerCase(Locale.ENGLISH).contains(EXCEPTION_MESSAGE.toLowerCase(Locale.ENGLISH))) {
            LOG.info(String.format(Locale.ENGLISH, "AutoSign_verifyDebugProfileFile:Failed to parse the profile file,: %s", JSON.toJSONString(result)));
            return ProjectMgmtBundle.message("auto.sign.parse.profile.failed", new Object[0]);
        }
        return "";
    }

    private static boolean getSameKey(String bundleName, String storeFile, String certPath, String profilePath) {
        HvigorProjectModelV2<?> projectModel = SignConfigManager.getInstance().getProjectModel();
        if (projectModel == null || projectModel.getSigningConfigList() == null) {
            LOG.info("load project structure error, cause:projectModel is null");
            return true;
        }
        for (OhosSigningConfig config : projectModel.getSigningConfigList()) {
            String storePassword;
            OhosMaterial material;
            if (config.getMaterial() == null || config.getName() == null || !bundleName.equals(config.getBundleName()) || !storeFile.equals((material = config.getMaterial()).getStoreFile()) || !certPath.equals(material.getCertpath()) || !profilePath.equals(material.getProfile()) || !"debugKey".equals(config.getMaterial().getKeyAlias()) || !StringUtils.isNotEmpty((CharSequence)(storePassword = SignConfigFuncUtil.getDecryptStorePassword(storeFile, config.getMaterial().getStorePassword())))) continue;
            SignConfigManager.getInstance().getRepeatKey().put(storeFile, storePassword);
            return true;
        }
        return true;
    }
}

