/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.hash.Hasher
 *  com.google.common.hash.Hashing
 *  com.huawei.deveco.common.security.util.PasswordValidator
 *  com.huawei.deveco.common.security.util.SecurityException
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.huawei.deveco.sdkmanager.core.api.PathAndApiVersion
 *  com.huawei.deveco.sdkmanager.core.api.SdkException
 *  com.huawei.deveco.sdkmanager.core.domain.ApiVersion
 *  com.huawei.deveco.sdkmanager.core.domain.Component
 *  com.huawei.deveco.sdkmanager.ohos.idea.api.OhIdeaSdkInfoHandler
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.VfsUtil
 *  com.intellij.openapi.vfs.VirtualFile
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.ohos.signature.utils;

import com.google.common.hash.Hasher;
import com.google.common.hash.Hashing;
import com.huawei.deveco.common.security.util.PasswordValidator;
import com.huawei.deveco.common.security.util.SecurityException;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.common.OhosSignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.huawei.deveco.sdkmanager.core.api.PathAndApiVersion;
import com.huawei.deveco.sdkmanager.core.api.SdkException;
import com.huawei.deveco.sdkmanager.core.domain.ApiVersion;
import com.huawei.deveco.sdkmanager.core.domain.Component;
import com.huawei.deveco.sdkmanager.ohos.idea.api.OhIdeaSdkInfoHandler;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.VfsUtil;
import com.intellij.openapi.vfs.VirtualFile;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.InvalidPathException;
import java.nio.file.Path;
import java.util.Base64;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.regex.Pattern;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;

public final class AutoSignPathUtil {
    private static final Logger LOG = Logger.getInstance(AutoSignPathUtil.class);
    private static final int APP_FILE_SIZE_MAX_DOMESTIC = 2;
    private static final String TOOL_PATH = File.separator + "jbr" + File.separator + "bin" + File.separator;
    private static final String MAC_TOOL_PATH = "/jbr/Contents/Home/bin/";
    private static final String OHOS_UNDERLINE = "_";
    private static final Pattern APPLICATION_BUNDLE_NAME_REGEX = Pattern.compile("^([a-zA-Z](\\w*[a-zA-Z0-9])?)(\\.[0-9a-zA-Z](\\w*[0-9a-zA-Z])?){2,}$");
    private static final Pattern ATOMIC_SERVICE_BUNDLE_NAME_REGEX = Pattern.compile("^com\\.atomicservice\\.[0-9]+$");
    private static final String CONFIG_NAME_REGEX = "^[a-zA-Z0-9]*$";
    private static final String PROJECT_BASE_NAME_REGEX = "^[a-zA-Z]\\w{0,199}$";
    private static final String DEVICE_ID_REGEX = "^[a-zA-Z0-9]*$";
    private static final int BUNDLE_NAME_MIN_LENGTH = 7;
    private static final int BUNDLE_NAME_MAX_LENGTH = 128;
    private static final int CONFIG_NAME_MAX_LENGTH = 64;
    private static final String OHOS_CONFIG_PATH = File.separator + ".ohos" + File.separator + "config" + File.separator + "openharmony" + File.separator;

    private AutoSignPathUtil() {
    }

    public static String getReleaseProfilePath(String configName) {
        return AutoSignPathUtil.getSignCanonicalPath(AutoSignPathUtil.getLocalAutoSignRootPath() + configName + OHOS_UNDERLINE + AutoSignPathUtil.getProjectBaseName() + OHOS_UNDERLINE + AutoSignPathUtil.getHashValueOfProjectPath()) + ".p7b";
    }

    public static String getLocalAutoSignRootPath() {
        return AutoSignPathUtil.getUserHome() + OHOS_CONFIG_PATH;
    }

    public static String getKeyStorePath(String configName) {
        return AutoSignPathUtil.getLocalAutoSignRootPath() + configName + OHOS_UNDERLINE + AutoSignPathUtil.getProjectBaseName() + OHOS_UNDERLINE + AutoSignPathUtil.getHashValueOfProjectPath() + ".p12";
    }

    public static String getCsrPath(String configName) {
        return AutoSignPathUtil.getLocalAutoSignRootPath() + configName + OHOS_UNDERLINE + AutoSignPathUtil.getProjectBaseName() + OHOS_UNDERLINE + AutoSignPathUtil.getHashValueOfProjectPath() + ".csr";
    }

    public static String getCertPath(String configName) {
        return AutoSignPathUtil.getLocalAutoSignRootPath() + configName + OHOS_UNDERLINE + AutoSignPathUtil.getProjectBaseName() + OHOS_UNDERLINE + AutoSignPathUtil.getHashValueOfProjectPath() + ".cer";
    }

    private static String getHashValueOfProjectPath() {
        HvigorProjectModelV2<?> projectModel = SignConfigManager.getInstance().getProjectModel();
        if (projectModel == null) {
            return "";
        }
        String projectPath = projectModel.getProjectPath();
        if (StringUtils.isEmpty((CharSequence)projectPath)) {
            return "";
        }
        return AutoSignPathUtil.base64EncodedHashValue(projectPath);
    }

    public static String base64EncodedHashValue(String content) {
        Hasher hasher = Hashing.sha256().newHasher();
        hasher.putBytes(content.getBytes(StandardCharsets.UTF_8));
        byte[] hashBytes = hasher.hash().asBytes();
        return Base64.getUrlEncoder().encodeToString(hashBytes);
    }

    public static void checkPathIsExist() {
        if (!new File(AutoSignPathUtil.getLocalAutoSignRootPath()).exists()) {
            File file = new File(AutoSignPathUtil.getLocalAutoSignRootPath());
            try {
                if (!file.mkdirs() && !file.createNewFile()) {
                    LOG.info("Failed to create the file directory.");
                }
            }
            catch (IOException e) {
                LOG.info(String.format(Locale.ROOT, "Failed to create the file directory:%s", e.getMessage()));
            }
        }
    }

    public static String getUserHome() {
        String userHome = System.getProperty("user.home");
        return AutoSignPathUtil.getSignCanonicalPath(userHome);
    }

    public static String getSignCanonicalPath(String path) {
        try {
            if (!AutoSignPathUtil.validateFilePath(path)) {
                return "";
            }
            return new File(path).getCanonicalPath();
        }
        catch (IOException e) {
            LOG.info(String.format(Locale.ROOT, "Invalid path:%s", e.getMessage()));
            return "";
        }
    }

    public static boolean validateDeviceId(String deviceId) {
        if (StringUtils.isEmpty((CharSequence)deviceId)) {
            return false;
        }
        Pattern pattern = Pattern.compile("^[a-zA-Z0-9]*$");
        return pattern.matcher(deviceId).find();
    }

    public static void validateBundleName(String bundleName) throws SignException {
        if (ProjectUtil.isAtomicService(SignConfigManager.getInstance().getProjectModel())) {
            AutoSignPathUtil.validateAtomicServiceBundleName(bundleName);
        } else {
            AutoSignPathUtil.validateApplicationBundleName(bundleName);
        }
    }

    public static void validateApplicationBundleName(String bundleName) throws SignException {
        if (StringUtils.isEmpty((CharSequence)bundleName) || bundleName.length() < 7 || bundleName.length() > 128) {
            LOG.warn("validateBundleName: bundleName length out of range:" + bundleName);
            throw new SignException(ProjectMgmtBundle.message("sign.bundleName.validate.error", new Object[0]));
        }
        if (!APPLICATION_BUNDLE_NAME_REGEX.matcher(bundleName).find()) {
            LOG.warn("validateBundleName: The bundleName does not meet the specifications. " + bundleName);
            throw new SignException(ProjectMgmtBundle.message("sign.bundleName.validate.error", new Object[0]));
        }
    }

    public static void validateAtomicServiceBundleName(String bundleName) throws SignException {
        if (!ATOMIC_SERVICE_BUNDLE_NAME_REGEX.matcher(bundleName).find()) {
            LOG.warn("validateBundleName: The atomic service bundleName does not meet the specifications. " + bundleName);
            throw new SignException(ProjectMgmtBundle.message("sign.atomic.service.validate.error", new Object[0]));
        }
    }

    public static void validateConfigName(String configName) throws SignException {
        if (StringUtils.isEmpty((CharSequence)configName) || configName.length() > 64) {
            LOG.warn("validateConfigName: configName length out of range:" + configName);
            throw new SignException(ProjectMgmtBundle.message("auto.sign.configName.validate.error", new Object[0]));
        }
        Pattern pattern = Pattern.compile("^[a-zA-Z0-9]*$");
        if (!pattern.matcher(configName).find()) {
            LOG.warn("validateConfigName: The configName does not meet the specifications. " + configName);
            throw new SignException(ProjectMgmtBundle.message("auto.sign.configName.validate.error", new Object[0]));
        }
    }

    public static boolean validateProjectBaseName(String projectBaseName) {
        if (StringUtils.isEmpty((CharSequence)projectBaseName)) {
            LOG.warn("validateProjectBaseName: projectBaseName is empty");
            return false;
        }
        Pattern pattern = Pattern.compile(PROJECT_BASE_NAME_REGEX);
        if (!pattern.matcher(projectBaseName).find()) {
            LOG.warn("validateProjectBaseName: The projectBaseName does not meet the specifications. " + projectBaseName);
            return false;
        }
        return true;
    }

    private static String removeBothSidesQuotation(String filePath) {
        if (StringUtils.isEmpty((CharSequence)filePath)) {
            return filePath;
        }
        String postProcessPath = null;
        postProcessPath = filePath.startsWith("\"") && filePath.endsWith("\"") && filePath.length() >= 2 ? filePath.substring(1, filePath.length() - 1) : filePath;
        return postProcessPath;
    }

    public static boolean validateFilePath(String filePath) {
        String postProcessPath = AutoSignPathUtil.removeBothSidesQuotation(filePath);
        if (StringUtils.isEmpty((CharSequence)postProcessPath)) {
            LOG.warn("validateFilePath: filePath is empty");
            return false;
        }
        try {
            Path.of(postProcessPath, new String[0]).normalize();
        }
        catch (InvalidPathException exception) {
            LOG.warn("validateFilePath: Invalid path");
            return false;
        }
        return true;
    }

    public static boolean validatePassword(String storePassword) {
        if (StringUtils.isEmpty((CharSequence)storePassword)) {
            LOG.warn("The password cannot be empty");
            return false;
        }
        try {
            if (storePassword.contains(" ")) {
                LOG.warn("The password cannot contain space.");
                return false;
            }
            if (storePassword.startsWith("-")) {
                LOG.warn("The password cannot start with a hyphen (-).");
                return false;
            }
            PasswordValidator.checkPasswordStrength((char[])storePassword.toCharArray());
        }
        catch (SecurityException e) {
            LOG.warn(String.format(Locale.ROOT, "Invalid Password: %s", e.getMessage()));
            return false;
        }
        return true;
    }

    public static String getKeyToolPath() {
        return AutoSignPathUtil.compatiblePathSpaces(AutoSignPathUtil.getToolPath() + File.separator + AutoSignPathUtil.getKeyTool());
    }

    public static String getJavaToolPath() {
        return AutoSignPathUtil.compatiblePathSpaces(AutoSignPathUtil.getToolPath() + File.separator + AutoSignPathUtil.getJavaTool());
    }

    public static String getToolPath() {
        try {
            String homePath = FileUtil.toSystemDependentName((String)PathManager.getHomePath());
            String toolPath = homePath + TOOL_PATH;
            if (SystemInfo.isMac || SystemInfo.isLinux) {
                toolPath = homePath + MAC_TOOL_PATH;
            }
            if (StringUtil.isEmpty((String)toolPath) || !AutoSignPathUtil.validateFilePath(toolPath)) {
                return "";
            }
            return new File(toolPath).getCanonicalPath();
        }
        catch (IOException e) {
            LOG.info(String.format(Locale.ENGLISH, "Invalid path: %s", e.getMessage()));
            return "";
        }
    }

    private static String getKeyTool() {
        return SystemInfo.isWindows ? "keytool.exe" : "keytool";
    }

    private static String getJavaTool() {
        return SystemInfo.isWindows ? "java.exe" : "java";
    }

    public static String compatiblePathSpaces(String path) {
        if (SystemInfo.isWindows) {
            return "\"" + path + "\"";
        }
        return path;
    }

    public static boolean isFileAvailable(VirtualFile virtualFile, String chooseFile) {
        File file = VfsUtil.virtualToIoFile((VirtualFile)virtualFile);
        int index = file.getName().lastIndexOf(".");
        if (index < 0) {
            return false;
        }
        String fileType = "";
        switch (chooseFile) {
            case "storeFile": {
                fileType = ".p12";
                break;
            }
            case "certpath": {
                fileType = ".cer";
                break;
            }
            case "profile": {
                fileType = ".p7b";
                break;
            }
        }
        String extName = file.getName().substring(index);
        return extName.equalsIgnoreCase(fileType);
    }

    public static FileChooserDescriptor createFileChooserDescriptor(final String chooseFile) {
        return new FileChooserDescriptor(true, false, false, false, false, false){

            public void validateSelectedFiles(@NotNull VirtualFile[] files) {
                if (files == null) {
                    1.$$$reportNull$$$0(0);
                }
                Objects.requireNonNull(files, "files should not be null");
                AutoSignPathUtil.isSelectFiles(files, chooseFile);
            }

            public boolean isFileVisible(VirtualFile file, boolean isShowHiddenFiles) {
                if (file.isDirectory()) {
                    return true;
                }
                if (!super.isFileVisible(file, isShowHiddenFiles)) {
                    return false;
                }
                return AutoSignPathUtil.isFileAvailable(file, chooseFile);
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "files", "com/huawei/deveco/projectmgmt/ohos/signature/utils/AutoSignPathUtil$1", "validateSelectedFiles"));
            }
        };
    }

    private static void setMaxFileSize(VirtualFile virtualFile) {
        File file = VfsUtil.virtualToIoFile((VirtualFile)virtualFile);
        if (file.length() / 0x40000000L >= 2L) {
            throw new IllegalArgumentException(OhosSignatureMgmtBundle.message("auto.sign.file.max.size", new Object[0]));
        }
    }

    private static void isSelectFiles(VirtualFile[] files, String chooseFile) {
        for (VirtualFile virtualFile : files) {
            if (!AutoSignPathUtil.isFileAvailable(virtualFile, chooseFile)) {
                return;
            }
            AutoSignPathUtil.setMaxFileSize(virtualFile);
        }
    }

    public static String getOhosHdcPath() throws SignException {
        try {
            OhIdeaSdkInfoHandler sdkInfoHandler = new OhIdeaSdkInfoHandler();
            Map localComponents = sdkInfoHandler.getLocalSdks();
            ApiVersion compileSdkVersion = SignConfigManager.getInstance().getProjectModel().getFullCompileSdkVersion();
            Component sdkComponent = (Component)localComponents.get(new PathAndApiVersion("toolchains", compileSdkVersion));
            if (sdkComponent != null && sdkComponent.getLocation() != null) {
                String path = AutoSignPathUtil.getSignCanonicalPath(sdkComponent.getLocation().toString());
                LOG.info(String.format(Locale.ROOT, "AutoSign_getOhosHdcPath:%s", AutoSignPathUtil.getLastPath(path)));
                return path;
            }
            throw new SignException(1000, compileSdkVersion.getValue());
        }
        catch (SdkException sdkException) {
            throw new SignException(sdkException.getMessage());
        }
    }

    public static String getSignTemplatePath() throws SignException {
        return AutoSignPathUtil.getOhosHdcPath() + File.separator + "lib" + File.separator;
    }

    private static String getLastPath(String originalPath) {
        int index = originalPath.lastIndexOf(File.separator);
        if (index >= 0) {
            return originalPath.substring(originalPath.lastIndexOf(File.separator));
        }
        return originalPath;
    }

    public static String getProjectBaseName() {
        if (SignConfigManager.getInstance().getProjectModel() == null) {
            return "";
        }
        Project project = SignConfigManager.getInstance().getProjectModel().getProject();
        if (project != null && project.getBasePath() != null && project.getBasePath().lastIndexOf("/") + 1 < project.getBasePath().length()) {
            return project.getBasePath().substring(project.getBasePath().lastIndexOf("/") + 1);
        }
        return "";
    }
}

