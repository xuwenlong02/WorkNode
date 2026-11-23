/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.projectmgmt.ohos.cef.handler.AbstractAddAppIdHelpHandler
 *  com.intellij.ide.BrowserUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.HosAutoSigningService;
import com.huawei.deveco.projectmgmt.ohos.cef.handler.AbstractAddAppIdHelpHandler;
import com.intellij.ide.BrowserUtil;
import javax.swing.JPanel;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class SigningAddAppIdHelpHandler
extends AbstractAddAppIdHelpHandler {
    private static final String ACTION_SIGNING_ADD_APP_ID_HELP = "signingAddAppIdHelp";
    private static final String ACTION_BUNDLE_NAME_CONFLICT_HELP = "bundleNameConflictViewMore";
    private static final String ACTION_ATOMIC_SERVICE_BUNDLE_NAME_HELP = "atomicServiceBundleNameViewMore";
    private static final String ACTION_SENSITIVE_BUNDLE_NAME_HELP = "sensitiveBundleNameViewMore";

    public SigningAddAppIdHelpHandler(JPanel rootPanel) {
        super(rootPanel);
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback cefQueryCallback) {
        if (data == null) {
            SigningAddAppIdHelpHandler.$$$reportNull$$$0(0);
        }
        if (cefQueryCallback == null) {
            SigningAddAppIdHelpHandler.$$$reportNull$$$0(1);
        }
        cefQueryCallback.success("");
        super.onQuery(data, cefQueryCallback);
        if (ACTION_SIGNING_ADD_APP_ID_HELP.equals(data)) {
            BrowserUtil.browse((String)HosAutoSigningService.getSigningAddAppIdHelpUrl());
            return;
        }
        if (ACTION_BUNDLE_NAME_CONFLICT_HELP.equals(data)) {
            BrowserUtil.browse((String)HosAutoSigningService.getBundleNameConflictHelpUrl());
            return;
        }
        if (ACTION_ATOMIC_SERVICE_BUNDLE_NAME_HELP.equals(data)) {
            BrowserUtil.browse((String)HosAutoSigningService.getAppIdInvalidHelpUrl());
        }
        if (ACTION_SENSITIVE_BUNDLE_NAME_HELP.equals(data)) {
            BrowserUtil.browse((String)HosAutoSigningService.getBundleNameContainsSensitiveWordsHelpUrl());
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "data";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "cefQueryCallback";
                break;
            }
        }
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/SigningAddAppIdHelpHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

