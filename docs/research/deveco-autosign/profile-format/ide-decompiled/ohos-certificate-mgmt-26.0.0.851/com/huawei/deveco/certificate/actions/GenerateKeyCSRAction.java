/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.certificate.actions;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.component.GenerateKeyConfigPanel;
import com.huawei.deveco.certificate.util.TraceUtils;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import java.util.Objects;
import org.jetbrains.annotations.NotNull;

public class GenerateKeyCSRAction
extends AnAction {
    public GenerateKeyCSRAction() {
        super(CertificateBundle.message("generate.keyAndCSR.action", new Object[0]), CertificateBundle.message("generate.keyAndCSR.action", new Object[0]), null);
    }

    public void actionPerformed(@NotNull AnActionEvent event) {
        if (event == null) {
            GenerateKeyCSRAction.$$$reportNull$$$0(0);
        }
        Objects.requireNonNull(event, "event should not be null");
        TraceUtils.traceUsage("generate_key_and_csr");
        GenerateKeyConfigPanel configPanel = new GenerateKeyConfigPanel(event.getProject());
        configPanel.clear();
        configPanel.show();
    }

    public void update(@NotNull AnActionEvent event) {
        if (event == null) {
            GenerateKeyCSRAction.$$$reportNull$$$0(1);
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        objectArray2[0] = "event";
        objectArray2[1] = "com/huawei/deveco/certificate/actions/GenerateKeyCSRAction";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "actionPerformed";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "update";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

