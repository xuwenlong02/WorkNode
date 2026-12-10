/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  org.apache.commons.io.IOUtils
 *  org.apache.http.HttpResponse
 *  org.apache.http.StatusLine
 *  org.apache.http.client.methods.CloseableHttpResponse
 */
package com.huawei.deveco.hos.login.task;

import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.LogSubject;
import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.util.TraceUploadUtil;
import com.huawei.deveco.hos.login.web.HttpRequestListener;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import java.io.Closeable;
import java.io.IOException;
import java.util.HashMap;
import org.apache.commons.io.IOUtils;
import org.apache.http.HttpResponse;
import org.apache.http.StatusLine;
import org.apache.http.client.methods.CloseableHttpResponse;

public class LogoutTask
implements Runnable {
    private static final Logger LOG = Logger.getInstance(LogoutTask.class);
    private final HttpRequestListener httpRequestListener;
    private Project project;

    public LogoutTask(HttpRequestListener httpRequestListener, Project project) {
        this.project = project;
        this.httpRequestListener = httpRequestListener;
    }

    @Override
    public void run() {
        this.logout();
        LogSubject.handleLogout(this.project);
        LogSubject.removeObserver();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private String logout() {
        String logoutUrl = IdeProperties.getLoginServiceDeveco("logout.url");
        if (CommonUtils.isEmpty(logoutUrl)) {
            return "";
        }
        long beginTime = System.currentTimeMillis();
        int errorCode = 0;
        boolean isLogoutSuccessed = false;
        HttpClient httpClient = HttpClient.getInstance();
        HashMap<String, Object> map = new HashMap<String, Object>();
        map.put("jwtToken", LoginAccount.getInstance().getToken());
        CloseableHttpResponse closeableHttpResponse = null;
        try {
            closeableHttpResponse = httpClient.doPost(logoutUrl, null, map, httpClient.getRequestConfig(false, logoutUrl));
            StatusLine statusLine = closeableHttpResponse.getStatusLine();
            if (statusLine != null && statusLine.getStatusCode() == 200) {
                String responseStr = httpClient.getString((HttpResponse)closeableHttpResponse);
                LogSubject.signOut();
                isLogoutSuccessed = true;
                String string = responseStr;
                return string;
            }
            errorCode = 210;
        }
        catch (IOException e) {
            errorCode = 211;
            LOG.info("logout error");
        }
        finally {
            TraceUploadUtil.uploadLoginLog("DevEcoLogout", TraceUploadUtil.getTraceDetailData(errorCode, beginTime, isLogoutSuccessed));
            if (closeableHttpResponse != null) {
                IOUtils.closeQuietly((Closeable)closeableHttpResponse);
            }
        }
        return "";
    }
}

