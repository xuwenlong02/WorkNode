/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.util.text.StringUtil
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.util.text.StringUtil;
import java.io.BufferedReader;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Paths;
import java.util.Locale;
import java.util.Map;
import org.apache.commons.lang3.StringUtils;

public final class AutoGenerateKeyCSRUtil {
    private static final Logger LOGGER = Logger.getInstance(AutoGenerateKeyCSRUtil.class);
    private static final String TOOL_PATH = File.separator + String.valueOf(Paths.get("jbr", "bin")) + File.separator;
    private static final String MAC_TOOL_PATH = File.separator + String.valueOf(Paths.get("jbr", "Contents", "Home", "bin")) + File.separator;
    private static final String GENERATE_KEY = "generateKey";
    private static final int DAYS = 365;
    private static final String STORE_TYPE = "pkcs12";

    private AutoGenerateKeyCSRUtil() {
    }

    public static boolean generateKeyOrCSR(Map<String, String> command, String commandOptions) throws IOException, InterruptedException {
        String keyToolPath = AutoGenerateKeyCSRUtil.getKeyToolPath();
        if (StringUtils.isEmpty((CharSequence)keyToolPath) || !Paths.get(keyToolPath, new String[0]).toFile().exists() || !AutoSignPathUtil.validateFilePath((String)keyToolPath)) {
            LOGGER.warn("No available JDK is found.");
            return false;
        }
        if (command.size() == 0) {
            return false;
        }
        keyToolPath = AutoGenerateKeyCSRUtil.compatiblePathSpaces(keyToolPath);
        ProcessBuilder processBuilder = GENERATE_KEY.equals(commandOptions) ? new ProcessBuilder(keyToolPath, "-genkeypair", "-alias", command.get("-alias"), "-keyalg", command.get("-keyalg"), "-sigalg", command.get("-sigalg"), "-groupname", command.get("-groupname"), "-dname", command.get("-dname"), "-keypass", command.get("-keypass"), "-validity", String.valueOf(AutoGenerateKeyCSRUtil.convertStringToInteger(command.get("-validity")) * 365), "-keystore", command.get("-keystore"), "-storepass", command.get("-storepass"), "-storetype", STORE_TYPE) : new ProcessBuilder(keyToolPath, "-certreq", "-alias", command.get("-alias"), "-sigalg", command.get("-sigalg"), "-keypass", command.get("-keypass"), "-keystore", command.get("-keystore"), "-storepass", command.get("-storepass"), "-storetype", STORE_TYPE, "-file", command.get("-file"));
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

    public static String getKeyToolPath() {
        return AutoGenerateKeyCSRUtil.getToolPath() + File.separator + AutoGenerateKeyCSRUtil.getKeyTool();
    }

    private static String getKeyTool() {
        return SystemInfo.isWindows ? "keytool.exe" : "keytool";
    }

    public static Integer convertStringToInteger(String input) {
        Integer result2 = 0;
        try {
            result2 = Integer.parseInt(input);
        }
        catch (NumberFormatException exception) {
            LOGGER.info("Number format error");
        }
        return result2;
    }

    public static String getToolPath() {
        try {
            String homePath = FileUtil.toSystemDependentName((String)PathManager.getHomePath());
            String toolPath = homePath + TOOL_PATH;
            if (SystemInfo.isMac || SystemInfo.isLinux) {
                toolPath = homePath + MAC_TOOL_PATH;
            }
            if (StringUtil.isEmpty((String)toolPath) || !AutoSignPathUtil.validateFilePath((String)toolPath)) {
                return "";
            }
            return new File(toolPath).getCanonicalPath();
        }
        catch (IOException e) {
            LOGGER.info(String.format(Locale.ENGLISH, "Invalid path: %s", e.getMessage()));
            return "";
        }
    }

    public static String compatiblePathSpaces(String path) {
        if (SystemInfo.isWindows) {
            return "\"" + path + "\"";
        }
        return path;
    }

    public static String getJavaToolPath() {
        return AutoGenerateKeyCSRUtil.compatiblePathSpaces(AutoGenerateKeyCSRUtil.getToolPath() + File.separator + AutoGenerateKeyCSRUtil.getJavaTool());
    }

    private static String getJavaTool() {
        return SystemInfo.isWindows ? "java.exe" : "java";
    }
}

