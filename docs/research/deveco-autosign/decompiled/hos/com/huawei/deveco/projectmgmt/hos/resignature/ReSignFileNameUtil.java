/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import java.io.File;
import java.io.IOException;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class ReSignFileNameUtil {
    private static final String SUFFIX_UNSIGNED = "-unsigned";
    private static final String SUFFIX_SIGNED = "-signed";
    private static final String SUFFIX_RE_SIGNED = "-re-signed";
    private static final int RE_SIGNED_COUNTER_START = 2;
    private static final Pattern RE_SIGNED_COUNTER_PATTERN = Pattern.compile("^(.*-re-signed)-(\\d+)$");

    private ReSignFileNameUtil() {
    }

    public static Optional<String> generateReSignedOutputPath(String appPath) {
        Matcher matcher;
        File parentFile;
        File appFile = new File(appPath);
        String fileName = appFile.getName();
        String extension = "";
        String baseName = fileName;
        int dotIndex = fileName.lastIndexOf(46);
        if (dotIndex > 0) {
            extension = fileName.substring(dotIndex);
            baseName = fileName.substring(0, dotIndex);
        }
        if ((parentFile = appFile.getParentFile()) == null) {
            return Optional.empty();
        }
        Object reSignedBaseName = baseName.endsWith(SUFFIX_RE_SIGNED) ? baseName : (baseName.endsWith(SUFFIX_UNSIGNED) ? baseName.substring(0, baseName.length() - SUFFIX_UNSIGNED.length()) + SUFFIX_RE_SIGNED : (baseName.endsWith(SUFFIX_SIGNED) ? baseName.substring(0, baseName.length() - SUFFIX_SIGNED.length()) + SUFFIX_RE_SIGNED : ((matcher = RE_SIGNED_COUNTER_PATTERN.matcher(baseName)).matches() ? matcher.group(1) : baseName + SUFFIX_RE_SIGNED)));
        String reSignedFileName = (String)reSignedBaseName + extension;
        File outputFile = new File(parentFile, reSignedFileName);
        int counter = 2;
        while (outputFile.exists()) {
            reSignedFileName = (String)reSignedBaseName + "-" + counter + extension;
            outputFile = new File(parentFile, reSignedFileName);
            ++counter;
        }
        try {
            return Optional.of(outputFile.getCanonicalPath());
        }
        catch (IOException e) {
            return Optional.empty();
        }
    }
}

