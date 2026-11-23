/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.diagnostic.Logger
 *  org.bytedeco.ffmpeg.avcodec.AVCodec
 *  org.bytedeco.ffmpeg.avcodec.AVCodecContext
 *  org.bytedeco.ffmpeg.avcodec.AVCodecParserContext
 *  org.bytedeco.ffmpeg.avcodec.AVPacket
 *  org.bytedeco.ffmpeg.avutil.AVFrame
 *  org.bytedeco.ffmpeg.global.avcodec
 *  org.bytedeco.ffmpeg.global.avutil
 *  org.bytedeco.ffmpeg.global.swscale
 *  org.bytedeco.ffmpeg.swscale.SwsContext
 *  org.bytedeco.javacpp.BytePointer
 *  org.bytedeco.javacpp.DoublePointer
 *  org.bytedeco.javacpp.IntPointer
 *  org.bytedeco.javacpp.Pointer
 *  org.bytedeco.javacpp.PointerPointer
 */
package com.huawei.deveco.screenmirroring.common.util;

import com.huawei.deveco.screenmirroring.ui.component.VideoPanel;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.diagnostic.Logger;
import java.awt.image.BufferedImage;
import java.awt.image.DataBuffer;
import java.awt.image.DataBufferByte;
import java.nio.ByteBuffer;
import org.bytedeco.ffmpeg.avcodec.AVCodec;
import org.bytedeco.ffmpeg.avcodec.AVCodecContext;
import org.bytedeco.ffmpeg.avcodec.AVCodecParserContext;
import org.bytedeco.ffmpeg.avcodec.AVPacket;
import org.bytedeco.ffmpeg.avutil.AVFrame;
import org.bytedeco.ffmpeg.global.avcodec;
import org.bytedeco.ffmpeg.global.avutil;
import org.bytedeco.ffmpeg.global.swscale;
import org.bytedeco.ffmpeg.swscale.SwsContext;
import org.bytedeco.javacpp.BytePointer;
import org.bytedeco.javacpp.DoublePointer;
import org.bytedeco.javacpp.IntPointer;
import org.bytedeco.javacpp.Pointer;
import org.bytedeco.javacpp.PointerPointer;

public class DecodeUtil
implements Disposable {
    private static final Logger LOGGER = Logger.getInstance(DecodeUtil.class);
    private static final String TAG = "DecodeUtil";
    private static final int CODEC_ID = 27;
    private AVCodecContext pCodecCtx = null;
    private AVFrame pFrame = null;
    private AVFrame pFrameRGB;
    private AVCodecParserContext pCodecParserCtx = null;
    private AVPacket packet = null;
    private BufferedImage img;
    private volatile boolean hasSetSwsContext = false;
    private SwsContext swsContext;
    private volatile boolean hadBuffer = false;
    private volatile boolean hadScreenSizeChange = false;
    private final VideoPanel videoPanel;
    private boolean isDisposed = false;

    public DecodeUtil(VideoPanel videoPanel) {
        this.videoPanel = videoPanel;
        this.initH264Decoder();
    }

    public void decLoop(byte[] h264) {
        if (this.isDisposed) {
            return;
        }
        ByteBuffer data = this.prepareByteBuffer(h264);
        IntPointer pktSize = new IntPointer((long)this.packet.size());
        BytePointer tempBytePointer = new BytePointer();
        int curSize = h264.length;
        while (curSize > 0) {
            ParseResult parseResult = this.parseH264Data(data, curSize, tempBytePointer, pktSize);
            curSize = parseResult.remainingSize;
            if (!parseResult.hasPacket) continue;
            this.decodeAndDisplayFrames(parseResult);
            this.cleanupFrameResources();
            this.closeDataPointer(parseResult.dataPointer);
        }
        pktSize.close();
        avutil.av_free((Pointer)tempBytePointer);
        data.clear();
    }

    private ByteBuffer prepareByteBuffer(byte[] h264) {
        ByteBuffer data = ByteBuffer.allocate(h264.length);
        data.put(h264);
        return data;
    }

    public void dispose() {
        this.isDisposed = true;
        this.img = null;
    }

    private ParseResult parseH264Data(ByteBuffer data, int curSize, BytePointer tempBytePointer, IntPointer pktSize) {
        ByteBuffer tmpData = data;
        ParseResult result = new ParseResult();
        tmpData.flip();
        result.dataPointer = new BytePointer(tmpData);
        int len = avcodec.av_parser_parse2((AVCodecParserContext)this.pCodecParserCtx, (AVCodecContext)this.pCodecCtx, (BytePointer)tempBytePointer, (IntPointer)pktSize, (BytePointer)result.dataPointer, (int)curSize, (long)avutil.AV_NOPTS_VALUE, (long)avutil.AV_NOPTS_VALUE, (long)avutil.AV_NOPTS_VALUE);
        this.packet = this.packet.size(pktSize.get());
        tmpData.position(len);
        tmpData = tmpData.compact();
        result.remainingSize = curSize - len;
        boolean bl = result.hasPacket = pktSize.get() > 0;
        if (result.hasPacket) {
            this.packet = this.packet.data(tempBytePointer);
        }
        return result;
    }

    private void decodeAndDisplayFrames(ParseResult parseResult) {
        avcodec.avcodec_send_packet((AVCodecContext)this.pCodecCtx, (AVPacket)this.packet);
        while (avcodec.avcodec_receive_frame((AVCodecContext)this.pCodecCtx, (AVFrame)this.pFrame) == 0) {
            this.ensureBufferAllocated();
            this.checkAndHandleScreenSizeChange();
            this.performSwScaleConversion();
            this.updateVideoFrame();
        }
    }

    private void ensureBufferAllocated() {
        if (!this.hadBuffer) {
            this.pFrameRGB.format(3);
            this.pFrameRGB.width(this.pCodecCtx.width());
            this.pFrameRGB.height(this.pCodecCtx.height());
            avutil.av_image_alloc((PointerPointer)this.pFrameRGB.data(), (IntPointer)this.pFrameRGB.linesize(), (int)this.pFrameRGB.width(), (int)this.pFrameRGB.height(), (int)this.pFrameRGB.format(), (int)1);
            this.hadBuffer = true;
        }
    }

    private void checkAndHandleScreenSizeChange() {
        if (this.pFrameRGB.width() != this.pCodecCtx.width() || this.pFrameRGB.height() != this.pCodecCtx.height()) {
            this.hadScreenSizeChange = true;
        }
        if (this.hadScreenSizeChange) {
            this.reallocateFrameBuffer();
        }
    }

    private void reallocateFrameBuffer() {
        LOGGER.info("Reallocating frame buffer due to screen size change");
        if (this.pFrameRGB != null) {
            if (this.pFrameRGB.data() != null) {
                avutil.av_freep((Pointer)this.pFrameRGB.data());
            }
            avutil.av_frame_free((AVFrame)this.pFrameRGB);
        }
        this.pFrameRGB = avutil.av_frame_alloc();
        this.pFrameRGB.format(3);
        this.pFrameRGB.width(this.pCodecCtx.width());
        this.pFrameRGB.height(this.pCodecCtx.height());
        avutil.av_image_alloc((PointerPointer)this.pFrameRGB.data(), (IntPointer)this.pFrameRGB.linesize(), (int)this.pFrameRGB.width(), (int)this.pFrameRGB.height(), (int)this.pFrameRGB.format(), (int)1);
    }

    private void performSwScaleConversion() {
        this.setSwf();
        swscale.sws_scale((SwsContext)this.swsContext, (PointerPointer)this.pFrame.data(), (IntPointer)this.pFrame.linesize(), (int)0, (int)this.pFrame.height(), (PointerPointer)this.pFrameRGB.data(), (IntPointer)this.pFrameRGB.linesize());
    }

    private void updateVideoFrame() {
        this.setImg();
        DataBuffer buffer = this.img.getRaster().getDataBuffer();
        if (buffer instanceof DataBufferByte) {
            DataBufferByte bufferByte = (DataBufferByte)buffer;
            this.pFrameRGB.data(0).get(bufferByte.getData());
        }
        LOGGER.debug(String.format("Updating video frame, size: %s*%s", this.img.getWidth(), this.img.getHeight()));
        this.videoPanel.updateFrame(this.img);
        this.hadScreenSizeChange = false;
    }

    private void cleanupFrameResources() {
        avutil.av_frame_unref((AVFrame)this.pFrame);
        avcodec.av_packet_unref((AVPacket)this.packet);
    }

    private void closeDataPointer(BytePointer dataPointer) {
        if (dataPointer != null) {
            dataPointer.close();
        }
    }

    private boolean initH264Decoder() {
        LOGGER.info("begin init decoder");
        AVCodec pCodec = avcodec.avcodec_find_decoder((int)27);
        if (pCodec == null) {
            LOGGER.info("Codec not found");
            return false;
        }
        this.pCodecCtx = avcodec.avcodec_alloc_context3((AVCodec)pCodec);
        if (this.pCodecCtx == null) {
            LOGGER.info("Could not allocate video codec context");
            return false;
        }
        this.pCodecParserCtx = avcodec.av_parser_init((int)27);
        if (this.pCodecParserCtx == null) {
            LOGGER.info("Could not allocate video parser context");
            return false;
        }
        if (avcodec.avcodec_open2((AVCodecContext)this.pCodecCtx, (AVCodec)pCodec, (PointerPointer)null) < 0) {
            LOGGER.info("Could not open codec");
            return false;
        }
        this.pFrame = avutil.av_frame_alloc();
        this.pFrameRGB = avutil.av_frame_alloc();
        this.packet = avcodec.av_packet_alloc();
        avcodec.av_new_packet((AVPacket)this.packet, (int)3000);
        LOGGER.info("finish init decoder");
        return true;
    }

    private void setImg() {
        if (this.img == null || this.hadScreenSizeChange) {
            this.img = new BufferedImage(this.pFrameRGB.width(), this.pFrameRGB.height(), 5);
        }
    }

    private void setSwf() {
        if (this.hasSetSwsContext && !this.hadScreenSizeChange) {
            return;
        }
        if (this.hasSetSwsContext) {
            swscale.sws_freeContext((SwsContext)this.swsContext);
        }
        DoublePointer pointer = null;
        this.swsContext = swscale.sws_getCachedContext(null, (int)this.pCodecCtx.width(), (int)this.pCodecCtx.height(), (int)this.pCodecCtx.pix_fmt(), (int)this.pFrameRGB.width(), (int)this.pFrameRGB.height(), (int)this.pFrameRGB.format(), (int)1, null, null, pointer);
        this.hasSetSwsContext = true;
    }

    private static class ParseResult {
        BytePointer dataPointer;
        int remainingSize;
        boolean hasPacket;

        private ParseResult() {
        }
    }
}

