/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.intellij.ide.BrowserUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.intellij.ide.BrowserUtil;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class ApplyPermissionHelpHandler
implements CefQueryHandler {
    public void onQuery(@NotNull String s, @NotNull CefQueryCallback callback) {
        if (s == null) {
            ApplyPermissionHelpHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            ApplyPermissionHelpHandler.$$$reportNull$$$0(1);
        }
        BrowserUtil.browse((String)HelpUrlPathServiceImpl.getInstance().getDevelopUrl("permission.apply.help.url"));
        callback.success("");
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "s";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "callback";
                break;
            }
        }
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/ApplyPermissionHelpHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

