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

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000:\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0007\n\u0002\b\u0005\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\b\u0080\b\u0018\u0000 \u00162\u00020\u0001:\u0001\u0016B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u0010\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000bH\u0016J\n\u0010\f\u001a\u00020\rH\u0096\u0080\u0004J\t\u0010\u000e\u001a\u00020\u0003H\u00c6\u0003J\u0013\u0010\u000f\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\u0010\u001a\u00020\u00112\b\u0010\u0012\u001a\u0004\u0018\u00010\u0013H\u00d6\u0083\u0004J\n\u0010\u0014\u001a\u00020\u0015H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007\u00a8\u0006\u0017"}, d2={"Lcom/android/tools/idea/streaming/device/XrSetPassthroughCoefficientMessage;", "Lcom/android/tools/idea/streaming/device/ControlMessage;", "passthroughCoefficient", "", "<init>", "(F)V", "getPassthroughCoefficient", "()F", "serialize", "", "stream", "Lcom/android/utils/Base128OutputStream;", "toString", "", "component1", "copy", "equals", "", "other", "", "hashCode", "", "Companion", "intellij.android.streaming"})
public final class XrSetPassthroughCoefficientMessage
extends ControlMessage {
    @NotNull
    public static final Companion Companion = new Companion(null);
    private final float passthroughCoefficient;
    public static final int TYPE = 18;

    public XrSetPassthroughCoefficientMessage(float passthroughCoefficient) {
        super(18, null);
        this.passthroughCoefficient = passthroughCoefficient;
    }

    public final float getPassthroughCoefficient() {
        return this.passthroughCoefficient;
    }

    @Override
    public void serialize(@NotNull Base128OutputStream stream) {
        Intrinsics.checkNotNullParameter((Object)stream, (String)"stream");
        super.serialize(stream);
        stream.writeFloat(this.passthroughCoefficient);
    }

    @Override
    @NotNull
    public String toString() {
        return "XrSetPassthroughCoefficientMessage(passthroughCoefficient = " + this.passthroughCoefficient + ")";
    }

    public final float component1() {
        return this.passthroughCoefficient;
    }

    @NotNull
    public final XrSetPassthroughCoefficientMessage copy(float passthroughCoefficient) {
        return new XrSetPassthroughCoefficientMessage(passthroughCoefficient);
    }

    public static /* synthetic */ XrSetPassthroughCoefficientMessage copy$default(XrSetPassthroughCoefficientMessage xrSetPassthroughCoefficientMessage, float f, int n, Object object) {
        if ((n & 1) != 0) {
            f = xrSetPassthroughCoefficientMessage.passthroughCoefficient;
        }
        return xrSetPassthroughCoefficientMessage.copy(f);
    }

    @Override
    public int hashCode() {
        return Float.hashCode(this.passthroughCoefficient);
    }

    @Override
    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof XrSetPassthroughCoefficientMessage)) {
            return false;
        }
        XrSetPassthroughCoefficientMessage xrSetPassthroughCoefficientMessage = (XrSetPassthroughCoefficientMessage)other;
        return Float.compare(this.passthroughCoefficient, xrSetPassthroughCoefficientMessage.passthroughCoefficient) == 0;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0010\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\n"}, d2={"Lcom/android/tools/idea/streaming/device/XrSetPassthroughCoefficientMessage$Companion;", "Lcom/android/tools/idea/streaming/device/ControlMessage$Deserializer;", "<init>", "()V", "TYPE", "", "deserialize", "Lcom/android/tools/idea/streaming/device/XrSetPassthroughCoefficientMessage;", "stream", "Lcom/android/utils/Base128InputStream;", "intellij.android.streaming"})
    public static final class Companion
    implements ControlMessage.Deserializer {
        private Companion() {
        }

        @Override
        @NotNull
        public XrSetPassthroughCoefficientMessage deserialize(@NotNull Base128InputStream stream) {
            Intrinsics.checkNotNullParameter((Object)stream, (String)"stream");
            float passthroughCoefficient = stream.readFloat();
            return new XrSetPassthroughCoefficientMessage(passthroughCoefficient);
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}

