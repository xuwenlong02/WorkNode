/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.utils.Base128InputStream
 *  com.android.utils.Base128InputStream$StreamFormatException
 *  com.android.utils.Base128OutputStream
 *  kotlin.Metadata
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.Reflection
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.tools.idea.streaming.device;

import com.android.tools.idea.streaming.device.ControlMessage;
import com.android.tools.idea.streaming.xr.XrEnvironment;
import com.android.utils.Base128InputStream;
import com.android.utils.Base128OutputStream;
import kotlin.Metadata;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.Reflection;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000:\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\b\u0080\b\u0018\u0000 \u00162\u00020\u0001:\u0001\u0016B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u0010\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000bH\u0016J\n\u0010\f\u001a\u00020\rH\u0096\u0080\u0004J\t\u0010\u000e\u001a\u00020\u0003H\u00c6\u0003J\u0013\u0010\u000f\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\u0010\u001a\u00020\u00112\b\u0010\u0012\u001a\u0004\u0018\u00010\u0013H\u00d6\u0083\u0004J\n\u0010\u0014\u001a\u00020\u0015H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007\u00a8\u0006\u0017"}, d2={"Lcom/android/tools/idea/streaming/device/XrSetEnvironmentMessage;", "Lcom/android/tools/idea/streaming/device/ControlMessage;", "environment", "Lcom/android/tools/idea/streaming/xr/XrEnvironment;", "<init>", "(Lcom/android/tools/idea/streaming/xr/XrEnvironment;)V", "getEnvironment", "()Lcom/android/tools/idea/streaming/xr/XrEnvironment;", "serialize", "", "stream", "Lcom/android/utils/Base128OutputStream;", "toString", "", "component1", "copy", "equals", "", "other", "", "hashCode", "", "Companion", "intellij.android.streaming"})
public final class XrSetEnvironmentMessage
extends ControlMessage {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final XrEnvironment environment;
    public static final int TYPE = 19;

    public XrSetEnvironmentMessage(@NotNull XrEnvironment environment) {
        Intrinsics.checkNotNullParameter((Object)((Object)environment), (String)"environment");
        super(19, null);
        this.environment = environment;
    }

    @NotNull
    public final XrEnvironment getEnvironment() {
        return this.environment;
    }

    @Override
    public void serialize(@NotNull Base128OutputStream stream) {
        Intrinsics.checkNotNullParameter((Object)stream, (String)"stream");
        super.serialize(stream);
        stream.writeEnum((Enum)this.environment);
    }

    @Override
    @NotNull
    public String toString() {
        return "XrSetEnvironmentMessage(environment = " + this.environment + ")";
    }

    @NotNull
    public final XrEnvironment component1() {
        return this.environment;
    }

    @NotNull
    public final XrSetEnvironmentMessage copy(@NotNull XrEnvironment environment) {
        Intrinsics.checkNotNullParameter((Object)((Object)environment), (String)"environment");
        return new XrSetEnvironmentMessage(environment);
    }

    public static /* synthetic */ XrSetEnvironmentMessage copy$default(XrSetEnvironmentMessage xrSetEnvironmentMessage, XrEnvironment xrEnvironment, int n, Object object) {
        if ((n & 1) != 0) {
            xrEnvironment = xrSetEnvironmentMessage.environment;
        }
        return xrSetEnvironmentMessage.copy(xrEnvironment);
    }

    @Override
    public int hashCode() {
        return this.environment.hashCode();
    }

    @Override
    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof XrSetEnvironmentMessage)) {
            return false;
        }
        XrSetEnvironmentMessage xrSetEnvironmentMessage = (XrSetEnvironmentMessage)other;
        return this.environment == xrSetEnvironmentMessage.environment;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0010\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\n"}, d2={"Lcom/android/tools/idea/streaming/device/XrSetEnvironmentMessage$Companion;", "Lcom/android/tools/idea/streaming/device/ControlMessage$Deserializer;", "<init>", "()V", "TYPE", "", "deserialize", "Lcom/android/tools/idea/streaming/device/XrSetEnvironmentMessage;", "stream", "Lcom/android/utils/Base128InputStream;", "intellij.android.streaming"})
    @SourceDebugExtension(value={"SMAP\nControlMessages.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ControlMessages.kt\ncom/android/tools/idea/streaming/device/XrSetEnvironmentMessage$Companion\n+ 2 Base128InputStream.kt\ncom/android/utils/Base128InputStream\n*L\n1#1,1155:1\n232#2,5:1156\n*S KotlinDebug\n*F\n+ 1 ControlMessages.kt\ncom/android/tools/idea/streaming/device/XrSetEnvironmentMessage$Companion\n*L\n588#1:1156,5\n*E\n"})
    public static final class Companion
    implements ControlMessage.Deserializer {
        private Companion() {
        }

        @Override
        @NotNull
        public XrSetEnvironmentMessage deserialize(@NotNull Base128InputStream stream) {
            Enum enum_;
            Intrinsics.checkNotNullParameter((Object)stream, (String)"stream");
            Base128InputStream this_$iv = stream;
            boolean $i$f$readEnum = false;
            int ordinal$iv = this_$iv.readInt();
            try {
                enum_ = XrEnvironment.values()[ordinal$iv];
            }
            catch (IndexOutOfBoundsException indexOutOfBoundsException) {
                throw new Base128InputStream.StreamFormatException("Invalid ordinal value " + ordinal$iv + " of enum " + Reflection.getOrCreateKotlinClass(XrEnvironment.class).getSimpleName());
            }
            XrEnvironment environment = (XrEnvironment)enum_;
            return new XrSetEnvironmentMessage(environment);
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}

