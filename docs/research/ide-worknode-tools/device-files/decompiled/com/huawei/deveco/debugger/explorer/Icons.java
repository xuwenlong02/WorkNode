/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.debugger.ohos.util.ResourceLoader
 *  com.intellij.icons.AllIcons$FileTypes
 *  com.intellij.icons.AllIcons$General
 *  com.intellij.openapi.fileTypes.UnknownFileType
 *  com.intellij.openapi.fileTypes.impl.DetectedByContentFileType
 *  com.intellij.openapi.util.IconLoader
 *  com.intellij.testFramework.LightVirtualFile
 */
package com.huawei.deveco.debugger.explorer;

import com.huawei.deveco.debugger.ohos.util.ResourceLoader;
import com.intellij.icons.AllIcons;
import com.intellij.openapi.fileTypes.UnknownFileType;
import com.intellij.openapi.fileTypes.impl.DetectedByContentFileType;
import com.intellij.openapi.util.IconLoader;
import com.intellij.testFramework.LightVirtualFile;
import javax.swing.Icon;

public class Icons {
    public static final Icon DEVICE_EXPLORER = ResourceLoader.PHYSICAL_DEVICE_PHONE;
    public static final Icon FOLDER = Icons.load("nodes/folder.svg");
    public static final Icon NEW_FILE = Icons.load("actions/addFile.svg");
    public static final Icon NEW_FOLDER = Icons.load("actions/newFolder.svg");
    public static final Icon CANCEL_OPERATION = Icons.load("actions/cancel.svg");
    public static final Icon DELETE = Icons.load("actions/gc.svg");
    public static final Icon OPEN = Icons.load("actions/menu-open.svg");
    public static final Icon SAVE = Icons.load("actions/menu-saveall.svg");
    public static final Icon REFRESH = Icons.load("actions/refresh.svg");
    public static final Icon UPLOAD = Icons.load("actions/upload.svg");
    public static final Icon COPY = Icons.load("actions/copy.svg");
    public static final Icon DEVICES_LINEUP = Icons.load("icons/devices-lineup.png");
    public static final Icon NORMAL_VIEW = Icons.load("icons/normal-view.svg");
    public static final Icon SANDBOX_FILTER_VIEW = Icons.load("icons/sandbox-filter.svg");
    public static final Icon SANDBOX_FILTER_SELECTED = Icons.load("icons/sandbox-filter_selected.svg");
    public static final Icon SANDBOX_VIEW = Icons.load("icons/sandbox-view.svg");
    public static final Icon NORMAL_VIEW_SELECTED = Icons.load("icons/normal-view_selected.svg");
    public static final Icon SANDBOX_VIEW_SELECTED = Icons.load("icons/sandbox-view_selected.svg");
    public static final Icon MOCK_VIEW_SELECTED = Icons.load("icons/mock-view.svg");
    public static final Icon BEAR_VIEW_SELECTED = Icons.load("icons/bear-view.svg");
    public static final Icon FAVORITE = Icons.load("icons/favorite.svg");
    public static final Icon HELP_ICON = AllIcons.General.ContextHelp;

    private static Icon load(String path) {
        return IconLoader.getIcon((String)path, Icons.class);
    }

    public static Icon getFileIcon(String name) {
        LightVirtualFile file = new LightVirtualFile(name);
        Icon ftIcon = file.getFileType() instanceof DetectedByContentFileType ? UnknownFileType.INSTANCE.getIcon() : file.getFileType().getIcon();
        return ftIcon == null ? AllIcons.FileTypes.Any_type : ftIcon;
    }
}

