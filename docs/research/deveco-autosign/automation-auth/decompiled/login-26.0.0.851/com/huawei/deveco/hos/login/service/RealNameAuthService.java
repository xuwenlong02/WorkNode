/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 */
package com.huawei.deveco.hos.login.service;

import com.huawei.deveco.hos.login.ui.RealNameAuthDialog;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import javax.swing.SwingUtilities;

public class RealNameAuthService {
    private static final Logger LOG = Logger.getInstance((String)RealNameAuthService.class.getName());
    private static final RealNameAuthService REALNAME_AUTH_SERVICE = new RealNameAuthService();

    public static RealNameAuthService getInstance() {
        return REALNAME_AUTH_SERVICE;
    }

    public void showRealNameAuthDialog(Project project) {
        SwingUtilities.invokeLater(() -> {
            RealNameAuthDialog realNameAuthDialog = new RealNameAuthDialog(project);
            if (!realNameAuthDialog.isShowing()) {
                realNameAuthDialog.show();
            }
        });
    }
}

