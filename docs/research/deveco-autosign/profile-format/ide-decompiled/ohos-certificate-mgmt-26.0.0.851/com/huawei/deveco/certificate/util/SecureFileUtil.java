/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.util.text.StringUtil
 */
package com.huawei.deveco.certificate.util;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.constant.StringConstants;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.intellij.openapi.util.text.StringUtil;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.InvalidPathException;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.regex.Pattern;

public final class SecureFileUtil {
    private static final Pattern REG_FILE = Pattern.compile("^[a-zA-Z0-9-_.]+$");

    private SecureFileUtil() {
    }

    public static boolean fileExist(String input) {
        if (input == null || input.trim().isEmpty()) {
            return false;
        }
        try {
            Path path = Paths.get(input.trim(), new String[0]);
            if (Files.isSymbolicLink(path)) {
                return false;
            }
            return Files.exists(path, new LinkOption[0]);
        }
        catch (SecurityException | InvalidPathException exception) {
            return false;
        }
    }

    public static boolean parentFileExist(String input) {
        try {
            File parentFile = new File(input).getParentFile();
            if (parentFile == null) {
                return false;
            }
            return parentFile.getCanonicalFile().exists();
        }
        catch (IOException exception) {
            return false;
        }
    }

    public static void checkKeyStorePathValid(String keyStorePath) throws CertificateException {
        Path normalizedPath;
        if (StringUtil.isEmpty((String)keyStorePath)) {
            throw new CertificateException(CertificateBundle.message("certificate.please.insert.keyStorePath", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        if (keyStorePath.length() > 256) {
            throw new CertificateException(CertificateBundle.message("certificate.check.keyStorePath", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        if (StringConstants.FULL_WIDTH_CHAR.matcher(keyStorePath).find()) {
            throw new CertificateException(CertificateBundle.message("certificate.file.path.format.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        try {
            normalizedPath = Path.of(keyStorePath, new String[0]).normalize();
        }
        catch (InvalidPathException exception) {
            throw new CertificateException(CertificateBundle.message("certificate.file.path.invalid.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        try {
            String fileName = normalizedPath.getFileName().toString();
            if (!REG_FILE.matcher(fileName.trim()).matches()) {
                throw new CertificateException(CertificateBundle.message("certificate.file.name.format.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
            }
        }
        catch (InvalidPathException exception) {
            throw new CertificateException(CertificateBundle.message("certificate.file.path.invalid.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }

    public static void checkFileNameAndDirValid(String fileName, String directory, String message) throws CertificateException {
        SecureFileUtil.checkFile(fileName, message);
        SecureFileUtil.checkDir(directory, fileName);
        String pathStr = Path.of(directory, fileName).toString();
        if (pathStr.length() > 256) {
            throw new CertificateException(CertificateBundle.message("certificate.check.Path", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }

    private static void checkFile(String fileName, String message) throws CertificateException {
        if (fileName == null || fileName.isEmpty()) {
            throw new CertificateException(message, CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        if (!REG_FILE.matcher(fileName.trim()).matches()) {
            throw new CertificateException(CertificateBundle.message("certificate.file.name.format.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }

    private static void checkDir(String directory, String fileName) throws CertificateException {
        if (directory == null || directory.isEmpty()) {
            throw new CertificateException(CertificateBundle.message("certificate.please.insert.keyStoreDir", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        if (StringConstants.FULL_WIDTH_CHAR.matcher(directory).find()) {
            throw new CertificateException(CertificateBundle.message("certificate.file.path.format.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        try {
            Path.of(directory, fileName).normalize().toString();
        }
        catch (InvalidPathException exception) {
            throw new CertificateException(CertificateBundle.message("certificate.file.path.invalid.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }

    public static void validateParentDirectory(String path) throws CertificateException {
        try {
            Path parent = Path.of(path, new String[0]).getParent();
            if (parent == null) {
                throw new CertificateException(CertificateBundle.message("certificate.file.path.invalid.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
            }
            if (Files.isSymbolicLink(parent = parent.normalize())) {
                throw new CertificateException(CertificateBundle.message("certificate.file.path.invalid.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
            }
            if (!Files.isDirectory(parent, new LinkOption[0])) {
                String fileName = parent.getFileName().toString();
                throw new CertificateException(CertificateBundle.message("certificate.path.directory", fileName), CertificateBundle.message("certificate.check.error", new Object[0]));
            }
            if (!Files.isReadable(parent) || !Files.isWritable(parent)) {
                throw new CertificateException(CertificateBundle.message("certificate.check.path.access", parent), CertificateBundle.message("certificate.check.error", new Object[0]));
            }
        }
        catch (InvalidPathException exception) {
            throw new CertificateException(CertificateBundle.message("certificate.file.path.invalid.error", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
    }
}

