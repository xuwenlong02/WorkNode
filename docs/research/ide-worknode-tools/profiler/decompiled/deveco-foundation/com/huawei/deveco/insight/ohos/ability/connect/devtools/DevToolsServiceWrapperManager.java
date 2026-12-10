/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.panda.websocket.services.WebSocketService
 *  com.huawei.deveco.panda.websocket.services.exceptions.WebSocketServiceException
 *  com.huawei.deveco.panda.websocket.services.factory.WebSocketServiceFactory
 *  com.huawei.deveco.panda.websocket.services.impl.WebSocketServiceImpl
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.util.Disposer
 */
package com.huawei.deveco.insight.ohos.ability.connect.devtools;

import com.huawei.deveco.insight.ohos.ability.connect.devtools.DevToolsServiceWrapper;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.panda.websocket.services.WebSocketService;
import com.huawei.deveco.panda.websocket.services.exceptions.WebSocketServiceException;
import com.huawei.deveco.panda.websocket.services.factory.WebSocketServiceFactory;
import com.huawei.deveco.panda.websocket.services.impl.WebSocketServiceImpl;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.util.Disposer;
import java.net.URI;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

public class DevToolsServiceWrapperManager {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(DevToolsServiceWrapperManager.class);
    private static final Map<Integer, DevToolsServiceWrapper> devToolsServiceWrapperMap = new ConcurrentHashMap<Integer, DevToolsServiceWrapper>();
    private static volatile DevToolsServiceWrapperManager devToolsServiceWrapperManager;

    private DevToolsServiceWrapperManager() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static DevToolsServiceWrapperManager getInstance() {
        if (devToolsServiceWrapperManager != null) return devToolsServiceWrapperManager;
        Class<DevToolsServiceWrapperManager> clazz = DevToolsServiceWrapperManager.class;
        synchronized (DevToolsServiceWrapperManager.class) {
            if (devToolsServiceWrapperManager != null) return devToolsServiceWrapperManager;
            devToolsServiceWrapperManager = new DevToolsServiceWrapperManager();
            // ** MonitorExit[var0] (shouldn't be in output)
            return devToolsServiceWrapperManager;
        }
    }

    public boolean createDevToolsServiceWrapper(int port, int tid) {
        try {
            WebSocketServiceFactory factory = url -> WebSocketServiceImpl.create((URI)URI.create(url));
            WebSocketService wsService = factory.createWebSocketService(String.format(Locale.ENGLISH, "ws://localhost:%s", port));
            DevToolsServiceWrapper devToolsServiceWrapper = new DevToolsServiceWrapper(wsService);
            devToolsServiceWrapperMap.put(tid, devToolsServiceWrapper);
            LOGGER.info("Create dap server success. Tid is {}.", tid);
            return true;
        }
        catch (WebSocketServiceException e) {
            LOGGER.warn("Failed to connect to dap server, cause: {}. Tid is {}.", e.getMessage(), tid);
            return false;
        }
    }

    public Optional<DevToolsServiceWrapper> getDevToolsServiceWrapper(int tid) {
        return devToolsServiceWrapperMap.containsKey(tid) ? Optional.of(devToolsServiceWrapperMap.get(tid)) : Optional.empty();
    }

    public void releaseDevToolsServiceWrapper(int tid) {
        if (devToolsServiceWrapperMap.containsKey(tid)) {
            Disposer.dispose((Disposable)devToolsServiceWrapperMap.get(tid));
        }
    }
}

