/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.ui.IconManager
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hos.login.util;

import com.huawei.deveco.hos.login.util.ImageUtils;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.ui.IconManager;
import java.awt.Image;
import java.util.Optional;
import javax.swing.Icon;
import org.apache.commons.lang3.StringUtils;

public class Icons {
    public static final Icon AI_LOGIN_BEFORE = Icons.load(PngPath.AI_LOGIN_BEFORE_DARK.value).orElse(null);
    public static final Icon AI_LOGIN_BEFORE_LIGHT = Icons.load(PngPath.AI_LOGIN_BEFORE_LIGHT.value).orElse(null);
    public static final Icon AI_LOGIN_AFTER = Icons.load(PngPath.AI_LOGIN_AFTER_DARK.value).orElse(null);
    public static final Icon AI_LOGIN_AFTER_LIGHT = Icons.load(PngPath.AI_LOGIN_AFTER_LIGHT.value).orElse(null);
    public static final Icon DEFAULT_AVATAR = Icons.load(PngPath.DEFAULT_AVATAR_LIGHT.value).orElse(null);
    public static final Icon DEFAULT_AVATAR_DARK = Icons.load(PngPath.DEFAULT_AVATAR_DARK.value).orElse(null);
    public static final Icon LOGOUT_LOGO = Icons.load(PngPath.LOGGED_LOGO_PNG.value).orElse(null);
    public static final Icon CLOSE_LOGGED_DIALOG = Icons.load("icons/closeLoggedDialogIcon.png").orElse(null);
    public static final Icon TEAM_LOGO_LIGHT = Icons.load(PngPath.TEAM_LOGO_LIGHT.value).orElse(null);
    public static final Icon TEAM_LOGO_DARK = Icons.load(PngPath.TEAM_LOGO_DARK.value).orElse(null);
    private static final Logger LOG = Logger.getInstance(Icons.class);
    private static volatile Image cancelLogoutLogo;

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static Image getCancelLogoutLogo() {
        if (cancelLogoutLogo != null) return cancelLogoutLogo;
        Class<Icons> clazz = Icons.class;
        synchronized (Icons.class) {
            if (cancelLogoutLogo != null) return cancelLogoutLogo;
            cancelLogoutLogo = Icons.getImage(PngPath.LOGGED_LOGO_PNG.value).orElse(null);
            // ** MonitorExit[var0] (shouldn't be in output)
            return cancelLogoutLogo;
        }
    }

    public static synchronized Optional<Icon> load(String path) {
        if (StringUtils.isBlank((CharSequence)path)) {
            return Optional.empty();
        }
        return Optional.ofNullable(IconManager.getInstance().getIcon(path, Icons.class.getClassLoader()));
    }

    public static Optional<Image> getImage(String path) {
        if (StringUtils.isBlank((CharSequence)path)) {
            return Optional.empty();
        }
        return Optional.ofNullable(ImageUtils.getBufferImageFromResources(path).orElse(null));
    }

    private static enum PngPath {
        LOGGED_LOGO_PNG("icons/logged_logo.png"),
        AI_LOGIN_BEFORE_DARK("icons/login_befor-dark.svg"),
        AI_LOGIN_BEFORE_LIGHT("icons/login_befor-light.svg"),
        AI_LOGIN_AFTER_DARK("icons/login_after-dark.svg"),
        AI_LOGIN_AFTER_LIGHT("icons/login_after-light.svg"),
        DEFAULT_AVATAR_LIGHT("icons/loginAvatar-light.svg"),
        DEFAULT_AVATAR_DARK("icons/loginAvatar-dark.svg"),
        TEAM_LOGO_LIGHT("icons/team_logo.svg"),
        TEAM_LOGO_DARK("icons/team_logo_dark.svg");

        private final String value;

        private PngPath(String value) {
            this.value = value;
        }
    }
}

