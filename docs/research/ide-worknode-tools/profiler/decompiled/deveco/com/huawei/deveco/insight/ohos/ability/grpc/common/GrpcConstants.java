/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.insight.ohos.ability.grpc.common;

public class GrpcConstants {
    public static final int TIMEOUT_SECOND = 30;
    public static final int MIN_PORT = 10001;
    public static final int MAX_PORT = 11001;
    public static final int DEVICE_PORT = 50051;
    public static final int BUFFER_PAGES = 16384;
    public static final int KEEP_SESSION_TIME = 60000;
    public static final int KEEP_SESSION_REQUEST_INTERVAL = 10000;
    public static final int FETCH_DATA_INTERVAL = 50;
    public static final int HANDLE_EVENT_INTERVAL = 50;
    public static final int SYNC_TIME_INTERVAL = 600000;
    public static final String TRACE_FILE_PATH = "/data/local/tmp/trace_%s.htrace";
    public static final String CPU_PLUGIN_NAME = "cpu-plugin";
    public static final String MEM_PLUGIN_NAME = "memory-plugin";
    public static final String FPS_PLUGIN_NAME = "hidump-plugin";
    public static final String NATIVE_HOOK_PLUGIN_NAME = "nativehook";
    public static final String FTRACE_PLUGIN_NAME = "ftrace-plugin";
    public static final String ENERGY_PLUGIN_NAME = "xpower-plugin";
    public static final String GPU_PLUGIN_NAME = "gpu-plugin";
    public static final String NETWORK_PROFILER_NAME = "network-profiler";
    public static final String NETWORK_PLUGIN_NAME = "network-plugin";
    public static final Integer MAX_CACHE_SIZE = 20;
    public static final int MAX_INBOUND_MESSAGE_SIZE = 1048576000;
    public static final Integer MAX_SAVE_DB_SIZE = 10;
    public static final String GRPC_LOG_PREFIX = "io.grpc";

    public static enum SessionMode {
        ONLINE,
        OFFLINE;

    }
}

