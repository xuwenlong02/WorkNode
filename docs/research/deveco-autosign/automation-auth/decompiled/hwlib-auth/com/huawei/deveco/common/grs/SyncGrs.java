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
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Future;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

class SyncGrs
extends AbstractGrs {
    private static final Logger LOGGER = LoggerFactory.getLogger(SyncGrs.class);
    private static final int TIMEOUT = 45;
    private static final String SYNC_GRS = "PROJECT_MGMT-SYNC_GRS";
    private final ExecutorService executorService = new ThreadPoolExecutor(0, 1, 0L, TimeUnit.SECONDS, new LinkedBlockingQueue<Runnable>(10), new CustomThreadFactory("PROJECT_MGMT-SYNC_GRS"), (r, executor) -> LOGGER.warn("GrsExecutor has reach max request, discard new request!"));

    SyncGrs(String cachePath, NetClient netClient) {
        super(cachePath, netClient);
    }

    @Override
    protected void refreshGrsCache(String serviceName, String key, String countryCode) {
        Future<?> future = this.getGrsBeanFuture(serviceName, key, countryCode);
        if (future != null) {
            try {
                future.get(45L, TimeUnit.SECONDS);
            }
            catch (InterruptedException | ExecutionException | TimeoutException e) {
                this.handleException(e);
            }
        }
    }

    @Override
    protected ExecutorService getExecutorService() {
        return this.executorService;
    }

    private void handleException(Exception exception) {
        if (exception instanceof InterruptedException) {
            LOGGER.warn("query grs bean interrupted!", (Throwable)exception);
        } else if (exception instanceof ExecutionException) {
            LOGGER.warn("query grs bean encounter executionException", (Throwable)exception);
        } else if (exception instanceof TimeoutException) {
            LOGGER.warn("query grs bean timeout!", (Throwable)exception);
        } else {
            LOGGER.warn("query grs bean encounter unknown exception!", (Throwable)exception);
        }
    }
}

