/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.ProfilerException
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.insight.ohos.ability.trace;

import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.model.bo.trace.TraceFileHeader;
import java.io.Closeable;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.channels.FileChannel;
import java.util.Optional;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class TraceFileParser
implements Closeable {
    @Generated
    private static final Logger LOGGER = LoggerFactory.getLogger(TraceFileParser.class);
    private static final int HEADER_BYTE_LENGTH = 1024;
    private static final int MAX_READ_SIZE = 1024;
    private static final int SEGMENT_SIZE_BYTE_LENGTH = 4;
    private final RandomAccessFile accessFile;
    private final FileChannel channel;
    private long nextPluginPos;
    private long curPluginSegmentSize;

    private TraceFileParser(RandomAccessFile accessFile, FileChannel channel) {
        this.accessFile = accessFile;
        this.channel = channel;
    }

    public static TraceFileParser open(String filePath) throws IOException {
        RandomAccessFile newAccessFile = null;
        try {
            newAccessFile = new RandomAccessFile(filePath, "r");
        }
        catch (FileNotFoundException e) {
            LOGGER.warn("open trace file error:{}.", (Object)filePath);
            throw new IOException("open file error.");
        }
        FileChannel newChannel = newAccessFile.getChannel();
        return new TraceFileParser(newAccessFile, newChannel);
    }

    public Optional<TraceFileHeader> nextPluginHeader() throws IOException {
        ByteBuffer headerBuffer = ByteBuffer.allocate(1024);
        int readSize = this.channel.read(headerBuffer, this.nextPluginPos);
        if (readSize == -1) {
            return Optional.empty();
        }
        if (readSize != 1024) {
            LOGGER.warn("Read plugin header error.");
            throw new IOException("Read file error.");
        }
        this.channel.position(this.nextPluginPos + 1024L);
        TraceFileHeader header = this.parseHeader(headerBuffer);
        this.nextPluginPos += header.getLength();
        this.curPluginSegmentSize = header.getSegmentSize();
        return Optional.of(header);
    }

    private TraceFileHeader parseHeader(ByteBuffer buffer) {
        this.switchReadMode(buffer);
        return TraceFileHeader.builder().magic(buffer.getLong()).length(buffer.getLong()).version(buffer.getInt()).segmentSize(buffer.getInt()).sha(this.readBytes(buffer, 32)).dataType(buffer.getInt()).bootTime(buffer.getLong()).realtime(buffer.getLong()).realtimeCoarse(buffer.getLong()).monotonic(buffer.getLong()).monotonicCoarse(buffer.getLong()).monotonicRaw(buffer.getLong()).pluginName(this.readBytes(buffer, 128)).pluginVersion(this.readBytes(buffer, 8)).durationNs(buffer.getLong()).build();
    }

    public Optional<CommonTypes.ProfilerPluginData> nextSegmentData() throws IOException {
        if (this.curPluginSegmentSize == 0L || this.channel.position() >= this.nextPluginPos) {
            return Optional.empty();
        }
        ByteBuffer segmentSizeBuffer = ByteBuffer.allocate(4);
        int readSize = this.channel.read(segmentSizeBuffer);
        if (readSize != 4) {
            LOGGER.warn("Read plugin data error.");
            throw new IOException("Read file error.");
        }
        this.switchReadMode(segmentSizeBuffer);
        int segmentSize = segmentSizeBuffer.getInt();
        ByteBuffer pluginDataSegmentBuffer = ByteBuffer.allocate(segmentSize);
        this.channel.read(pluginDataSegmentBuffer);
        this.switchReadMode(pluginDataSegmentBuffer);
        byte[] pluginDataSegmentBytes = new byte[segmentSize];
        if (!pluginDataSegmentBuffer.hasRemaining()) {
            LOGGER.warn("Read buffer has no remaining.");
            return Optional.empty();
        }
        pluginDataSegmentBuffer.get(pluginDataSegmentBytes);
        return Optional.ofNullable(CommonTypes.ProfilerPluginData.parseFrom(pluginDataSegmentBytes));
    }

    private byte[] readBytes(ByteBuffer buffer, int size) {
        if (size > 1024) {
            LOGGER.warn("size is {}, is more than {}", (Object)size, (Object)1024);
            throw new ProfilerException(ProfilerError.SERVER_INTERNAL_ERROR);
        }
        byte[] bytes = new byte[size];
        buffer.get(bytes, 0, size);
        return bytes;
    }

    private void switchReadMode(ByteBuffer buffer) {
        buffer.flip();
        buffer.order(ByteOrder.LITTLE_ENDIAN);
    }

    @Override
    public void close() throws IOException {
        if (this.channel != null && this.channel.isOpen()) {
            this.channel.close();
        }
        if (this.accessFile != null) {
            this.accessFile.close();
        }
    }
}

