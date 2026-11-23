/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.annotation.BackgroundMethod
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.huawei.codegenie.common.exception.JcefResponseException
 *  com.huawei.codegenie.common.i18n.ChatI18nBundle
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.cefrouter;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.chat.cefrouter.scanner.RouterScanner;
import com.huawei.codegenie.chat.components.ChatMessageManager;
import com.huawei.codegenie.common.annotation.BackgroundMethod;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.common.exception.JcefResponseException;
import com.huawei.codegenie.common.i18n.ChatI18nBundle;
import com.huawei.codegenie.common.util.JsonUtil;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.Map;
import lombok.Generated;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class MessageDispatcher {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(MessageDispatcher.class);
    private static final String HANDLER_PACKAGE = "com.huawei.codegenie.chat.cefrouter.handler";
    private static final Map<String, Method> ROUTER_MAP = RouterScanner.scanRouterMethods("com.huawei.codegenie.chat.cefrouter.handler");
    private static final int HANDLER_PARAMETER_NUM = 3;

    public static void dispatch(Project project, @NotNull String text, CefQueryCallback callback) {
        if (text == null) {
            MessageDispatcher.$$$reportNull$$$0(0);
        }
        ChatMessageManager chatMessageManager = ChatMessageManager.getInstance(project);
        try {
            JSONObject object = JSONObject.parseObject((String)text);
            String messageType = object.getString("type");
            Method method = ROUTER_MAP.get(messageType);
            method.setAccessible(true);
            if (method.isAnnotationPresent(BackgroundMethod.class)) {
                MessageDispatcher.dispatchOnBackground(project, method, object, callback);
                return;
            }
            Class<?> clazz = MessageDispatcher.getSecondParamType(method);
            MessageDispatcher.invokeMethod(project, callback, object, method, clazz);
        }
        catch (AIRuntimeException | IllegalAccessException | InvocationTargetException e) {
            chatMessageManager.notificationErrorMessage(ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]), "", false);
            log.error("dispatch message error", e);
            Throwable throwable = e.getCause();
            if (throwable instanceof JcefResponseException) {
                JcefResponseException exception = (JcefResponseException)throwable;
                callback.failure(-1, exception.getMessage());
            }
            callback.failure(-1, ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]));
        }
    }

    public static void dispatchForAction(Project project, @NotNull String text) {
        if (text == null) {
            MessageDispatcher.$$$reportNull$$$0(1);
        }
        ChatMessageManager chatMessageManager = ChatMessageManager.getInstance(project);
        try {
            JSONObject object = JSONObject.parseObject((String)text);
            String messageType = object.getString("type");
            Method method = ROUTER_MAP.get(messageType);
            method.setAccessible(true);
            Class<?> clazz = MessageDispatcher.getSecondParamType(method);
            CefQueryCallback callback = new CefQueryCallback(){

                public void success(String s) {
                }

                public void failure(int i, String s) {
                }
            };
            MessageDispatcher.invokeMethod(project, callback, object, method, clazz);
        }
        catch (AIRuntimeException | IllegalAccessException | InvocationTargetException e) {
            chatMessageManager.notificationErrorMessage(ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]), "", false);
            log.error("dispatch message error", e);
        }
    }

    private static void invokeMethod(Project project, CefQueryCallback callback, JSONObject object, Method method, Class<?> clazz) throws IllegalAccessException, InvocationTargetException {
        if (clazz == JSONObject.class) {
            method.invoke(null, project, object, callback);
        } else if (clazz == String.class) {
            String param = object.getString("value");
            method.invoke(null, project, param, callback);
        } else {
            Object params = JsonUtil.parseObject((String)object.getString("value"), clazz);
            method.invoke(null, project, params, callback);
        }
    }

    private static void dispatchOnBackground(@NotNull Project project, @NotNull Method method, @NotNull JSONObject object, CefQueryCallback callback) {
        if (project == null) {
            MessageDispatcher.$$$reportNull$$$0(2);
        }
        if (method == null) {
            MessageDispatcher.$$$reportNull$$$0(3);
        }
        if (object == null) {
            MessageDispatcher.$$$reportNull$$$0(4);
        }
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            Class<?> clazz = MessageDispatcher.getSecondParamType(method);
            try {
                MessageDispatcher.invokeMethod(project, callback, object, method, clazz);
            }
            catch (IllegalAccessException | InvocationTargetException e) {
                ChatMessageManager.getInstance(project).notificationErrorMessage(ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]), "", false);
                log.error("dispatch message error", (Throwable)e);
                Throwable patt0$temp = e.getCause();
                if (patt0$temp instanceof JcefResponseException) {
                    JcefResponseException exception = (JcefResponseException)patt0$temp;
                    callback.failure(-1, exception.getMessage());
                }
                callback.failure(-1, ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]));
            }
        });
    }

    private static Class<?> getSecondParamType(Method method) {
        Class<?>[] parameterTypes = method.getParameterTypes();
        if (parameterTypes.length != 3) {
            throw new AIRuntimeException("handler must have 3 parameters");
        }
        return parameterTypes[1];
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "text";
                break;
            }
            case 2: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "method";
                break;
            }
            case 4: {
                objectArray2 = objectArray3;
                objectArray3[0] = "object";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/cefrouter/MessageDispatcher";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "dispatch";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "dispatchForAction";
                break;
            }
            case 2: 
            case 3: 
            case 4: {
                objectArray = objectArray2;
                objectArray2[2] = "dispatchOnBackground";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

