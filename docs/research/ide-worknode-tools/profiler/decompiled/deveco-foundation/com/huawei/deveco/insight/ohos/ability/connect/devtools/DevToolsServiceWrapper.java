/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.panda.websocket.protocol.commands.Debugger
 *  com.huawei.deveco.panda.websocket.protocol.commands.HeapProfiler
 *  com.huawei.deveco.panda.websocket.protocol.commands.Profiler
 *  com.huawei.deveco.panda.websocket.protocol.commands.Runtime
 *  com.huawei.deveco.panda.websocket.services.PandaDevToolsService
 *  com.huawei.deveco.panda.websocket.services.WebSocketService
 *  com.huawei.deveco.panda.websocket.services.config.PandaDevToolsServiceConfiguration
 *  com.huawei.deveco.panda.websocket.services.exceptions.WebSocketServiceException
 *  com.huawei.deveco.panda.websocket.services.impl.PandaDevToolsServiceImpl
 *  com.huawei.deveco.panda.websocket.services.impl.WebSocketServiceImpl
 *  com.huawei.deveco.panda.websocket.services.utils.ProxyUtils
 *  com.intellij.openapi.Disposable
 *  lombok.Generated
 */
package com.huawei.deveco.insight.ohos.ability.connect.devtools;

import com.huawei.deveco.insight.ohos.ability.connect.devtools.RetryCommandInvocationHandler;
import com.huawei.deveco.panda.websocket.protocol.commands.Debugger;
import com.huawei.deveco.panda.websocket.protocol.commands.HeapProfiler;
import com.huawei.deveco.panda.websocket.protocol.commands.Profiler;
import com.huawei.deveco.panda.websocket.protocol.commands.Runtime;
import com.huawei.deveco.panda.websocket.services.PandaDevToolsService;
import com.huawei.deveco.panda.websocket.services.WebSocketService;
import com.huawei.deveco.panda.websocket.services.config.PandaDevToolsServiceConfiguration;
import com.huawei.deveco.panda.websocket.services.exceptions.WebSocketServiceException;
import com.huawei.deveco.panda.websocket.services.impl.PandaDevToolsServiceImpl;
import com.huawei.deveco.panda.websocket.services.impl.WebSocketServiceImpl;
import com.huawei.deveco.panda.websocket.services.utils.ProxyUtils;
import com.intellij.openapi.Disposable;
import java.lang.reflect.InvocationHandler;
import java.util.concurrent.ConcurrentHashMap;
import lombok.Generated;

public class DevToolsServiceWrapper
implements Disposable {
    private static final int WS_SEND_TIMEOUT = 59;
    private final PandaDevToolsService service;
    private final WebSocketService webSocketService;

    public DevToolsServiceWrapper(WebSocketService wsService) throws WebSocketServiceException {
        this.webSocketService = wsService;
        this.service = this.create(wsService);
    }

    public Debugger getDebugger() {
        return this.service.getDebugger();
    }

    public Runtime getRuntime() {
        return this.service.getRuntime();
    }

    public Profiler getProfiler() {
        return this.service.getProfiler();
    }

    public HeapProfiler getHeapProfiler() {
        return this.service.getHeapProfiler();
    }

    private PandaDevToolsService create(WebSocketService wsService) throws WebSocketServiceException {
        PandaDevToolsServiceConfiguration configuration = new PandaDevToolsServiceConfiguration();
        configuration.setReadTimeout(59L);
        RetryCommandInvocationHandler handler = new RetryCommandInvocationHandler();
        ConcurrentHashMap commandsCache = new ConcurrentHashMap();
        PandaDevToolsServiceImpl devToolsService = (PandaDevToolsServiceImpl)ProxyUtils.createProxyFromAbstract(PandaDevToolsServiceImpl.class, (Class[])new Class[]{WebSocketService.class, PandaDevToolsServiceConfiguration.class}, (Object[])new Object[]{wsService, configuration}, (unused, method, args) -> commandsCache.computeIfAbsent(method, key -> {
            Class<?> returnType = method.getReturnType();
            return ProxyUtils.createProxy(returnType, (InvocationHandler)handler);
        }));
        handler.setPandaDevToolsService((PandaDevToolsService)devToolsService, wsService, wsService instanceof WebSocketServiceImpl);
        return devToolsService;
    }

    public void dispose() {
        this.service.close();
    }

    @Generated
    public WebSocketService getWebSocketService() {
        return this.webSocketService;
    }

    @Generated
    public PandaDevToolsService getService() {
        return this.service;
    }
}

