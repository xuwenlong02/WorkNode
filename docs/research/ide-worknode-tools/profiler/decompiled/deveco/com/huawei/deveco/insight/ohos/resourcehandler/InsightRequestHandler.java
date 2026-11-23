/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.common.constant.URLConstants
 *  com.huawei.deveco.insight.ohos.resourcehandler.InsightResourceRequestHandler
 *  com.intellij.ide.BrowserUtil
 *  org.cef.browser.CefBrowser
 *  org.cef.browser.CefFrame
 *  org.cef.handler.CefRequestHandlerAdapter
 *  org.cef.handler.CefResourceRequestHandler
 *  org.cef.misc.BoolRef
 *  org.cef.network.CefRequest
 */
package com.huawei.deveco.insight.ohos.resourcehandler;

import com.huawei.deveco.insight.ohos.common.constant.URLConstants;
import com.huawei.deveco.insight.ohos.resourcehandler.InsightResourceRequestHandler;
import com.intellij.ide.BrowserUtil;
import java.util.Locale;
import org.cef.browser.CefBrowser;
import org.cef.browser.CefFrame;
import org.cef.handler.CefRequestHandlerAdapter;
import org.cef.handler.CefResourceRequestHandler;
import org.cef.misc.BoolRef;
import org.cef.network.CefRequest;

public class InsightRequestHandler
extends CefRequestHandlerAdapter {
    private static final InsightResourceRequestHandler HANDLER = new InsightResourceRequestHandler();
    private static final String HTTP_URL_PREFIX = "http://";
    private static final String HTTPS_URL_PREFIX = "https://";

    public boolean onBeforeBrowse(CefBrowser browser, CefFrame frame, CefRequest request, boolean userGesture, boolean isRedirect) {
        String url = request.getURL();
        String urlLowerCase = url.toLowerCase(Locale.ROOT);
        if (url.startsWith(URLConstants.PROFILER_ORIGIN)) {
            return false;
        }
        if (url.startsWith(URLConstants.DEBUG_PROFILER_ORIGIN)) {
            return false;
        }
        if (urlLowerCase.startsWith(HTTP_URL_PREFIX) || urlLowerCase.startsWith(HTTPS_URL_PREFIX)) {
            BrowserUtil.browse((String)url);
        }
        return true;
    }

    public CefResourceRequestHandler getResourceRequestHandler(CefBrowser browser, CefFrame frame, CefRequest request, boolean isNavigation, boolean isDownload, String requestInitiator, BoolRef disableDefaultHandling) {
        return HANDLER;
    }
}

