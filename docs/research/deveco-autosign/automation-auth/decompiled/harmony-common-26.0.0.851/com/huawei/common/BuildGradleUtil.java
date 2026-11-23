/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.vfs.VirtualFile
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.common;

import com.intellij.openapi.vfs.VirtualFile;
import java.util.Set;
import org.jetbrains.annotations.Nullable;

public class BuildGradleUtil {
    public static VirtualFile findProjectBuildGradle(@Nullable VirtualFile directory, Set<VirtualFile> alreadyFind) {
        if (directory == null) {
            return null;
        }
        if (alreadyFind.contains(directory)) {
            return null;
        }
        alreadyFind.add(directory);
        VirtualFile settings = directory.findChild("settings.gradle");
        if (settings == null) {
            return BuildGradleUtil.findProjectBuildGradle(directory.getParent(), alreadyFind);
        }
        return directory.findChild("build.gradle");
    }
}

