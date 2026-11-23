/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.ProfilerException
 *  com.huawei.deveco.insight.ohos.common.ProjectContext
 *  com.huawei.deveco.insight.ohos.common.Response
 *  com.huawei.deveco.insight.ohos.resourcehandler.controller.HandlerMethod
 *  com.huawei.deveco.insight.ohos.resourcehandler.controller.MappingRegistryManager
 *  com.huawei.deveco.insight.ohos.utils.BalloonNotification
 *  com.huawei.deveco.insight.ohos.utils.ConfigBundle
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  org.apache.ibatis.exceptions.PersistenceException
 */
package com.huawei.deveco.insight.ohos.resourcehandler.controller;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.ProjectContext;
import com.huawei.deveco.insight.ohos.common.Response;
import com.huawei.deveco.insight.ohos.resourcehandler.controller.HandlerMethod;
import com.huawei.deveco.insight.ohos.resourcehandler.controller.MappingRegistryManager;
import com.huawei.deveco.insight.ohos.utils.ArgumentsUtil;
import com.huawei.deveco.insight.ohos.utils.BalloonNotification;
import com.huawei.deveco.insight.ohos.utils.ConfigBundle;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.List;
import java.util.Optional;
import org.apache.ibatis.exceptions.PersistenceException;

public class RequestDispatcher {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(RequestDispatcher.class);
    private static final int MAX_LOG_LENGTH = 2500;
    private static volatile RequestDispatcher requestDispatcher = null;

    private RequestDispatcher() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static RequestDispatcher getInstance() {
        if (requestDispatcher != null) return requestDispatcher;
        Class<RequestDispatcher> clazz = RequestDispatcher.class;
        synchronized (RequestDispatcher.class) {
            if (requestDispatcher != null) return requestDispatcher;
            requestDispatcher = new RequestDispatcher();
            // ** MonitorExit[var0] (shouldn't be in output)
            return requestDispatcher;
        }
    }

    public Response<?> dispatch(String requestKey, String requestMethod, JSONObject params) throws ProfilerException {
        List<String> pathList = List.of(requestKey, requestMethod);
        Optional optionalHandlerMethod = MappingRegistryManager.getInstance().getHandlerMethod(pathList);
        if (optionalHandlerMethod.isEmpty()) {
            LOGGER.warn("No request handler for: {}.", new Object[]{pathList});
            return Response.nonCallback();
        }
        Method method = ((HandlerMethod)optionalHandlerMethod.get()).getMethod();
        method.setAccessible(true);
        try {
            Object[] paramObjects = new Object[]{params};
            ArgumentsUtil.parseJsonObject(method, paramObjects);
            Object result = method.invoke(null, paramObjects);
            if (result instanceof Response) {
                return (Response)result;
            }
            return Response.nonCallback();
        }
        catch (IllegalAccessException | IllegalArgumentException e) {
            this.logException(requestKey, requestMethod, e);
            return Response.failure((ProfilerError)ProfilerError.SERVER_INTERNAL_ERROR);
        }
        catch (InvocationTargetException e) {
            Throwable cause = e.getCause();
            this.logException(requestKey, requestMethod, cause);
            if (cause instanceof ProfilerException) {
                ProfilerException profilerException = (ProfilerException)cause;
                return Response.failure((ProfilerError)profilerException.getInsightError());
            }
            if (cause instanceof PersistenceException) {
                return Response.failure((ProfilerError)ProfilerError.PERSISTENCE_ERROR);
            }
            if (cause instanceof OutOfMemoryError) {
                String errorMessage = ConfigBundle.getInstance().getBundleMessage("outOfMemory");
                BalloonNotification.show((String)errorMessage, (String)ConfigBundle.getInstance().getBundleMessage("moreInformationLink"), (String)"OutOfMemory", (NotificationType)NotificationType.ERROR, (Project)ProjectContext.getProject());
                return Response.failure((ProfilerError)ProfilerError.SERVER_INTERNAL_ERROR);
            }
            return Response.failure((ProfilerError)ProfilerError.SERVER_INTERNAL_ERROR);
        }
        catch (ProfilerException e) {
            LOGGER.debug("Failed to process request. Key: {}, method: {}, error: {}", new Object[]{requestKey, requestMethod, e.getMessage()});
            return Response.failure((ProfilerError)e.getInsightError());
        }
    }

    private void logException(String requestKey, String requestMethod, Throwable throwable) {
        ProfilerException profilerException;
        ProfilerError insightError;
        StringWriter sw = new StringWriter();
        throwable.printStackTrace(new PrintWriter(sw));
        Object errorMessage = sw.toString();
        if (StringUtil.isNotEmpty((String)errorMessage) && ((String)errorMessage).length() > 2500) {
            errorMessage = ((String)errorMessage).substring(0, 2500) + "...";
        }
        if (throwable instanceof ProfilerException && (insightError = (profilerException = (ProfilerException)throwable).getInsightError()) != null && RequestDispatcher.isDebugError(insightError)) {
            LOGGER.debug("Failed to process request. Key: {}, method: {}, error: {}", new Object[]{requestKey, requestMethod, errorMessage});
            errorMessage = profilerException.getMessage();
        }
        LOGGER.warn("Failed to process request. Key: {}, method: {}, error: {}", new Object[]{requestKey, requestMethod, errorMessage});
    }

    private static boolean isDebugError(ProfilerError insightError) {
        return insightError.equals((Object)ProfilerError.SQL_DATABASE_ERROR) || insightError.equals((Object)ProfilerError.SQL_SESSION_ERROR);
    }
}

