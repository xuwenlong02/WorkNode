/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl
 *  com.intellij.openapi.help.WebHelpProvider
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl;
import com.intellij.openapi.help.WebHelpProvider;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class FileExplorerWebHelpProvider
extends WebHelpProvider {
    public static final String FILE_EXPLORER_HELP_ID = "reference.device.file.explorer";

    @Nullable
    public String getHelpPageUrl(@NotNull String helpTopicId) {
        if (helpTopicId == null) {
            FileExplorerWebHelpProvider.$$$reportNull$$$0(0);
        }
        if (FILE_EXPLORER_HELP_ID.equals(helpTopicId)) {
            return HelpUrlPathServiceImpl.getInstance().getDevelopUrl("file.explorer.help.url");
        }
        return null;
    }

    @NotNull
    public String getHelpTopicPrefix() {
        return FILE_EXPLORER_HELP_ID;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "helpTopicId", "com/huawei/deveco/debugger/explorer/ui/FileExplorerWebHelpProvider", "getHelpPageUrl"));
    }
}

