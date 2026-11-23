/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.io.FileUtil
 *  org.apache.commons.lang3.CharUtils
 */
package com.huawei.common;

import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.io.FileUtil;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.apache.commons.lang3.CharUtils;

public class PathManipulate {
    private static final Logger LOG = Logger.getInstance(PathManipulate.class);
    private static final String PATH_WHITE_LIST = " ()./+-_:";
    private static final String EMPTY = "";
    private static final Pattern PATH_PATTERN = Pattern.compile("(?:[a-zA-Z]:)?[+ /()\\\\.\\-_a-zA-Z0-9]*");

    public static String getPath(String filePath) {
        if (filePath == null) {
            LOG.warn("filePath is null");
            return EMPTY;
        }
        String path = FileUtil.toCanonicalPath((String)filePath);
        if (PathManipulate.isSafePath(path)) {
            path = PathManipulate.checkPath(path);
        } else {
            LOG.warn("Invalid file path: " + path);
        }
        return path;
    }

    private static boolean isSafePath(String path) {
        Matcher matcher = PATH_PATTERN.matcher(path);
        return matcher.matches();
    }

    private static String checkPath(String filePath) {
        StringBuilder builder = new StringBuilder();
        block0: for (int i = 0; i < filePath.length(); ++i) {
            if (CharUtils.isAsciiAlphanumeric((char)filePath.charAt(i))) {
                builder.append(filePath.charAt(i));
                continue;
            }
            for (int j = 0; j < PATH_WHITE_LIST.length(); ++j) {
                if (filePath.charAt(i) != PATH_WHITE_LIST.charAt(j)) continue;
                builder.append(PATH_WHITE_LIST.charAt(j));
                continue block0;
            }
        }
        return builder.toString();
    }
}

