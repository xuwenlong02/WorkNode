/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.icons.AllIcons$Actions
 *  com.intellij.icons.AllIcons$Run
 *  com.intellij.openapi.util.IconLoader
 *  com.intellij.ui.AnimatedIcon$Default
 */
package com.huawei.deveco.screenmirroring.common.configuration;

import com.intellij.icons.AllIcons;
import com.intellij.openapi.util.IconLoader;
import com.intellij.ui.AnimatedIcon;
import javax.swing.Icon;

public class Icons {
    public static final Icon SCREEN_MIRRORING = Icons.load("icons/screen_mirroring.svg");
    public static final Icon SCREEN_MIRRORING_NEW_UI = Icons.load("icons/screen_mirroring_newUI.svg");
    public static final Icon RUN = AllIcons.Actions.Execute;
    public static final Icon LOADING = new AnimatedIcon.Default();
    public static final Icon STOP = AllIcons.Run.Stop;
    public static final Icon GO_BACK = Icons.load("icons/go_back.svg");
    public static final Icon GO_HOME = Icons.load("icons/go_home.svg");
    public static final Icon MOUSE = Icons.load("icons/mouse.svg");
    public static final Icon TOUCH = Icons.load("icons/touch.svg");
    public static final Icon OPEN_RECENT_APP = Icons.load("icons/open_recent_app.svg");
    public static final Icon POWER = Icons.load("icons/power.svg");
    public static final Icon REFRESH = Icons.load("icons/refresh.svg");

    private static Icon load(String path) {
        return IconLoader.getIcon((String)path, Icons.class);
    }
}

