/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 */
package com.huawei.deveco.hos.login.util;

import com.huawei.deveco.hos.login.view.CloudTokenExpired;
import com.intellij.openapi.project.Project;
import javax.swing.SwingUtilities;

public class TokenUtils {
    public static void showTokenInvalidDialog(final Project project) {
        SwingUtilities.invokeLater(new Runnable(){

            @Override
            public void run() {
                CloudTokenExpired cloudTokenExpired = CloudTokenExpired.getInstance(project);
                if (!cloudTokenExpired.isShowing()) {
                    cloudTokenExpired.show();
                }
            }
        });
    }
}

