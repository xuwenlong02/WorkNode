/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.ui.components.JBLabel
 *  com.intellij.util.ui.UIUtil$ComponentStyle
 *  com.intellij.util.ui.UIUtil$FontColor
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.certificate.component;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.ui.components.JBLabel;
import com.intellij.util.ui.UIUtil;
import java.io.File;
import java.nio.file.Paths;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class CertificatePathHelper {
    private static final int TRUNCATED_PATH_LENGTH = 40;

    public static void initPathHintLabel(@NotNull JBLabel lbPathHint) {
        if (lbPathHint == null) {
            CertificatePathHelper.$$$reportNull$$$0(0);
        }
        lbPathHint.setComponentStyle(UIUtil.ComponentStyle.SMALL);
        lbPathHint.setFontColor(UIUtil.FontColor.BRIGHTER);
        lbPathHint.setText(CertificateBundle.message("new.file.location.hint", ""));
    }

    public static void updatePathHint(@NotNull JBLabel lbPathHint, @Nullable String dirPath, @Nullable String fileName, @NotNull String extension) {
        if (lbPathHint == null) {
            CertificatePathHelper.$$$reportNull$$$0(1);
        }
        if (extension == null) {
            CertificatePathHelper.$$$reportNull$$$0(2);
        }
        String safeDirPath = dirPath == null ? "" : dirPath.trim();
        String safeFileName = fileName == null ? "" : fileName.trim();
        String fullPath = (safeDirPath = CertificatePathHelper.normalizeDirectoryPath(safeDirPath)) + (safeFileName = CertificatePathHelper.ensureFileNameHasExtension(safeFileName, extension));
        if (fullPath.length() > 256) {
            Messages.showErrorDialog((String)CertificateBundle.message("certificate.check.keyStorePath", new Object[0]), (String)CertificateBundle.message("certificate.check.error", new Object[0]));
            return;
        }
        lbPathHint.setToolTipText(fullPath);
        String truncatedPath = StringUtil.shortenPathWithEllipsis((String)fullPath, (int)40);
        lbPathHint.setText(CertificateBundle.message("new.file.location.hint", truncatedPath));
    }

    private static String normalizeDirectoryPath(String rawPath) {
        if (rawPath == null || rawPath.isEmpty()) {
            return "";
        }
        Object result = rawPath.replace("/", File.separator);
        boolean endsWithSeparator = ((String)result).endsWith(File.separator);
        result = Paths.get((String)result, new String[0]).normalize().toString();
        if (!endsWithSeparator && !((String)result).endsWith(File.separator)) {
            result = (String)result + File.separator;
        }
        return result;
    }

    private static String ensureFileNameHasExtension(String fileName, String extension) {
        if (fileName == null || fileName.isEmpty()) {
            return "";
        }
        if (!fileName.endsWith(extension)) {
            return fileName + extension;
        }
        return fileName;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "lbPathHint";
                break;
            }
            case 2: {
                objectArray2 = objectArray3;
                objectArray3[0] = "extension";
                break;
            }
        }
        objectArray2[1] = "com/huawei/deveco/certificate/component/CertificatePathHelper";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "initPathHintLabel";
                break;
            }
            case 1: 
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "updatePathHint";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

