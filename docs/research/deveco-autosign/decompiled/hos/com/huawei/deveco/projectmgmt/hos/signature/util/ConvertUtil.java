/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.util;

import java.io.File;
import java.io.IOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;

public class ConvertUtil {
    private static final String STRING_SEPARATOR = " ";

    public static String convertList2Str(List<String> permissions) {
        StringBuilder result2 = new StringBuilder();
        for (int i = 0; i < permissions.size(); ++i) {
            result2.append(permissions.get(i));
            if (i >= permissions.size() - 1) continue;
            result2.append(STRING_SEPARATOR);
        }
        return result2.toString();
    }

    public static List<String> convertStr2List(String str) {
        if (str == null) {
            return new ArrayList<String>();
        }
        String[] permissions = str.split(STRING_SEPARATOR);
        return Arrays.asList(permissions);
    }

    public static Optional<String> getVerifyPath(String profilePath) {
        File profileFile;
        try {
            profileFile = new File(profilePath).getCanonicalFile();
        }
        catch (IOException e) {
            return Optional.empty();
        }
        int lastDotIndex = profileFile.getName().lastIndexOf(".");
        if (lastDotIndex == -1) {
            return Optional.empty();
        }
        String prefix = profileFile.getName().substring(0, lastDotIndex);
        Path parent = profileFile.toPath().getParent();
        if (parent == null) {
            return Optional.empty();
        }
        Path verifiedPath = parent.resolve(prefix + "_provision_verified.json");
        return Optional.of(verifiedPath.toString());
    }
}

