/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.util.IconLoader
 *  com.intellij.util.ui.StartupUiUtil
 */
package com.huawei.deveco.certificate.common;

import com.intellij.openapi.util.IconLoader;
import com.intellij.util.ui.StartupUiUtil;
import javax.swing.Icon;

public class CertificateIcons {
    public static final Icon SUCCESS_ICON = CertificateIcons.load("/menu_icons/success.png");

    public static Icon getHelpIcon() {
        return StartupUiUtil.INSTANCE.isDarkTheme() ? CertificateIcons.load("/menu_icons/icon-help-dark.svg") : CertificateIcons.load("/menu_icons/icon-help-light.svg");
    }

    public static Icon load(String path) {
        return IconLoader.findIcon((String)path, (ClassLoader)CertificateIcons.class.getClassLoader());
    }
}

