/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.common.security.encrypt.CryptoKit
 *  com.huawei.deveco.common.security.encrypt.CryptoKitFactory
 *  com.huawei.deveco.common.security.encrypt.KeyManager
 *  com.huawei.deveco.common.security.exception.CryptoException
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.ParseProfileFileException
 *  com.huawei.deveco.projectmgmt.ohos.signature.model.ProfileInfo
 *  com.huawei.deveco.projectmgmt.ohos.signature.model.ProfileInfo$Capability
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.ParseProfileUtil
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Pair
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.common.security.encrypt.CryptoKit;
import com.huawei.deveco.common.security.encrypt.CryptoKitFactory;
import com.huawei.deveco.common.security.encrypt.KeyManager;
import com.huawei.deveco.common.security.exception.CryptoException;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.resignature.CloudManagedSignService;
import com.huawei.deveco.projectmgmt.hos.resignature.CommandResult;
import com.huawei.deveco.projectmgmt.hos.resignature.LocalSignConfig;
import com.huawei.deveco.projectmgmt.hos.resignature.PackageContent;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignFileNameUtil;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignStatus;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignStatusManager;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignTaskContext;
import com.huawei.deveco.projectmgmt.hos.resignature.Result;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.AutoGenerateKeyCSRUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.hos.utils.HosCommonConstant;
import com.huawei.deveco.projectmgmt.hos.utils.PathSecurityUtil;
import com.huawei.deveco.projectmgmt.hos.utils.UploadAppSymbolService;
import com.huawei.deveco.projectmgmt.hos.utils.UploadProductJsonUtil;
import com.huawei.deveco.projectmgmt.hos.utils.UploadProductService;
import com.huawei.deveco.projectmgmt.hos.utils.UploadProductUtil;
import com.huawei.deveco.projectmgmt.hos.utils.model.UploadApp;
import com.huawei.deveco.projectmgmt.hos.utils.model.UploadProductTraceData;
import com.huawei.deveco.projectmgmt.hos.utils.model.UploadSymbol;
import com.huawei.deveco.projectmgmt.ohos.signature.common.ParseProfileFileException;
import com.huawei.deveco.projectmgmt.ohos.signature.model.ProfileInfo;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.ParseProfileUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Pair;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.CancellationException;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.stream.Collectors;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;

public class ReSignService {
    private static final Logger LOGGER = Logger.getInstance(ReSignService.class);
    private static final int MAX_PARSE_RETRY = 30;
    private static final int SUCCESS_STATUS_APPROVED = 0;
    private static final int SUCCESS_STATUS_NEED_CHECK = 2;
    private static final UploadProductUtil UPLOAD_PRODUCT_UTIL = new UploadProductUtil();
    private static final KeyManager KEY_MANAGER = new KeyManager();
    private static final CryptoKit CRYPTO_KIT = CryptoKitFactory.getInstance((String)"AES-GCM-128");
    private static final String RE_SIGN_HASH_DIR = ReSignService.hashDirectoryName("re-sign");
    private static final String RE_SIGN_ENCRYPTED_DATA_ENV = "DEVECO_RE_SIGN_ENCRYPTED_DATA";
    private static final String RE_SIGN_MATERIAL_DIR_ENV = "DEVECO_RE_SIGN_MATERIAL_DIR";

    private ReSignService() {
    }

    public static ReSignService getInstance() {
        return Holder.INSTANCE;
    }

    public Result<ReSignAndUploadResult> reSignAndUpload(ReSignAndUploadParams params, UploadProductTraceData traceData) throws IOException, InterruptedException {
        this.checkReSignParams(params);
        File appFile = new File(params.getAppPath());
        if (!appFile.exists()) {
            throw new IllegalArgumentException("appPath file does not exist: " + params.getAppPath());
        }
        LOGGER.info("Start re-sign and upload");
        String reSignedAppPath = this.reSign(params.getAppPath(), params.getOriginalAppPathForNaming(), params.getAppId(), params.getTeamId(), params.getBundleName());
        LOGGER.info("Re-sign completed");
        UploadParams uploadParams = new UploadParams(reSignedAppPath, params.getAppId(), params.getTeamId(), params.getBundleName(), params.getBusinessTag(), params.getProject());
        Result<UploadProductUtil.TestResult> uploadResult = this.upload(uploadParams);
        if (!uploadResult.isSuccess()) {
            LOGGER.warn("Upload failed: " + uploadResult.getErrorMessage());
            int state = uploadResult.getFailedState();
            if (state == 0) {
                state = 2;
            }
            return Result.failure(uploadResult.getErrorMessage(), state);
        }
        traceData.setUploadApp(new UploadApp());
        if (uploadResult.getIfUploadSymbol()) {
            traceData.setUploadSymbol(new UploadSymbol());
        }
        LOGGER.info("Upload succeeded");
        ReSignAndUploadResult result2 = new ReSignAndUploadResult(reSignedAppPath, uploadResult.getData());
        return Result.success(result2);
    }

    private void checkReSignParams(ReSignAndUploadParams params) {
        if (params == null) {
            throw new IllegalArgumentException("params cannot be null");
        }
        if (params.getAppPath() == null || params.getAppPath().isEmpty()) {
            throw new IllegalArgumentException("appPath cannot be empty");
        }
        if (!PathSecurityUtil.isPathSafe(params.getAppPath())) {
            throw new IllegalArgumentException("appPath contains invalid path traversal");
        }
        if (params.getAppId() == null || params.getAppId().isEmpty()) {
            throw new IllegalArgumentException("appId cannot be empty");
        }
        if (params.getTeamId() == null || params.getTeamId().isEmpty()) {
            throw new IllegalArgumentException("teamId cannot be empty");
        }
        if (params.getBundleName() == null || params.getBundleName().isEmpty()) {
            throw new IllegalArgumentException("bundleName cannot be empty");
        }
        if (params.getProject() == null) {
            throw new IllegalArgumentException("project cannot be null");
        }
    }

    public String reSignLocal(LocalSignConfig config) throws IOException, InterruptedException {
        if (config == null) {
            throw new IllegalArgumentException("config cannot be null");
        }
        config.validate();
        Optional<String> toolPath = CommonUtil.findHapSignTool();
        if (toolPath.isEmpty()) {
            throw new IllegalStateException("Cannot find hap-sign-tool.jar");
        }
        String outputPath = this.prepareOutputPath(config.getOriginalFileForNaming());
        LOGGER.info("Execute local re-sign command with tool");
        List<String> command = this.buildLocalSignCommand(toolPath.get(), config, outputPath);
        ProcessBuilder processBuilder = new ProcessBuilder(command);
        CommandResult result2 = this.runCommand(processBuilder);
        if (!result2.isSuccess()) {
            this.cleanupOutputFile(outputPath);
            throw new IllegalStateException(result2.getError());
        }
        LOGGER.info("Local sign succeeded");
        return outputPath;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public Result<String> updateVersionAndReSignLocal(boolean shouldUpdateBuildVersion, Project project, String selectedPackagePath, UploadProductUtil.PackInfo packInfo, LocalSignConfig config) {
        Path tempFileToClean = null;
        try {
            Path updatedFile;
            if (shouldUpdateBuildVersion && (updatedFile = UPLOAD_PRODUCT_UTIL.updateBuildVersion(project, selectedPackagePath, packInfo)) != null) {
                config.setInFile(updatedFile.toFile().getCanonicalPath());
                config.setOriginalFileForNaming(selectedPackagePath);
                tempFileToClean = updatedFile;
            }
            String outputPath = this.reSignLocal(config);
            Result<String> result2 = Result.success(outputPath);
            return result2;
        }
        catch (IOException | IllegalArgumentException | IllegalStateException | InterruptedException e) {
            String errorMsg = "Local sign failed:\n" + e.getMessage();
            LOGGER.warn(errorMsg);
            Result<String> result3 = Result.failure(errorMsg);
            return result3;
        }
        finally {
            if (tempFileToClean != null) {
                try {
                    Files.deleteIfExists(tempFileToClean);
                }
                catch (IOException e) {
                    LOGGER.warn("failed to delete temp file", (Throwable)e);
                }
            }
        }
    }

    public String reSign(String appPath, String originalAppPathForNaming, String appId, String teamId, String bundleName) throws IOException, InterruptedException {
        String string;
        String profilePath = null;
        String certPath = null;
        String outputPath = null;
        String materialDir = null;
        try {
            this.checkCancellation();
            Pair<String, String> profileAndCert = CloudManagedSignService.getInstance().getProfileAndCert(appId, bundleName, teamId);
            profilePath = (String)profileAndCert.getFirst();
            certPath = (String)profileAndCert.getSecond();
            Optional<String> toolPath = CommonUtil.findHapSignTool();
            if (!toolPath.isPresent()) {
                throw new IllegalStateException("Cannot find hap-sign-tool.jar");
            }
            Optional<String> pluginPath = this.getPluginPath();
            if (!pluginPath.isPresent()) {
                throw new IllegalStateException("Cannot find RemoteSignerPlugin plugin path");
            }
            outputPath = this.prepareOutputPath(originalAppPathForNaming);
            LOGGER.info("Execute re-sign command with tool");
            this.checkCancellation();
            materialDir = this.generateMaterialDir();
            ReSignCommandParams commandParams = new ReSignCommandParams(toolPath.get(), pluginPath.get(), profilePath, certPath, appPath, outputPath);
            List<String> command = this.buildReSignCommand(commandParams);
            ProcessBuilder processBuilder = new ProcessBuilder(command);
            processBuilder.environment().putAll(this.getEnvVarMap(appId, teamId, materialDir));
            CommandResult result2 = this.runCommand(processBuilder);
            if (!result2.isSuccess()) {
                throw new IllegalStateException("ReSign failed: " + result2.getError());
            }
            LOGGER.info("ReSign succeeded");
            string = outputPath;
        }
        catch (IOException | InterruptedException | RuntimeException e) {
            try {
                LOGGER.warn("ReSign failed", (Throwable)e);
                this.cleanupOutputFile(outputPath);
                throw new IllegalStateException("ReSign failed: " + e.getMessage(), e);
            }
            catch (Throwable throwable) {
                this.cleanupTempFiles(profilePath, certPath);
                this.cleanupMaterialDir(materialDir);
                throw throwable;
            }
        }
        this.cleanupTempFiles(profilePath, certPath);
        this.cleanupMaterialDir(materialDir);
        return string;
    }

    private Map<String, String> getEnvVarMap(String appId, String teamId, String materialDir) {
        String encryptedData = this.encryptJson(appId, teamId, materialDir);
        HashMap<String, String> envVars = new HashMap<String, String>();
        envVars.put(RE_SIGN_ENCRYPTED_DATA_ENV, encryptedData);
        envVars.put(RE_SIGN_MATERIAL_DIR_ENV, materialDir);
        return envVars;
    }

    public PackageContent parsePackageContent(String appPath, HvigorProjectModelV2 hvigorProjectModelV2) {
        PackageContent packageContent = new PackageContent();
        if (!PathSecurityUtil.isPathSafe(appPath)) {
            LOGGER.warn("Parse package content failed: app path contains invalid traversal patterns");
            return packageContent;
        }
        this.parseCertificateAndProfile(packageContent, appPath, hvigorProjectModelV2);
        packageContent.setAppName(Paths.get(appPath, new String[0]).getFileName().toString());
        packageContent.setIncludeSymbol(this.isIncludeSymbol(appPath));
        Optional<String> buildVersionOpt = this.extractVersionFromAppWithKey(appPath, "build");
        packageContent.setBuildVersion(buildVersionOpt.orElse(""));
        return packageContent;
    }

    private boolean isIncludeSymbol(String appPath) {
        File appFile = new File(appPath);
        File parentDir = appFile.getParentFile();
        if (parentDir == null) {
            return false;
        }
        File symbolDir = new File(parentDir, "symbol" + File.separator + "release");
        File symbolFile = new File(symbolDir, "app-symbol.zip");
        return symbolFile.exists();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void parseCertificateAndProfile(PackageContent packageContent, String appPath, HvigorProjectModelV2 hvigorProjectModelV2) {
        Optional<String> toolPath = CommonUtil.findHapSignTool();
        if (!toolPath.isPresent()) {
            throw new IllegalStateException("Cannot find hap-sign-tool.jar");
        }
        File tempProfileFile = CommonUtil.createTempProfileFile();
        File tempCertFile = CommonUtil.createTempCertChainFile();
        String profilePath = tempProfileFile.getPath();
        String certPath = tempCertFile.getPath();
        try {
            LOGGER.info(String.format(Locale.ENGLISH, "Execute extract Profile command with tool: %s, app: %s", new File(toolPath.get()).getName(), new File(appPath).getName()));
            ProcessBuilder processBuilder = CommonUtil.buildExtractProfileProcess(toolPath.get(), appPath, profilePath, certPath);
            CommandResult result2 = this.runCommand(processBuilder);
            if (!result2.isSuccess()) {
                throw new IllegalStateException("Extract Profile failed: " + result2.getError());
            }
            if (!tempProfileFile.exists()) {
                throw new IllegalStateException("Extracted Profile file does not exist: " + profilePath);
            }
            if (!tempCertFile.exists()) {
                throw new IllegalStateException("Extracted Profile file does not exist: " + certPath);
            }
            LOGGER.info("Profile extracted successfully.");
            packageContent.setCertValidity(this.getCertValidity(certPath));
            this.loadProfileInfo(packageContent, profilePath, hvigorProjectModelV2);
        }
        catch (IOException | IllegalStateException | InterruptedException e) {
            LOGGER.warn("ParseCertificateAndProfile failed: " + String.valueOf(e));
        }
        finally {
            this.cleanupTempFiles(profilePath, certPath);
        }
    }

    private String getCertValidity(String cerFilePath) {
        String certificateContent = SignConfigFuncUtil.getCertificateFile((String)cerFilePath);
        if (StringUtils.isEmpty((CharSequence)certificateContent)) {
            return "";
        }
        Matcher matcher = HosCommonConstant.CERTIFICATE_PATTERN.matcher(certificateContent);
        if (matcher.find()) {
            try {
                X509Certificate certificate = SignConfigFuncUtil.decodeBase64ToX509Certificate((String)matcher.group());
                SimpleDateFormat simpleDateFormat = new SimpleDateFormat("yyyy/MM/dd");
                String startTime = simpleDateFormat.format(certificate.getNotBefore());
                String endTime = simpleDateFormat.format(certificate.getNotAfter());
                return String.format(Locale.ROOT, "%s - %s", startTime, endTime);
            }
            catch (IOException | CertificateException e) {
                return "";
            }
        }
        return "";
    }

    private void loadProfileInfo(PackageContent packageContent, String profilePath, HvigorProjectModelV2 hvigorProjectModelV2) {
        try {
            ProfileInfo profileInfo = ParseProfileUtil.parseProfileInfo((HvigorProjectModelV2)hvigorProjectModelV2, (String)profilePath);
            packageContent.setBundleName(profileInfo.getBundleNameInfo().getBundleName());
            packageContent.setAclPermissions(profileInfo.getAclsInfo().getP7bAcls());
            packageContent.setCapabilities(profileInfo.getKitsInfo().getP7bKits().stream().map(ProfileInfo.Capability::getName).collect(Collectors.toList()));
            packageContent.setProfileValidity(String.format(Locale.ROOT, "%s - %s", profileInfo.getDateInfo().getCreateDate(), profileInfo.getDateInfo().getExpireDate()));
        }
        catch (ParseProfileFileException exception) {
            LOGGER.warn("Load profile info failed: " + exception.getMessage());
        }
    }

    private String prepareOutputPath(String appPath) {
        boolean created;
        Optional<String> outputPath = this.generateReSignedOutputPath(appPath);
        if (!outputPath.isPresent()) {
            throw new IllegalArgumentException("Invalid app path: " + appPath);
        }
        File outputDir = new File(outputPath.get()).getParentFile();
        if (outputDir != null && !outputDir.exists() && !(created = outputDir.mkdirs())) {
            LOGGER.warn("Failed to create output directory");
            throw new IllegalStateException("Failed to create output directory");
        }
        return outputPath.get();
    }

    String encryptJson(String appId, String teamId, String materialDir) {
        String oauth2Token = this.getOauth2Token();
        String uid = this.getUid();
        String apiUrl = this.getApiUrl();
        String json = String.format(Locale.ENGLISH, "{\"appId\":\"%s\",\"teamId\":\"%s\",\"oauth2Token\":\"%s\",\"uid\":\"%s\",\"apiUrl\":\"%s\"}\n", appId, teamId, oauth2Token, uid, apiUrl);
        try {
            byte[] key = KEY_MANAGER.readOrCreateKey(materialDir);
            return CRYPTO_KIT.encrypt2Hex(key, json);
        }
        catch (CryptoException e) {
            LOGGER.warn("Encrypt json failed", (Throwable)e);
            throw new IllegalStateException("Encrypt json failed: " + e.getMessage(), e);
        }
    }

    String generateMaterialDir() {
        String baseDir = System.getProperty("java.io.tmpdir");
        String uuidDir = UUID.randomUUID().toString();
        return baseDir + File.separator + RE_SIGN_HASH_DIR + File.separator + uuidDir;
    }

    private static String hashDirectoryName(String dirName) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] digest = md.digest(dirName.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : digest) {
                sb.append(String.format(Locale.ENGLISH, "%02x", b));
            }
            return sb.substring(0, 16);
        }
        catch (NoSuchAlgorithmException e) {
            return dirName;
        }
    }

    private List<String> buildReSignCommand(ReSignCommandParams params) {
        ArrayList<String> command = new ArrayList<String>();
        String javaToolPath = AutoGenerateKeyCSRUtil.getJavaToolPath();
        command.add(javaToolPath);
        command.add("-jar");
        command.add(params.getToolPath());
        command.add("sign-app");
        command.add("-mode");
        command.add("remoteSign");
        command.add("-keyAlias");
        command.add("remoteKeyAlias");
        command.add("-profileFile");
        command.add(params.getProfilePath());
        if (params.getCertPath() != null) {
            command.add("-appCertFile");
            command.add(params.getCertPath());
        }
        command.add("-inFile");
        command.add(params.getAppPath());
        command.add("-outFile");
        command.add(params.getOutputPath());
        command.add("-signAlg");
        command.add("SHA256withECDSA");
        command.add("-signerPlugin");
        command.add(params.getPluginPath());
        return command;
    }

    private List<String> buildLocalSignCommand(String toolPath, LocalSignConfig config, String outputPath) {
        ArrayList<String> command = new ArrayList<String>();
        command.add(AutoGenerateKeyCSRUtil.getJavaToolPath());
        command.add("-jar");
        command.add(toolPath);
        command.add("sign-app");
        command.add("-mode");
        command.add("localSign");
        command.add("-keystoreFile");
        command.add(config.getKeystoreFile());
        command.add("-keystorePwd");
        command.add(config.getKeystorePwd());
        command.add("-keyAlias");
        command.add(config.getKeyAlias());
        command.add("-keyPwd");
        command.add(config.getKeyPwd());
        command.add("-signAlg");
        command.add("SHA256withECDSA");
        command.add("-profileFile");
        command.add(config.getProfileFile());
        command.add("-appCertFile");
        command.add(config.getAppCertFile());
        command.add("-inFile");
        command.add(config.getInFile());
        command.add("-outFile");
        command.add(outputPath);
        return command;
    }

    private Optional<String> generateReSignedOutputPath(String appPath) {
        return ReSignFileNameUtil.generateReSignedOutputPath(appPath);
    }

    private void cleanupTempFiles(String profilePath, String certPath) {
        File certFile;
        File profileFile;
        if (profilePath != null && (profileFile = new File(profilePath)).exists() && profileFile.getAbsolutePath().contains(PathManager.getSystemPath())) {
            if (profileFile.delete()) {
                LOGGER.info("Temporary profile file deleted");
            } else {
                LOGGER.warn("Failed to delete temporary profile file");
            }
        }
        if (certPath != null && (certFile = new File(certPath)).exists() && certFile.getAbsolutePath().contains(PathManager.getSystemPath())) {
            if (certFile.delete()) {
                LOGGER.info("Temporary certificate file deleted");
            } else {
                LOGGER.warn("Failed to delete temporary certificate file");
            }
        }
    }

    private void cleanupMaterialDir(String materialDir) {
        File reSignDir;
        if (materialDir == null) {
            return;
        }
        if (materialDir.isEmpty()) {
            return;
        }
        File uuidDir = new File(materialDir);
        if (uuidDir.exists() && uuidDir.isDirectory()) {
            this.deleteDirectory(uuidDir);
        }
        if ((reSignDir = uuidDir.getParentFile()) != null && reSignDir.exists() && reSignDir.isDirectory() && RE_SIGN_HASH_DIR.equals(reSignDir.getName())) {
            this.deleteDirectory(reSignDir);
        }
    }

    private void deleteDirectory(File directory) {
        File[] files;
        if (directory == null || !directory.exists()) {
            return;
        }
        if (directory.isDirectory() && (files = directory.listFiles()) != null) {
            for (File file : files) {
                this.deleteDirectory(file);
            }
        }
        if (!directory.delete()) {
            LOGGER.warn("Failed to delete file or directory: " + directory.getAbsolutePath());
        }
    }

    private void cleanupOutputFile(String outputPath) {
        File outputFile;
        if (outputPath != null && (outputFile = new File(outputPath)).exists() && !outputFile.delete()) {
            LOGGER.warn("Failed to delete re-signed output file");
        }
    }

    private Optional<String> getPluginPath() {
        return this.findPluginJarFromPluginsDir();
    }

    private Optional<String> findPluginJarFromPluginsDir() {
        try {
            String homePath = PathManager.getHomePath();
            String pluginsDir = homePath + File.separator + "plugins" + File.separator + "harmony" + File.separator + "lib";
            File dir = new File(pluginsDir);
            if (!dir.exists() || !dir.isDirectory()) {
                LOGGER.warn("Plugins directory does not exist");
                return Optional.empty();
            }
            File[] files = dir.listFiles();
            if (files == null) {
                LOGGER.warn("Cannot list files in plugins directory");
                return Optional.empty();
            }
            for (File file : files) {
                if (!file.isFile() || !file.getName().endsWith(".jar") || !file.getName().contains("hos-project-mgmt")) continue;
                String canonicalPath = file.getCanonicalPath();
                LOGGER.info("Found plugin jar");
                return Optional.of(canonicalPath);
            }
            LOGGER.warn("Cannot find hos-project-mgmt jar in plugins directory");
            return Optional.empty();
        }
        catch (IOException e) {
            LOGGER.warn("Find plugin jar from plugins directory failed", (Throwable)e);
            return Optional.empty();
        }
        catch (SecurityException e) {
            LOGGER.warn("Find plugin jar from plugins directory failed", (Throwable)e);
            return Optional.empty();
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private CommandResult runCommand(ProcessBuilder processBuilder) throws IOException, InterruptedException {
        Process process = null;
        try {
            LOGGER.info("Starting process");
            process = processBuilder.start();
            CommandResult commandResult = this.executeProcess(process);
            this.cleanupProcess(process);
            return commandResult;
        }
        catch (Throwable throwable) {
            this.cleanupProcess(process);
            throw throwable;
        }
    }

    private CommandResult executeProcess(Process process) throws InterruptedException, IOException {
        String output = this.readResult(process.getInputStream());
        String error = this.readResult(process.getErrorStream());
        int exitCode = process.waitFor();
        LOGGER.info(String.format(Locale.ENGLISH, "Process exited with code: %d", exitCode));
        if (exitCode != 0) {
            LOGGER.warn("Command failed with exit code: " + exitCode + ", error: " + error);
        }
        return new CommandResult(exitCode, output, error);
    }

    private void cleanupProcess(Process process) {
        if (process != null) {
            this.closeProcessStreams(process);
            process.destroy();
            this.waitForProcessTermination(process);
        }
    }

    private void closeProcessStreams(Process process) {
        try {
            process.getInputStream().close();
            process.getErrorStream().close();
            process.getOutputStream().close();
        }
        catch (IOException e) {
            LOGGER.warn("Failed to close process streams", (Throwable)e);
        }
    }

    private void waitForProcessTermination(Process process) {
        try {
            if (!process.waitFor(5L, TimeUnit.SECONDS)) {
                process.destroyForcibly();
            }
        }
        catch (InterruptedException ignored) {
            LOGGER.warn("waitForProcessTermination interrupted");
            process.destroyForcibly();
        }
    }

    private String readResult(InputStream inputStream2) throws IOException {
        StringBuilder result2 = new StringBuilder();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(inputStream2, StandardCharsets.UTF_8));){
            String line;
            while ((line = reader.readLine()) != null) {
                result2.append(line).append("\n");
            }
        }
        return result2.toString();
    }

    public Result<UploadProductUtil.TestResult> upload(UploadParams params) {
        return this.uploadAppAndSymbol(params, true);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public Result<UploadProductUtil.TestResult> uploadAppAndSymbol(UploadParams params, boolean ifUploadSymbol) {
        Result<UploadProductUtil.TestResult> result2;
        if (params == null) {
            LOGGER.warn("Params cannot be null");
            return Result.failure("Params cannot be null", 2);
        }
        if (params.getProject() == null) {
            LOGGER.warn("Project cannot be null");
            return Result.failure("Project cannot be null", 2);
        }
        if (params.getBundleName() == null || params.getBundleName().isEmpty()) {
            LOGGER.warn("BundleName cannot be empty");
            return Result.failure("BundleName cannot be empty", 2);
        }
        LOGGER.info("Start uploading re-signed app package");
        this.updateUploadStatus();
        File appFile = new File(params.getAppPath());
        if (!appFile.exists()) {
            return Result.failure("App package file does not exist: " + params.getAppPath(), 2);
        }
        UploadProductJsonUtil.writeUploadRecord(params.getAppPath());
        String profilePath = null;
        try {
            String appFileName = appFile.getName();
            String userId = LoginAccount.getInstance().getUserId();
            String objectId = this.uploadAppPackage(appFile, params.getAppId(), params.getTeamId(), userId);
            String pkgId = this.addPackageToAGC(appFileName, objectId, params.getAppId(), params.getTeamId(), params.getBusinessTag());
            Result<UploadProductService.PackageState> packageStateResult = this.waitAppParsing(params.getTeamId(), params.getAppId(), pkgId);
            if (!packageStateResult.isSuccess()) {
                LOGGER.warn("Package parsing failed: " + packageStateResult.getErrorMessage());
                Result<UploadProductUtil.TestResult> result3 = Result.failure(packageStateResult.getErrorMessage(), 2);
                return result3;
            }
            PackageStateContext context = new PackageStateContext(params.getAppPath(), params.getAppId(), params.getTeamId(), params.getBundleName(), objectId, packageStateResult.getData(), params.getProject());
            if (!ifUploadSymbol) {
                Result<UploadProductUtil.TestResult> result4 = this.handlePackageStateWithoutSymbol(context);
                return result4;
            }
            Result<UploadProductUtil.TestResult> result5 = this.handlePackageState(context);
            return result5;
        }
        catch (IllegalStateException e) {
            LOGGER.warn("Upload re-signed app package failed", (Throwable)e);
            result2 = Result.failure("Upload failed: " + e.getMessage(), 2);
            return result2;
        }
        catch (RuntimeException e) {
            LOGGER.warn("Upload re-signed app package failed", (Throwable)e);
            result2 = Result.failure("Upload failed: " + e.getMessage(), 2);
            return result2;
        }
        finally {
            this.cleanupTempFiles(profilePath, null);
        }
    }

    private void updateUploadStatus() {
        String taskId = ReSignTaskContext.getTaskId();
        if (taskId != null) {
            ReSignStatusManager.getInstance().updateStatus(taskId, ReSignStatus.UPLOADING_PACKAGE);
        }
    }

    private Result<UploadProductUtil.TestResult> handlePackageStateWithoutSymbol(PackageStateContext context) {
        if (context.packageState.getSuccessStatus() == 0) {
            LOGGER.info("Package parsing succeeded, pass directly");
            return Result.success(new UploadProductUtil.TestResult("approved", new ArrayList<UploadProductUtil.TestResultItem>()));
        }
        if (context.packageState.getSuccessStatus() != 2) {
            LOGGER.warn("Package parsing failed, successStatus: " + context.packageState.getSuccessStatus());
            return Result.failure("Package validation failed", 2);
        }
        UploadProductUtil.TestResult testResult = this.getCheckDetails(context.teamId, context.appId, context.objectId);
        LOGGER.info(String.format(Locale.ENGLISH, "Upload succeeded, test result: %s", testResult.getResult()));
        return Result.success(testResult);
    }

    private Result<UploadProductUtil.TestResult> handlePackageState(PackageStateContext context) {
        if (context.packageState.getSuccessStatus() == 0) {
            LOGGER.info("Package parsing succeeded, pass directly");
            Result<Boolean> symbolUploadResult = this.uploadSymbolAfterParsing(context.appPath, context.appId, context.teamId, context.bundleName, context.project);
            if (!symbolUploadResult.isSuccess()) {
                LOGGER.warn("Symbol upload failed: " + symbolUploadResult.getErrorMessage());
                return Result.failure(symbolUploadResult.getErrorMessage(), 3);
            }
            return Result.success(new UploadProductUtil.TestResult("approved", new ArrayList<UploadProductUtil.TestResultItem>()), symbolUploadResult.getData());
        }
        if (context.packageState.getSuccessStatus() != 2) {
            LOGGER.warn("Package parsing failed, successStatus: " + context.packageState.getSuccessStatus());
            return Result.failure("Package validation failed", 2);
        }
        UploadProductUtil.TestResult testResult = this.getCheckDetails(context.teamId, context.appId, context.objectId);
        Result<Boolean> symbolUploadResult = this.uploadSymbolAfterParsing(context.appPath, context.appId, context.teamId, context.bundleName, context.project);
        if (!symbolUploadResult.isSuccess()) {
            LOGGER.warn("Symbol upload failed: " + symbolUploadResult.getErrorMessage());
            return Result.failure(symbolUploadResult.getErrorMessage(), 3);
        }
        LOGGER.info(String.format(Locale.ENGLISH, "Upload succeeded, test result: %s", testResult.getResult()));
        return Result.success(testResult, symbolUploadResult.getData());
    }

    private String uploadAppPackage(File appFile, String appId, String teamId, String userId) {
        String appPath = appFile.getPath();
        Pair<String, String> uploadResult = UploadProductUtil.uploadAppByPath(appPath, appId, teamId, userId);
        if (uploadResult.first != null) {
            LOGGER.warn("Upload app package failed: " + (String)uploadResult.first);
            throw new IllegalStateException((String)uploadResult.first);
        }
        String objectId = (String)uploadResult.second;
        LOGGER.info("App package uploaded successfully");
        return objectId;
    }

    private String addPackageToAGC(String appFileName, String objectId, String appId, String teamId, int businessTag) {
        LOGGER.info("Add package to AGC");
        Pair<String, UploadProductService.AddPackageResponse> addPackageResult = UploadProductService.addPackage(businessTag, appFileName, objectId, appId, teamId);
        if (addPackageResult.first != null) {
            LOGGER.warn("Add package failed: " + (String)addPackageResult.first);
            throw new IllegalStateException((String)addPackageResult.first);
        }
        String pkgId = ((UploadProductService.AddPackageResponse)addPackageResult.second).getPkgId();
        LOGGER.info(String.format(Locale.ENGLISH, "Wait for package parsing, pkgId: %s", pkgId));
        return pkgId;
    }

    private UploadProductUtil.TestResult getCheckDetails(String teamId, String appId, String objectId) {
        LOGGER.info("Get check details");
        Pair<String, UploadProductService.CheckDetailsResponse> checkDetailsResult = UploadProductService.getCheckDetails(teamId, appId, objectId);
        if (checkDetailsResult.first != null) {
            LOGGER.warn("Get check details failed: " + (String)checkDetailsResult.first);
            throw new IllegalStateException((String)checkDetailsResult.first);
        }
        UploadProductService.CheckDetailsResponse checkDetails = (UploadProductService.CheckDetailsResponse)checkDetailsResult.second;
        return this.buildCheckResult(checkDetails);
    }

    private Result<UploadProductService.PackageState> waitAppParsing(String teamId, String appId, String pkgId) {
        Result<UploadProductService.PackageState> packageStateResult;
        int retryCount = 0;
        int maxRetryCount = 30;
        do {
            try {
                this.checkCancellation();
            }
            catch (InterruptedException ignored) {
                LOGGER.warn("waitAppParsing interrupted due to cancellation");
                return Result.failure("Task cancelled", 2);
            }
            try {
                Thread.sleep(20000L);
            }
            catch (InterruptedException ignored) {
                LOGGER.warn("waitAppParsing interrupted");
            }
            packageStateResult = this.getPackageStateWithResult(teamId, appId, pkgId);
            if (!packageStateResult.isSuccess()) {
                return packageStateResult;
            }
            if (++retryCount < 30) continue;
            LOGGER.warn(String.format(Locale.ENGLISH, "Package parsing timeout after %d retries, pkgId: %s", 30, pkgId));
            return Result.failure("Package parsing timeout: maximum retry count exceeded", 2);
        } while (packageStateResult.getData().getSuccessStatus() == 1);
        return packageStateResult;
    }

    private Result<UploadProductService.PackageState> getPackageStateWithResult(String teamId, String appId, String pkgId) {
        Pair<String, UploadProductService.PackageState> result2 = UploadProductService.getPackageState(teamId, appId, pkgId);
        if (result2.first != null) {
            return Result.failure((String)result2.first, 2);
        }
        return Result.success((UploadProductService.PackageState)result2.second);
    }

    private UploadProductUtil.TestResult buildCheckResult(UploadProductService.CheckDetailsResponse details) {
        ArrayList<UploadProductUtil.TestResultItem> list = new ArrayList<UploadProductUtil.TestResultItem>();
        for (UploadProductService.CheckDetailsItem item : details.getCheckDetails()) {
            UploadProductService.CheckItem checkItem = new UploadProductService.CheckItem();
            checkItem.setId(item.getCheckItemId());
            list.add(new UploadProductUtil.TestResultItem(item.getStatus(), checkItem));
        }
        return new UploadProductUtil.TestResult(details.getResult(), list);
    }

    private String getOauth2Token() {
        String accessToken;
        Map httpHeaders = HttpHeader.getInstance().getHeaders();
        String string = accessToken = httpHeaders != null ? (String)httpHeaders.get("accessToken") : null;
        if (accessToken == null || accessToken.isEmpty()) {
            throw new IllegalStateException("OAuth2 token is null or empty");
        }
        return accessToken;
    }

    private String getUid() {
        String userId = LoginAccount.getInstance().getUserId();
        if (userId == null || userId.isEmpty()) {
            throw new IllegalStateException("User ID is null or empty");
        }
        return userId;
    }

    private String getApiUrl() {
        String url = CommonUtil.getCloudRequestUrl("cloud.managed.sign");
        if (url == null || url.isEmpty()) {
            throw new IllegalStateException("API URL is null or empty");
        }
        return url;
    }

    private Optional<String> findSymbolPath(String appPath) {
        File appFile = new File(appPath);
        File parentDir = appFile.getParentFile();
        if (parentDir == null) {
            return Optional.empty();
        }
        File symbolDir = new File(parentDir, "symbol" + File.separator + "release");
        File symbolFile = new File(symbolDir, "app-symbol.zip");
        if (symbolFile.exists()) {
            try {
                return Optional.of(symbolFile.getCanonicalPath());
            }
            catch (IOException e) {
                LOGGER.warn("Get symbol file canonical path failed", (Throwable)e);
                return Optional.empty();
            }
        }
        return Optional.empty();
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private Optional<String> extractVersionFromAppWithKey(String appPath, String key) {
        try (ZipInputStream zis = new ZipInputStream(new FileInputStream(appPath));){
            ZipEntry entry;
            while ((entry = zis.getNextEntry()) != null) {
                Optional<String> version = this.getVersionWithKey(entry, zis, key);
                if (version.isPresent()) {
                    Optional<String> optional = version;
                    return optional;
                }
                zis.closeEntry();
            }
            return Optional.empty();
        }
        catch (IOException e) {
            LOGGER.warn("Failed to extract version name from app", (Throwable)e);
        }
        return Optional.empty();
    }

    private Optional<String> getVersionWithKey(ZipEntry entry, ZipInputStream zis, String key) throws IOException {
        if (entry.getName().equals("pack.info")) {
            String content = new String(zis.readAllBytes(), StandardCharsets.UTF_8);
            JSONObject root = JSON.parseObject((String)content);
            if (root == null) {
                LOGGER.warn("Failed to parse pack.info: invalid JSON");
                return Optional.empty();
            }
            JSONObject summary = root.getJSONObject("summary");
            if (summary == null) {
                LOGGER.warn("Failed to parse pack.info: summary not found");
                return Optional.empty();
            }
            JSONObject app = summary.getJSONObject("app");
            if (app == null) {
                LOGGER.warn("Failed to parse pack.info: app not found");
                return Optional.empty();
            }
            JSONObject version = app.getJSONObject("version");
            if (version == null) {
                LOGGER.warn("Failed to parse pack.info: version not found");
                return Optional.empty();
            }
            String versionName = version.getString(key);
            if (versionName == null || versionName.isEmpty()) {
                LOGGER.warn("Failed to parse pack.info: version name not found");
                return Optional.empty();
            }
            return Optional.of(versionName);
        }
        return Optional.empty();
    }

    private Result<Boolean> uploadSymbolAfterParsing(String appPath, String appId, String teamId, String bundleName, Project project) {
        Optional<String> symbolPathOpt = this.findSymbolPath(appPath);
        if (!symbolPathOpt.isPresent()) {
            LOGGER.info("Symbol file not found, skip symbol upload");
            return Result.success(false);
        }
        String symbolPath = symbolPathOpt.get();
        LOGGER.info("Start uploading symbol file");
        PrepareSymbolUploadInfoParams prepareParams = new PrepareSymbolUploadInfoParams(appPath, symbolPath, appId, teamId, bundleName, project);
        Optional<SymbolUploadInfo> uploadInfoOpt = this.prepareSymbolUploadInfo(prepareParams);
        if (!uploadInfoOpt.isPresent()) {
            return Result.failure("Prepare symbol upload info failed", 3);
        }
        return this.executeSymbolUpload(uploadInfoOpt.get());
    }

    private Optional<SymbolUploadInfo> prepareSymbolUploadInfo(PrepareSymbolUploadInfoParams params) {
        if (params == null) {
            LOGGER.warn("Params cannot be null");
            return Optional.empty();
        }
        if (params.getBundleName() == null || params.getBundleName().isEmpty()) {
            LOGGER.warn("BundleName cannot be empty");
            return Optional.empty();
        }
        Optional<String> versionNameOpt = this.extractVersionFromAppWithKey(params.getAppPath(), "name");
        if (!versionNameOpt.isPresent()) {
            LOGGER.warn("Extract version name failed from app");
            return Optional.empty();
        }
        File symbolFile = new File(params.getSymbolPath());
        if (!symbolFile.exists()) {
            LOGGER.warn("Symbol file does not exist");
            return Optional.empty();
        }
        LOGGER.info(String.format(Locale.ENGLISH, "Symbol file info - size: %d bytes", symbolFile.length()));
        UploadAppSymbolService.SymbolUploadParams symbolUploadParams = new UploadAppSymbolService.SymbolUploadParams(symbolFile, params.getProject(), params.getAppId(), params.getTeamId(), params.getBundleName(), versionNameOpt.get());
        return Optional.of(new SymbolUploadInfo(symbolUploadParams, params.getAppId(), params.getTeamId(), params.getBundleName(), versionNameOpt.get(), params.getSymbolPath()));
    }

    private Result<Boolean> executeSymbolUpload(SymbolUploadInfo uploadInfo) {
        try {
            boolean uploadResult = UploadAppSymbolService.uploadAppSymbolWithVersionName(uploadInfo.params);
            if (!uploadResult) {
                LOGGER.warn("Upload symbol failed - server returned non-success code.");
                return Result.failure("Upload symbol failed - server returned non-success code.", 3);
            }
        }
        catch (CancellationException e) {
            String errorMessage = "Upload symbol cancelled: " + e.getMessage();
            LOGGER.warn(errorMessage, (Throwable)e);
            return Result.failure(errorMessage, 3);
        }
        catch (Exception e) {
            String errorMessage = "Upload symbol failed with exception: " + e.getClass().getName() + " - " + e.getMessage();
            LOGGER.warn(errorMessage, (Throwable)e);
            return Result.failure(errorMessage, 3);
        }
        LOGGER.info("Symbol upload succeeded");
        return Result.success(true);
    }

    private void checkCancellation() throws InterruptedException {
        String taskId = ReSignTaskContext.getTaskId();
        if (taskId != null && ReSignStatusManager.getInstance().isTaskCancelled(taskId)) {
            throw new InterruptedException("Task cancelled by user");
        }
    }

    static {
        new File(System.getProperty("java.io.tmpdir") + File.separator + RE_SIGN_HASH_DIR).deleteOnExit();
    }

    private static class Holder {
        private static final ReSignService INSTANCE = new ReSignService();

        private Holder() {
        }

        static {
            Path reSignBaseDir = Paths.get(System.getProperty("java.io.tmpdir"), "re-sign");
            reSignBaseDir.toFile().deleteOnExit();
        }
    }

    public static class ReSignAndUploadParams
    extends BaseParams {
        private final int businessTag;

        public ReSignAndUploadParams(String appPath, String appId, String teamId, String bundleName, int businessTag, Project project) {
            super(appPath, appId, teamId, bundleName, project);
            this.businessTag = businessTag;
        }

        public ReSignAndUploadParams(String appPath, String originalAppPathForNaming, String appId, String teamId, String bundleName, int businessTag, Project project) {
            super(appPath, originalAppPathForNaming, appId, teamId, bundleName, project);
            this.businessTag = businessTag;
        }

        @Generated
        public int getBusinessTag() {
            return this.businessTag;
        }
    }

    public static class UploadParams
    extends BaseParams {
        private final int businessTag;

        public UploadParams(String appPath, String appId, String teamId, String bundleName, int businessTag, Project project) {
            super(appPath, appId, teamId, bundleName, project);
            this.businessTag = businessTag;
        }

        @Generated
        public int getBusinessTag() {
            return this.businessTag;
        }
    }

    public static class ReSignAndUploadResult {
        private final String reSignedAppPath;
        private final UploadProductUtil.TestResult testResult;

        public ReSignAndUploadResult(String reSignedAppPath, UploadProductUtil.TestResult testResult) {
            this.reSignedAppPath = reSignedAppPath;
            this.testResult = testResult;
        }

        @Generated
        public String getReSignedAppPath() {
            return this.reSignedAppPath;
        }

        @Generated
        public UploadProductUtil.TestResult getTestResult() {
            return this.testResult;
        }
    }

    private static class ReSignCommandParams {
        private final String toolPath;
        private final String pluginPath;
        private final String profilePath;
        private final String certPath;
        private final String appPath;
        private final String outputPath;

        public ReSignCommandParams(String toolPath, String pluginPath, String profilePath, String certPath, String appPath, String outputPath) {
            this.toolPath = toolPath;
            this.pluginPath = pluginPath;
            this.profilePath = profilePath;
            this.certPath = certPath;
            this.appPath = appPath;
            this.outputPath = outputPath;
        }

        public String getToolPath() {
            return this.toolPath;
        }

        public String getPluginPath() {
            return this.pluginPath;
        }

        public String getProfilePath() {
            return this.profilePath;
        }

        public String getCertPath() {
            return this.certPath;
        }

        public String getAppPath() {
            return this.appPath;
        }

        public String getOutputPath() {
            return this.outputPath;
        }
    }

    private static class PackageStateContext {
        final String appPath;
        final String appId;
        final String teamId;
        final String bundleName;
        final String objectId;
        final UploadProductService.PackageState packageState;
        final Project project;

        PackageStateContext(String appPath, String appId, String teamId, String bundleName, String objectId, UploadProductService.PackageState packageState, Project project) {
            this.appPath = appPath;
            this.appId = appId;
            this.teamId = teamId;
            this.bundleName = bundleName;
            this.objectId = objectId;
            this.packageState = packageState;
            this.project = project;
        }
    }

    public static class PrepareSymbolUploadInfoParams
    extends BaseParams {
        private final String symbolPath;

        public PrepareSymbolUploadInfoParams(String appPath, String symbolPath, String appId, String teamId, String bundleName, Project project) {
            super(appPath, appId, teamId, bundleName, project);
            this.symbolPath = symbolPath;
        }

        @Generated
        public String getSymbolPath() {
            return this.symbolPath;
        }
    }

    private static class SymbolUploadInfo {
        final UploadAppSymbolService.SymbolUploadParams params;
        final String appId;
        final String teamId;
        final String bundleName;
        final String versionName;
        final String symbolPath;

        SymbolUploadInfo(UploadAppSymbolService.SymbolUploadParams params, String appId, String teamId, String bundleName, String versionName, String symbolPath) {
            this.params = params;
            this.appId = appId;
            this.teamId = teamId;
            this.bundleName = bundleName;
            this.versionName = versionName;
            this.symbolPath = symbolPath;
        }
    }

    public static abstract class BaseParams {
        private final String appPath;
        private final String originalAppPathForNaming;
        private final String appId;
        private final String teamId;
        private final String bundleName;
        private final Project project;

        protected BaseParams(String appPath, String appId, String teamId, String bundleName, Project project) {
            this(appPath, appPath, appId, teamId, bundleName, project);
        }

        protected BaseParams(String appPath, String originalAppPathForNaming, String appId, String teamId, String bundleName, Project project) {
            this.appPath = appPath;
            this.originalAppPathForNaming = originalAppPathForNaming;
            this.appId = appId;
            this.teamId = teamId;
            this.bundleName = bundleName;
            this.project = project;
        }

        @Generated
        public String getAppPath() {
            return this.appPath;
        }

        @Generated
        public String getOriginalAppPathForNaming() {
            return this.originalAppPathForNaming;
        }

        @Generated
        public String getAppId() {
            return this.appId;
        }

        @Generated
        public String getTeamId() {
            return this.teamId;
        }

        @Generated
        public String getBundleName() {
            return this.bundleName;
        }

        @Generated
        public Project getProject() {
            return this.project;
        }
    }
}

