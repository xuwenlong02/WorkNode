/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.utils.Base128InputStream
 *  com.android.utils.Base128OutputStream
 *  kotlin.Metadata
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.tools.idea.streaming.device;

import com.android.tools.idea.streaming.device.ControlMessage;
import com.android.utils.Base128InputStream;
import com.android.utils.Base128OutputStream;
import kotlin.Metadata;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00004\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0002\b\u0005\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0000\n\u0002\b\u0003\b\u0080\b\u0018\u0000 \u00152\u00020\u0001:\u0001\u0015B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u0010\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000bH\u0016J\n\u0010\f\u001a\u00020\rH\u0096\u0080\u0004J\t\u0010\u000e\u001a\u00020\u0003H\u00c6\u0003J\u0013\u0010\u000f\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\u0010\u001a\u00020\u00112\b\u0010\u0012\u001a\u0004\u0018\u00010\u0013H\u00d6\u0083\u0004J\n\u0010\u0014\u001a\u00020\u0003H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007\u00a8\u0006\u0016"}, d2={"Lcom/android/tools/idea/streaming/device/SetDeviceOrientationMessage;", "Lcom/android/tools/idea/streaming/device/ControlMessage;", "orientation", "", "<init>", "(I)V", "getOrientation", "()I", "serialize", "", "stream", "Lcom/android/utils/Base128OutputStream;", "toString", "", "component1", "copy", "equals", "", "other", "", "hashCode", "Companion", "intellij.android.streaming"})
public final class SetDeviceOrientationMessage
extends ControlMessage {
    @NotNull
    public static final Companion Companion = new Companion(null);
    private final int orientation;
    public static final int TYPE = 4;

    public SetDeviceOrientationMessage(int orientation) {
        super(4, null);
        this.orientation = orientation;
    }

    public final int getOrientation() {
        return this.orientation;
    }

    @Override
    public void serialize(@NotNull Base128OutputStream stream) {
        Intrinsics.checkNotNullParameter((Object)stream, (String)"stream");
        super.serialize(stream);
        stream.writeInt(this.orientation);
    }

    @Override
    @NotNull
    public String toString() {
        return "SetDeviceOrientationMessage(orientation=" + this.orientation + ")";
    }

    public final int component1() {
        return this.orientation;
    }

    @NotNull
    public final SetDeviceOrientationMessage copy(int orientation) {
        return new SetDeviceOrientationMessage(orientation);
    }

    public static /* synthetic */ SetDeviceOrientationMessage copy$default(SetDeviceOrientationMessage setDeviceOrientationMessage, int n, int n2, Object object) {
        if ((n2 & 1) != 0) {
            n = setDeviceOrientationMessage.orientation;
        }
        return setDeviceOrientationMessage.copy(n);
    }

    @Override
    public int hashCode() {
        return Integer.hashCode(this.orientation);
    }

    @Override
    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof SetDeviceOrientationMessage)) {
            return false;
        }
        SetDeviceOrientationMessage setDeviceOrientationMessage = (SetDeviceOrientationMessage)other;
        return this.orientation == setDeviceOrientationMessage.orientation;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0010\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\n"}, d2={"Lcom/android/tools/idea/streaming/device/SetDeviceOrientationMessage$Companion;", "Lcom/android/tools/idea/streaming/device/ControlMessage$Deserializer;", "<init>", "()V", "TYPE", "", "deserialize", "Lcom/android/tools/idea/streaming/device/SetDeviceOrientationMessage;", "stream", "Lcom/android/utils/Base128InputStream;", "intellij.android.streaming"})
    public static final class Companion
    implements ControlMessage.Deserializer {
        private Companion() {
        }

        @Override
        @NotNull
        public SetDeviceOrientationMessage deserialize(@NotNull Base128InputStream stream) {
            Intrinsics.checkNotNullParameter((Object)stream, (String)"stream");
            int orientation = stream.readInt();
            return new SetDeviceOrientationMessage(orientation);
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}

