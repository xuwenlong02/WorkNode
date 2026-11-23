/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.common.grs;

import com.huawei.deveco.common.grs.AbstractGrs;
import com.huawei.deveco.common.grs.net.NetClient;
import com.huawei.deveco.common.progress.CustomThreadFactory;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

class AsyncGrs
extends AbstractGrs {
    private static final Logger LOGGER = LoggerFactory.getLogger(AsyncGrs.class);
    private static final String ASYNC_GRS = "PROJECT_MGMT-ASYNC_GRS";
    private final ExecutorService executorService = new ThreadPoolExecutor(0, 1, 120L, TimeUnit.SECONDS, new LinkedBlockingQueue<Runnable>(10), new CustomThreadFactory("PROJECT_MGMT-ASYNC_GRS"), (r, executor) -> LOGGER.warn("GrsExecutor has reach max request, discard new request!"));

    AsyncGrs(String cachePath, NetClient netClient) {
        super(cachePath, netClient);
    }

    @Override
    protected void refreshGrsCache(String serviceName, String key, String countryCode) {
        this.getGrsBeanFuture(serviceName, key, countryCode);
    }

    @Override
    protected ExecutorService getExecutorService() {
        return this.executorService;
    }
}

