/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.resourcehandler.InsightRequestHandlerExt
 *  com.intellij.openapi.extensions.ExtensionPointName
 *  org.cef.handler.CefResourceHandler
 */
package com.huawei.smartprofiler.cef;

import com.huawei.deveco.insight.ohos.resourcehandler.InsightRequestHandlerExt;
import com.huawei.smartprofiler.cef.SmartProfilerChatExt;
import com.huawei.smartprofiler.cef.SmartProfilerChatRequestHandler;
import com.huawei.smartprofiler.cef.SmartProfilerInnerChatExt;
import com.huawei.smartprofiler.cef.SmartProfilerProfilerRequestHandler;
import com.intellij.openapi.extensions.ExtensionPointName;
import org.cef.handler.CefResourceHandler;

public class SmartProfilerRequestHandler
implements InsightRequestHandlerExt {
    private static final ExtensionPointName<SmartProfilerChatExt> CHAT_POINT_NAMES = new ExtensionPointName("com.huawei.deveco.insight.smartprofilerChatExt");
    private static final ExtensionPointName<SmartProfilerInnerChatExt> INNER_CHAT_POINT_NAMES = new ExtensionPointName("com.huawei.deveco.insight.smartprofilerInnerChatExt");

    public CefResourceHandler getHandler(String url) {
        if (url.contains("smartprofiler")) {
            return new SmartProfilerProfilerRequestHandler(url);
        }
        if (url.contains("/v1/chat/completions")) {
            CefResourceHandler extHandler = this.getExtHandler(url);
            if (extHandler != null) {
                return extHandler;
            }
            return new SmartProfilerChatRequestHandler(url);
        }
        return null;
    }

    private CefResourceHandler getExtHandler(String url) {
        int n = 0;
        Object[] objectArray = (SmartProfilerChatExt[])CHAT_POINT_NAMES.getExtensions();
        int n2 = objectArray.length;
        if (n < n2) {
            SmartProfilerChatExt handlerExt = objectArray[n];
            return handlerExt.getHandler(url);
        }
        n = 0;
        objectArray = (SmartProfilerInnerChatExt[])INNER_CHAT_POINT_NAMES.getExtensions();
        n2 = objectArray.length;
        if (n < n2) {
            Object handlerExt = objectArray[n];
            return handlerExt.getHandler(url);
        }
        return null;
    }
}

