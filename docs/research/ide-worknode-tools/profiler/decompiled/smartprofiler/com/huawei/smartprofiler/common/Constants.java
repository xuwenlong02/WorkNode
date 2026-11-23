/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.smartprofiler.common;

public class Constants {
    public static final String PATH_JOINER = "/";
    public static final boolean DEBUG_MODE = false;
    public static final String PACKAGE_ROOT_NAME = "com.huawei.smartprofiler";
    public static final String PACKAGE_ROOT_PATH = "com/huawei/smartprofiler";
    public static final String CONTROLLER_ROOT_PATH = "com/huawei/smartprofiler/controller";
    public static final String JAR_URL_SEPARATOR = "!/";
    public static final int MS_TO_NS = 1000000;

    public static final class RequestKey {
        public static final String HDC_DEVICE_PROCESS = "hdc.deviceProcess";
        public static final String PROFILER_CONFIG = "profiler.config";
        public static final String TRACE_EVENT = "trace.userEvent";
        public static final String TRACE_ARKUI = "trace.arkUi";
        public static final String TRACE_USEREVENT = "trace.userEvent";
        public static final String TRACE_COMMON = "trace.common";
        public static final String TRACE_FRAME = "trace.frame";
        public static final String TRACE_LAUNCH = "trace.launch";
        public static final String DFX_MEMORY = "dfx.memory";
        public static final String TRACE_CPU = "trace.cpu";
        public static final String TRACE_USERTRACE = "trace.userTrace";
        public static final String TRACE_ARKWEB = "trace.arkWeb";
        public static final String TRACE_CONCURRENCY = "trace.concurrency";
        public static final String ARK_CONNECT = "ark.connect";
        public static final String ARK_PROFILER = "ark.profiler";
        public static final String FRAME_COMMAND = "frame.command";
        public static final String HDC_COMMAND = "hdc.command";
        public static final String SESSION = "session";
        public static final String DFX_HIPROFILER = "dfx.hiprofiler";
        public static final String ARK_HEAPUSAGE = "ark.heapUsage";
        public static final String ARK_HEAPSNAPSHOT = "ark.heapSnapshot";
        public static final String DFX_HANDLE_HIPERF = "dfx.handleHiPerf";
        public static final String GPU_COMMAND = "gpu.command";
        public static final String HDC_HISYSEVENT = "hdc.hiSysEvent";
        public static final String ARKUI_STATE = "arkUi.state";
        public static final String COMMON_PLATFORM = "common.platform";
        public static final String COMMON_UTIL = "common.util";
        public static final String DFX_NATIVEHOOK = "dfx.nativeHook";
    }

    public static final class FilePath {
        public static final String HTRACE_SUFFIX = ".htrace";
        public static final String INSIGHT_TMP = ".insight";
    }

    public static final class ActionType {
        public static final String START = "start";
        public static final String STOP = "stop";
    }

    public static final class URL {
        public static final String SCHEME_NAME = "http";
        public static final String URL_PREFIX = "http://";
        public static final String DOMAIN_NAME = "localhost";
        public static final String URL_PREFIX_ORIGIN = "http://localhost/";
        public static final String HOME_PAGE = "http://localhost/index.html";
        public static final String RESOURCE_DIR = "frontend";
        public static final String SMART_PROFILER_PREFIX = "smartprofiler";
        public static final String SMART_PROFILER_URL = "http://localhost/smartprofiler";
        public static final String SMART_PROFILER_DEBUG_PORT = "5173";
        public static final String SMART_PROFILER_DEBUG_ORIGIN = "http://localhost:5173";
        public static final String SMART_PROFILER_DEBUG_URL = "http://localhost:5173/index.html";
        public static final String CHAT_URL_PREFIX = "v1";
        public static final String CHAT_URL = "http://localhost/v1";
        public static final String CHAT_PATH = "/v1/chat/completions";
    }
}

