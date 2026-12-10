/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.idea.streaming.device;

import com.android.tools.idea.streaming.device.DeviceClient;
import com.android.tools.idea.streaming.device.ExecutionSerializer;
import com.intellij.openapi.diagnostic.Logger;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u00000\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0004\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u0005\n\u0002\b\u000b\n\u0002\u0010\t\n\u0002\b\u0007\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0002\u001a\u00020\u0001X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0003\u001a\u00020\u0001X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0004\u001a\u00020\u0001X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0005\u001a\u00020\u0006X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0007\u001a\u00020\bX\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\t\u001a\u00020\bX\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\n\u001a\u00020\bX\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u000b\u001a\u00020\u0006X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\f\u001a\u00020\u0006X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\r\u001a\u00020\u0006X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u000e\u001a\u00020\u0006X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u000f\u001a\u00020\u0006X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0010\u001a\u00020\u0006X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0011\u001a\u00020\u0006X\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0012\u001a\u00020\u0006X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0013\u001a\u00020\u0014X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0015\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0016\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0017\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0018\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0019\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u001a\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u0013\u0010\u001b\u001a\u00070\u001c\u00a2\u0006\u0002\b\u001dX\u0082\u0004\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u001e\u001a\u00020\u001fX\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006 "}, d2={"SCREEN_SHARING_AGENT_JAR_NAME", "", "SCREEN_SHARING_AGENT_SO_NAME", "SCREEN_SHARING_AGENT_SOURCE_PATH", "DEVICE_PATH_BASE", "MAX_BIT_RATE_EMULATOR", "", "VIDEO_CHANNEL_MARKER", "", "AUDIO_CHANNEL_MARKER", "CONTROL_CHANNEL_MARKER", "START_VIDEO_STREAM", "TURN_OFF_DISPLAY_WHILE_MIRRORING", "STREAM_AUDIO", "USE_UINPUT", "DEVICE_IS_XR", "UNICODE_TYPING", "TRACE_CLIPBOARD_SYNCHRONIZATION", "MAX_TOTAL_AGENT_MESSAGE_LENGTH", "MAX_ERROR_MESSAGE_AGE_MILLIS", "", "CRASH_REPORT_TYPE", "REPORT_FIELD_EXIT_CODE", "REPORT_FIELD_RUN_DURATION_MILLIS", "REPORT_FIELD_AGENT_MESSAGES", "REPORT_FIELD_DEVICE", "NOTIFICATION_PREFIX", "logger", "Lcom/intellij/openapi/diagnostic/Logger;", "Lorg/jetbrains/annotations/NotNull;", "pushSerializer", "Lcom/android/tools/idea/streaming/device/ExecutionSerializer;", "intellij.android.streaming"})
public final class DeviceClientKt {
    @NotNull
    public static final String SCREEN_SHARING_AGENT_JAR_NAME = "screen-sharing-agent.jar";
    @NotNull
    public static final String SCREEN_SHARING_AGENT_SO_NAME = "libscreen-sharing-agent.so";
    @NotNull
    public static final String SCREEN_SHARING_AGENT_SOURCE_PATH = "tools/adt/idea/streaming/screen-sharing-agent";
    @NotNull
    public static final String DEVICE_PATH_BASE = "/data/local/tmp/.studio";
    private static final int MAX_BIT_RATE_EMULATOR = 2000000;
    private static final byte VIDEO_CHANNEL_MARKER = 86;
    private static final byte AUDIO_CHANNEL_MARKER = 65;
    private static final byte CONTROL_CHANNEL_MARKER = 67;
    public static final int START_VIDEO_STREAM = 1;
    public static final int TURN_OFF_DISPLAY_WHILE_MIRRORING = 2;
    public static final int STREAM_AUDIO = 4;
    public static final int USE_UINPUT = 8;
    public static final int DEVICE_IS_XR = 16;
    public static final int UNICODE_TYPING = 32;
    public static final int TRACE_CLIPBOARD_SYNCHRONIZATION = 64;
    private static final int MAX_TOTAL_AGENT_MESSAGE_LENGTH = 10000;
    private static final long MAX_ERROR_MESSAGE_AGE_MILLIS = 1000L;
    @NotNull
    private static final String CRASH_REPORT_TYPE = "Screen Sharing Agent termination";
    @NotNull
    private static final String REPORT_FIELD_EXIT_CODE = "exitCode";
    @NotNull
    private static final String REPORT_FIELD_RUN_DURATION_MILLIS = "runDurationMillis";
    @NotNull
    private static final String REPORT_FIELD_AGENT_MESSAGES = "agentMessages";
    @NotNull
    private static final String REPORT_FIELD_DEVICE = "device";
    @NotNull
    private static final String NOTIFICATION_PREFIX = "NOTIFICATION ";
    @NotNull
    private static final Logger logger;
    @NotNull
    private static final ExecutionSerializer pushSerializer;

    public static final /* synthetic */ Logger access$getLogger$p() {
        return logger;
    }

    public static final /* synthetic */ ExecutionSerializer access$getPushSerializer$p() {
        return pushSerializer;
    }

    static {
        Logger logger = Logger.getInstance(DeviceClient.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        DeviceClientKt.logger = logger;
        pushSerializer = new ExecutionSerializer();
    }
}

