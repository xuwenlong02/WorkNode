/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.bytedeco.ffmpeg.avcodec.AVPacket
 *  org.bytedeco.javacpp.BytePointer
 *  org.bytedeco.javacpp.Pointer
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.VisibleForTesting
 */
package com.android.tools.idea.streaming.device;

import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.Point;
import java.awt.color.ColorSpace;
import java.awt.image.BufferedImage;
import java.awt.image.DirectColorModel;
import java.nio.ByteBuffer;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.bytedeco.ffmpeg.avcodec.AVPacket;
import org.bytedeco.javacpp.BytePointer;
import org.bytedeco.javacpp.Pointer;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.VisibleForTesting;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000@\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\b\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0015\n\u0000\n\u0002\u0018\u0002\n\u0000\u001a\u0014\u0010\u0000\u001a\u00020\u0001*\u00020\u00022\u0006\u0010\u0003\u001a\u00020\u0004H\u0002\u001a\f\u0010\u0005\u001a\u00020\u0006*\u00020\u0007H\u0002\u001a\u0014\u0010\b\u001a\u00020\t*\u00020\n2\u0006\u0010\u000b\u001a\u00020\fH\u0002\"\u000e\u0010\r\u001a\u00020\u0004X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u000e\u001a\u00020\u0004X\u0082T\u00a2\u0006\u0002\n\u0000\"\u001e\u0010\u000f\u001a\u00020\u00048\u0000@\u0000X\u0081\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0010\u0010\u0011\"\u0004\b\u0012\u0010\u0013\"\u000e\u0010\u0014\u001a\u00020\u0015X\u0082\u0004\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0016\u001a\u00020\u0017X\u0082\u0004\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0018\u001a\u00020\u0019X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u001a"}, d2={"asByteBufferOfSize", "Ljava/nio/ByteBuffer;", "Lorg/bytedeco/javacpp/Pointer;", "size", "", "toDebugString", "", "Lorg/bytedeco/ffmpeg/avcodec/AVPacket;", "fill", "", "Ljava/awt/image/BufferedImage;", "color", "Ljava/awt/Color;", "CHANNEL_HEADER_LENGTH", "MAX_VIDEO_PACKET_SIZE", "BIT_RATE_STABILITY_FRAME_COUNT", "getBIT_RATE_STABILITY_FRAME_COUNT", "()I", "setBIT_RATE_STABILITY_FRAME_COUNT", "(I)V", "ZERO_POINT", "Ljava/awt/Point;", "SAMPLE_MODEL_BIT_MASKS", "", "COLOR_MODEL", "Ljava/awt/image/DirectColorModel;", "intellij.android.streaming"})
@SourceDebugExtension(value={"SMAP\nVideoDecoder.kt\nKotlin\n*S Kotlin\n*F\n+ 1 VideoDecoder.kt\ncom/android/tools/idea/streaming/device/VideoDecoderKt\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,691:1\n1#2:692\n*E\n"})
public final class VideoDecoderKt {
    private static final int CHANNEL_HEADER_LENGTH = 20;
    private static final int MAX_VIDEO_PACKET_SIZE = 0x1000000;
    @VisibleForTesting
    private static int BIT_RATE_STABILITY_FRAME_COUNT = 1000;
    @NotNull
    private static final Point ZERO_POINT = new Point();
    @NotNull
    private static final int[] SAMPLE_MODEL_BIT_MASKS;
    @NotNull
    private static final DirectColorModel COLOR_MODEL;

    private static final ByteBuffer asByteBufferOfSize(Pointer $this$asByteBufferOfSize, int size) {
        BytePointer bytePointer;
        BytePointer $this$asByteBufferOfSize_u24lambda_u240 = bytePointer = new BytePointer($this$asByteBufferOfSize);
        boolean bl = false;
        $this$asByteBufferOfSize_u24lambda_u240.capacity((long)size);
        ByteBuffer byteBuffer = bytePointer.asByteBuffer();
        Intrinsics.checkNotNullExpressionValue((Object)byteBuffer, (String)"asByteBuffer(...)");
        return byteBuffer;
    }

    private static final String toDebugString(AVPacket $this$toDebugString) {
        return "packet size=" + $this$toDebugString.size() + ", flags=0x" + Integer.toHexString($this$toDebugString.flags()) + " pts=0x" + Long.toHexString($this$toDebugString.pts()) + " dts=" + Long.toHexString($this$toDebugString.dts());
    }

    private static final void fill(BufferedImage $this$fill, Color color) {
        Graphics2D g = $this$fill.createGraphics();
        g.setColor(color);
        g.fillRect(0, 0, $this$fill.getWidth(), $this$fill.getHeight());
        g.dispose();
    }

    public static final int getBIT_RATE_STABILITY_FRAME_COUNT() {
        return BIT_RATE_STABILITY_FRAME_COUNT;
    }

    public static final void setBIT_RATE_STABILITY_FRAME_COUNT(int n) {
        BIT_RATE_STABILITY_FRAME_COUNT = n;
    }

    public static final /* synthetic */ ByteBuffer access$asByteBufferOfSize(Pointer $receiver, int size) {
        return VideoDecoderKt.asByteBufferOfSize($receiver, size);
    }

    public static final /* synthetic */ String access$toDebugString(AVPacket $receiver) {
        return VideoDecoderKt.toDebugString($receiver);
    }

    public static final /* synthetic */ void access$fill(BufferedImage $receiver, Color color) {
        VideoDecoderKt.fill($receiver, color);
    }

    public static final /* synthetic */ int[] access$getSAMPLE_MODEL_BIT_MASKS$p() {
        return SAMPLE_MODEL_BIT_MASKS;
    }

    public static final /* synthetic */ Point access$getZERO_POINT$p() {
        return ZERO_POINT;
    }

    public static final /* synthetic */ DirectColorModel access$getCOLOR_MODEL$p() {
        return COLOR_MODEL;
    }

    static {
        int[] nArray = new int[]{0xFF0000, 65280, 255, -16777216};
        SAMPLE_MODEL_BIT_MASKS = nArray;
        COLOR_MODEL = new DirectColorModel(ColorSpace.getInstance(1000), 32, 0xFF0000, 65280, 255, -16777216, false, 3);
    }
}

