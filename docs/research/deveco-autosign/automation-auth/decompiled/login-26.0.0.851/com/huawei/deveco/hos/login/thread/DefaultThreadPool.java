/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login.thread;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

public class DefaultThreadPool {
    private static final int THREADS = 10;
    private static final int CAPACITY = 100;
    private static final long KEEP_ALIVE_TIME = 0L;
    private static volatile ExecutorService executorService = new ThreadPoolExecutor(10, 10, 0L, TimeUnit.MILLISECONDS, new LinkedBlockingQueue<Runnable>(100));

    public static ExecutorService getExecutorService() {
        if (executorService.isShutdown()) {
            executorService = new ThreadPoolExecutor(10, 10, 0L, TimeUnit.MILLISECONDS, new LinkedBlockingQueue<Runnable>(100));
        }
        return executorService;
    }
}

