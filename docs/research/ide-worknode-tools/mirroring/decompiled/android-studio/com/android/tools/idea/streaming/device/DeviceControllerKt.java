/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  kotlin.Metadata
 *  kotlin.collections.SetsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.text.StringsKt
 */
package com.android.tools.idea.streaming.device;

import com.android.tools.idea.streaming.core.StreamingUtilsKt;
import com.android.tools.idea.streaming.device.DeviceController;
import com.android.tools.idea.streaming.device.DeviceState;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import java.util.Locale;
import java.util.Set;
import kotlin.Metadata;
import kotlin.collections.SetsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.text.StringsKt;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u00002\n\u0000\n\u0002\u0010\u000e\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\"\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0010\b\n\u0000\n\u0002\u0010\t\n\u0000\u001a\u001c\u0010\u000f\u001a\u00020\u0001*\u00020\u00012\u0006\u0010\u0010\u001a\u00020\u00012\u0006\u0010\u0011\u001a\u00020\u0001H\u0002\"\u0018\u0010\u0000\u001a\u00020\u0001*\u00020\u00028BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0003\u0010\u0004\"\u0019\u0010\u0005\u001a\u00070\u0006\u00a2\u0006\u0002\b\u00078BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b\b\u0010\t\"\u001e\u0010\n\u001a\b\u0012\u0004\u0012\u00020\f0\u000b*\u00020\u00028BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b\r\u0010\u000e\"\u000e\u0010\u0012\u001a\u00020\u0013X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0014\u001a\u00020\u0015X\u0082T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0016"}, d2={"adjustedName", "", "Lcom/android/tools/idea/streaming/device/DeviceState;", "getAdjustedName", "(Lcom/android/tools/idea/streaming/device/DeviceState;)Ljava/lang/String;", "logger", "Lcom/intellij/openapi/diagnostic/Logger;", "Lorg/jetbrains/annotations/NotNull;", "getLogger", "()Lcom/intellij/openapi/diagnostic/Logger;", "adjustedSystemProperties", "", "Lcom/android/tools/idea/streaming/device/DeviceState$Property;", "getAdjustedSystemProperties", "(Lcom/android/tools/idea/streaming/device/DeviceState;)Ljava/util/Set;", "replaceSuffix", "old", "new", "CONTROL_MSG_BUFFER_SIZE", "", "RESPONSE_TIMEOUT_SEC", "", "intellij.android.streaming"})
public final class DeviceControllerKt {
    private static final int CONTROL_MSG_BUFFER_SIZE = 4096;
    private static final long RESPONSE_TIMEOUT_SEC = 10L;

    private static final String getAdjustedName(DeviceState $this$adjustedName) {
        Object adjustedName = DeviceControllerKt.replaceSuffix($this$adjustedName.getName(), "_STATE", "_MODE");
        switch (adjustedName) {
            case "CLOSE": {
                Object object = "CLOSED";
                break;
            }
            case "OPENED": {
                Object object = "OPEN";
                break;
            }
            case "HALF_FOLDED": {
                Object object = "HALF_CLOSED";
                break;
            }
            case "HALF_OPENED": {
                Object object = "HALF_OPEN";
                break;
            }
            case "CONCURRENT_INNER_DEFAULT": 
            case "DUAL": {
                Object object = "DUAL_DISPLAY_MODE";
                break;
            }
            case "REAR_DUAL": 
            case "CONCURRENT_OUTER_DEFAULT": {
                Object object = "REAR_DUAL_MODE";
                break;
            }
            default: {
                Object object = adjustedName = adjustedName;
            }
        }
        if (StringsKt.startsWith$default((String)adjustedName, (String)"HALF_", (boolean)false, (int)2, null)) {
            String string = ((String)adjustedName).substring(5);
            Intrinsics.checkNotNullExpressionValue((Object)string, (String)"substring(...)");
            adjustedName = "HALF-" + string;
        }
        String string = StringsKt.replace$default((String)adjustedName, (char)'_', (char)' ', (boolean)false, (int)4, null).toLowerCase(Locale.ROOT);
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toLowerCase(...)");
        String string2 = StringUtil.toTitleCase((String)string);
        Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"toTitleCase(...)");
        return StreamingUtilsKt.htmlEscaped(string2);
    }

    private static final Logger getLogger() {
        Logger logger = Logger.getInstance(DeviceController.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        return logger;
    }

    private static final Set<DeviceState.Property> getAdjustedSystemProperties(DeviceState $this$adjustedSystemProperties) {
        return Intrinsics.areEqual((Object)$this$adjustedSystemProperties.getName(), (Object)"REAR_DUAL") ? SetsKt.plus($this$adjustedSystemProperties.getSystemProperties(), (Object)((Object)DeviceState.Property.PROPERTY_POLICY_CANCEL_WHEN_REQUESTER_NOT_ON_TOP)) : $this$adjustedSystemProperties.getSystemProperties();
    }

    private static final String replaceSuffix(String $this$replaceSuffix, String old, String string) {
        Object object;
        if (StringsKt.endsWith$default((String)$this$replaceSuffix, (String)old, (boolean)false, (int)2, null)) {
            String string2 = $this$replaceSuffix.substring(0, $this$replaceSuffix.length() - old.length());
            Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"substring(...)");
            object = string2 + string;
        } else {
            object = $this$replaceSuffix;
        }
        return object;
    }

    public static final /* synthetic */ Logger access$getLogger() {
        return DeviceControllerKt.getLogger();
    }

    public static final /* synthetic */ String access$getAdjustedName(DeviceState $receiver) {
        return DeviceControllerKt.getAdjustedName($receiver);
    }

    public static final /* synthetic */ Set access$getAdjustedSystemProperties(DeviceState $receiver) {
        return DeviceControllerKt.getAdjustedSystemProperties($receiver);
    }
}

