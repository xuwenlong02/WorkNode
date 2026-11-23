/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.protobuf.ByteString
 *  com.google.protobuf.InvalidProtocolBufferException
 *  com.huawei.deveco.insight.ohos.ability.database.EnergyDatabase
 *  com.huawei.deveco.insight.ohos.ability.database.NetworkDatabase
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.ProfilerException
 *  com.huawei.deveco.insight.ohos.common.enums.UnitKey
 *  com.huawei.deveco.insight.ohos.dao.NetworkDao
 *  com.huawei.deveco.insight.ohos.model.po.network.http.HttpHeaderAndResponsePo
 *  com.huawei.deveco.insight.ohos.model.po.network.http.HttpOriginalPo
 *  com.huawei.deveco.insight.ohos.model.po.network.http.HttpStageTimeConsumePo
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.insight.ohos.service.grpc.network;

import com.google.protobuf.ByteString;
import com.google.protobuf.InvalidProtocolBufferException;
import com.huawei.deveco.insight.ohos.ability.database.EnergyDatabase;
import com.huawei.deveco.insight.ohos.ability.database.NetworkDatabase;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.CommonTypes;
import com.huawei.deveco.insight.ohos.ability.grpc.protocol.NetworkProfilerEventOuterClass;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.enums.TLVTypeEnum;
import com.huawei.deveco.insight.ohos.common.enums.UnitKey;
import com.huawei.deveco.insight.ohos.dao.NetworkDao;
import com.huawei.deveco.insight.ohos.model.dto.network.http.HttpIndexAndVauleDto;
import com.huawei.deveco.insight.ohos.model.dto.network.http.HttpOriginalDto;
import com.huawei.deveco.insight.ohos.model.po.network.http.HttpHeaderAndResponsePo;
import com.huawei.deveco.insight.ohos.model.po.network.http.HttpOriginalPo;
import com.huawei.deveco.insight.ohos.model.po.network.http.HttpStageTimeConsumePo;
import com.huawei.deveco.insight.ohos.service.grpc.AbstractHiprofilerPluginService;
import com.huawei.deveco.insight.ohos.service.grpc.PluginBuffer;
import com.huawei.deveco.insight.ohos.service.grpc.PluginUnitKey;
import java.nio.ByteBuffer;
import java.nio.charset.Charset;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.concurrent.TimeUnit;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@PluginUnitKey(unitKey=UnitKey.NETWORK_PROFILER)
@PluginBuffer(name="network-profiler")
public class NetworkProfilerService
extends AbstractHiprofilerPluginService {
    @Generated
    private static final Logger LOGGER = LoggerFactory.getLogger(NetworkProfilerService.class);
    private static final int T_L_LENGTH = 8;
    private static final int INDEX_ERROR = -1;

    public NetworkProfilerService(String sessionId, String deviceKey) {
        super(sessionId, deviceKey);
    }

    @Override
    public boolean startInternal() {
        LOGGER.info("Start network profiler plugin, session id: {}.", (Object)this.sessionId);
        if (!NetworkDatabase.getInstance().initDatabase(this.sessionId)) {
            LOGGER.warn("Failed to init network table, session id: {}.", (Object)this.sessionId);
            return false;
        }
        Runnable task = () -> {
            CommonTypes.ProfilerPluginData pluginData;
            if (this.buffer == null) {
                return;
            }
            while (this.buffer.hasNext() && (pluginData = (CommonTypes.ProfilerPluginData)this.buffer.pop()) != null) {
                NetworkProfilerEventOuterClass.NetworkProfilerResult networkProfilerResult;
                try {
                    networkProfilerResult = NetworkProfilerEventOuterClass.NetworkProfilerResult.parseFrom(pluginData.getData());
                }
                catch (InvalidProtocolBufferException e) {
                    throw new ProfilerException(ProfilerError.PROTO_PARSING_ERROR, String.format("Failed to parse network profiler proto, error: %s", e.getMessage()));
                }
                ArrayList<HttpOriginalDto> httpOriginalDtoList = new ArrayList<HttpOriginalDto>();
                for (NetworkProfilerEventOuterClass.NetworkProfilerEvent networkProfilerEvent : networkProfilerResult.getNetworkEventList()) {
                    int pid = networkProfilerEvent.getPid();
                    int tid = networkProfilerEvent.getTid();
                    String threadName = this.parseThreadName(networkProfilerEvent.getThreadName()).orElse("thread");
                    Optional<HttpOriginalDto> httpOriginalDto = this.parseHttpData(this.sessionId, networkProfilerEvent.getPayload(), threadName, pid, tid);
                    httpOriginalDto.ifPresent(httpOriginalDtoList::add);
                }
                this.insertNetworkData(this.sessionId, httpOriginalDtoList);
            }
        };
        this.schedulePluginData(task, 50L, 50L, TimeUnit.MILLISECONDS);
        return true;
    }

    @Override
    public void stop() {
        LOGGER.info("Stop network profiler plugin, session id: {}.", (Object)this.sessionId);
        this.stopSchedulePluginData();
    }

    @Override
    public void clear() {
        LOGGER.info("Clear network profiler plugin data, session id: {}.", (Object)this.sessionId);
        super.clear();
        EnergyDatabase.getInstance().releaseDatabase(this.sessionId);
    }

    private Optional<String> parseThreadName(ByteString byteString) {
        if (byteString == null) {
            LOGGER.warn("parseHttpData, httpTlvData is null. sessionId:{}", (Object)this.sessionId);
            return Optional.empty();
        }
        return Optional.of(byteString.toStringUtf8());
    }

    public Optional<HttpOriginalDto> parseHttpData(String sessionId, ByteString httpTlvData, String threadName, int pid, int tid) {
        if (httpTlvData == null) {
            LOGGER.warn("parseHttpData, httpTlvData is null. sessionId:{}", (Object)sessionId);
            return Optional.empty();
        }
        HttpOriginalPo originalPO = new HttpOriginalPo();
        HttpHeaderAndResponsePo headerAndResponsePO = new HttpHeaderAndResponsePo();
        originalPO.setSessionId(sessionId);
        originalPO.setThreadName(threadName);
        originalPO.setTid(tid);
        originalPO.setPid(pid);
        headerAndResponsePO.setSessionId(sessionId);
        headerAndResponsePO.setThreadName(threadName);
        headerAndResponsePO.setTid(tid);
        headerAndResponsePO.setPid(pid);
        int index = 0;
        byte[] tlvData = httpTlvData.toByteArray();
        index = this.readRequestBeginTime(tlvData, index, originalPO).getAsInt();
        index = this.readDnsEndTime(tlvData, index, originalPO).getAsInt();
        index = this.readTcpConnectEndTime(tlvData, index, originalPO).getAsInt();
        index = this.readTlsHandshakeEndTime(tlvData, index, originalPO).getAsInt();
        index = this.readFirstSendTime(tlvData, index, originalPO).getAsInt();
        index = this.readFirstRecvTime(tlvData, index, originalPO).getAsInt();
        index = this.readRequestEndTime(tlvData, index, originalPO).getAsInt();
        index = this.readRequestId(tlvData, index, originalPO).getAsInt();
        index = this.readRequestUrl(tlvData, index, originalPO).getAsInt();
        index = this.readRequestMethod(tlvData, index, originalPO).getAsInt();
        index = this.readRequestHeader(tlvData, index, headerAndResponsePO).getAsInt();
        index = this.readResponseStatusCode(tlvData, index, originalPO).getAsInt();
        index = this.readResponseHeader(tlvData, index, headerAndResponsePO).getAsInt();
        index = this.readResponseEffectiveUrl(tlvData, index, originalPO).getAsInt();
        index = this.readResponseIpAddress(tlvData, index, originalPO).getAsInt();
        index = this.readResponseHttpVersion(tlvData, index, originalPO).getAsInt();
        index = this.readResponseReasonPhrase(tlvData, index, originalPO).getAsInt();
        this.readResponseBody(tlvData, index, headerAndResponsePO).getAsInt();
        headerAndResponsePO.setRequestId(originalPO.getRequestId());
        return Optional.of(new HttpOriginalDto(headerAndResponsePO, originalPO));
    }

    private void insertNetworkData(String sessionId, List<HttpOriginalDto> httpOriginalDtoList) {
        List<HttpOriginalPo> httpOriginalPoList = httpOriginalDtoList.stream().map(HttpOriginalDto::getOriginalPO).toList();
        int originalInsertNum = NetworkDao.getInstance().insertNetworkOriginal(sessionId, httpOriginalPoList);
        if (originalInsertNum != httpOriginalPoList.size()) {
            LOGGER.warn("Failed to insert network origin data. SessionId:{}, PB size: {}, insert size: {}", new Object[]{sessionId, httpOriginalPoList.size(), originalInsertNum});
        }
        List<HttpHeaderAndResponsePo> httpHeaderAndResponsePoList = httpOriginalDtoList.stream().map(HttpOriginalDto::getHeaderAndResponsePO).toList();
        int headerRespInsertNum = NetworkDao.getInstance().insertNetworkHeaderResp(sessionId, httpHeaderAndResponsePoList);
        if (headerRespInsertNum != httpHeaderAndResponsePoList.size()) {
            LOGGER.warn("Failed to insert network header & resp data. SessionId:{}, PB size: {}, insert size: {}", new Object[]{sessionId, httpOriginalDtoList.size(), headerRespInsertNum});
        }
        List<HttpStageTimeConsumePo> httpStageTimeConsumePOList = httpOriginalPoList.stream().map(this::getHttpStageTimeConsumePO).toList();
        int stageTimeInsertNum = NetworkDao.getInstance().insertNetworkTimeConsume(sessionId, httpStageTimeConsumePOList);
        if (stageTimeInsertNum != httpStageTimeConsumePOList.size()) {
            LOGGER.warn("Failed to insert network stage time consume data. SessionId:{}, PB size: {}, insert size: {}", new Object[]{sessionId, httpStageTimeConsumePOList.size(), stageTimeInsertNum});
        }
    }

    private HttpStageTimeConsumePo getHttpStageTimeConsumePO(HttpOriginalPo httpOriginalPO) {
        return HttpStageTimeConsumePo.builder().sessionId(httpOriginalPO.getSessionId()).pid(httpOriginalPO.getPid()).tid(httpOriginalPO.getTid()).threadName(httpOriginalPO.getThreadName()).requestId(httpOriginalPO.getRequestId()).requestBeginTime(httpOriginalPO.getRequestBeginTime()).dnsParseDuration(httpOriginalPO.getDnsEndTime() - httpOriginalPO.getRequestBeginTime()).tcpConnectDuration(httpOriginalPO.getTcpConnectEndTime() - httpOriginalPO.getDnsEndTime()).tlsHandshakeDuration(httpOriginalPO.getTlsHandshakeEndTime() - httpOriginalPO.getTcpConnectEndTime()).waitingForServerDuration(httpOriginalPO.getFirstRecvTime() - httpOriginalPO.getFirstSendTime()).receivingResponseDuration(httpOriginalPO.getRequestEndTime() - httpOriginalPO.getFirstRecvTime()).totalDuration(httpOriginalPO.getRequestEndTime() - httpOriginalPO.getRequestBeginTime()).requestUrl(httpOriginalPO.getRequestUrl()).requestMethod(httpOriginalPO.getRequestMethod()).responseStatusCode(httpOriginalPO.getResponseStatusCode()).responseEffectiveUrl(httpOriginalPO.getResponseEffectiveUrl()).responseIpAddress(httpOriginalPO.getResponseIpAddress()).responseHttpVersion(httpOriginalPO.getResponseHttpVersion()).responseReasonPhrase(httpOriginalPO.getResponseReasonPhrase()).build();
    }

    private Optional<HttpIndexAndVauleDto> readVaule(byte[] tlvData, int index) {
        if (index == -1) {
            LOGGER.warn("index data error, index:{}", (Object)index);
            return Optional.empty();
        }
        if (tlvData.length < index) {
            LOGGER.warn("read data error, length < index.");
            return Optional.empty();
        }
        int tag = this.readTlvTag(tlvData, index);
        int length = this.readTlvLength(tlvData, index + 4);
        Optional<Object> vaule = this.readTlvVaule(tlvData, index + 8, length, tag);
        return Optional.of(new HttpIndexAndVauleDto(index + 8 + length, vaule.get()));
    }

    private OptionalInt readRequestBeginTime(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            try {
                originalPO.setRequestBeginTime(NetworkProfilerService.getNanoTime(res));
                return OptionalInt.of(res.get().getIndex());
            }
            catch (ClassCastException e) {
                LOGGER.warn("set requestBeginTime error, vaule:{}", res.get().getVar());
            }
        }
        return OptionalInt.of(-1);
    }

    private static long getNanoTime(Optional<HttpIndexAndVauleDto> res) {
        long var = (Long)res.get().getVar();
        return TimeUnit.MICROSECONDS.toNanos(var);
    }

    private OptionalInt readDnsEndTime(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            try {
                originalPO.setDnsEndTime(NetworkProfilerService.getNanoTime(res));
                return OptionalInt.of(res.get().getIndex());
            }
            catch (ClassCastException e) {
                LOGGER.warn("set readDnsEndTime error, vaule:{}", res.get().getVar());
            }
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readTcpConnectEndTime(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            try {
                originalPO.setTcpConnectEndTime(NetworkProfilerService.getNanoTime(res));
                return OptionalInt.of(res.get().getIndex());
            }
            catch (ClassCastException e) {
                LOGGER.warn("set readTcpConnectEndTime error, vaule:{}", res.get().getVar());
            }
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readTlsHandshakeEndTime(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            try {
                originalPO.setTlsHandshakeEndTime(NetworkProfilerService.getNanoTime(res));
                return OptionalInt.of(res.get().getIndex());
            }
            catch (ClassCastException e) {
                LOGGER.warn("set readTlsHandshakeEndTime error, vaule:{}", res.get().getVar());
            }
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readFirstSendTime(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            try {
                originalPO.setFirstSendTime(NetworkProfilerService.getNanoTime(res));
                return OptionalInt.of(res.get().getIndex());
            }
            catch (ClassCastException e) {
                LOGGER.warn("set readFirstSendTime error, vaule:{}", res.get().getVar());
            }
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readFirstRecvTime(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            try {
                originalPO.setFirstRecvTime(NetworkProfilerService.getNanoTime(res));
                return OptionalInt.of(res.get().getIndex());
            }
            catch (ClassCastException e) {
                LOGGER.warn("set readFirstRecvTime error, vaule:{}", res.get().getVar());
            }
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readRequestEndTime(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            try {
                originalPO.setRequestEndTime(NetworkProfilerService.getNanoTime(res));
                return OptionalInt.of(res.get().getIndex());
            }
            catch (ClassCastException e) {
                LOGGER.warn("set readRequestEndTime error, vaule:{}", res.get().getVar());
            }
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readRequestId(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                originalPO.setRequestId((String)res.get().getVar());
            } else {
                LOGGER.warn("set readRequestId error, vaule:{}", res.get().getVar());
            }
            return OptionalInt.of(res.get().getIndex());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readRequestUrl(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                originalPO.setRequestUrl((String)res.get().getVar());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readRequestUrl error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readRequestMethod(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                originalPO.setRequestMethod((String)res.get().getVar());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readRequestMethod error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readRequestHeader(byte[] tlvData, int index, HttpHeaderAndResponsePo headerAndResPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                headerAndResPO.setRequestHeader((String)res.get().getVar());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readRequestHeader error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readResponseStatusCode(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof Integer) {
                originalPO.setResponseStatusCode(((Integer)res.get().getVar()).intValue());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readResponseStatusCode error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readResponseHeader(byte[] tlvData, int index, HttpHeaderAndResponsePo headerAndResPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                headerAndResPO.setResponseHeader((String)res.get().getVar());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readResponseStatusCode error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readResponseEffectiveUrl(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                originalPO.setResponseEffectiveUrl((String)res.get().getVar());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readResponseEffectiveUrl error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readResponseIpAddress(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                originalPO.setResponseIpAddress((String)res.get().getVar());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readResponseIpAddress error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readResponseHttpVersion(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                originalPO.setResponseHttpVersion((String)res.get().getVar());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readResponseHttpVersion error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readResponseReasonPhrase(byte[] tlvData, int index, HttpOriginalPo originalPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                originalPO.setResponseReasonPhrase((String)res.get().getVar());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readResponseReasonPhrase error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private OptionalInt readResponseBody(byte[] tlvData, int index, HttpHeaderAndResponsePo headerAndResPO) {
        Optional<HttpIndexAndVauleDto> res = this.readVaule(tlvData, index);
        if (res.isPresent()) {
            if (res.get().getVar() instanceof String) {
                headerAndResPO.setResponseBody((String)res.get().getVar());
                return OptionalInt.of(res.get().getIndex());
            }
            LOGGER.warn("set readResponseBody error, vaule:{}", res.get().getVar());
        }
        return OptionalInt.of(-1);
    }

    private Optional<Object> readTlvVaule(byte[] tlvData, int index, int length, int dataType) {
        if (dataType == TLVTypeEnum.U64.getValue()) {
            return Optional.of(this.bytesToLong(tlvData, index));
        }
        if (dataType == TLVTypeEnum.U32.getValue()) {
            return Optional.of(this.bytesToInt(tlvData, index));
        }
        if (dataType == TLVTypeEnum.STRING.getValue()) {
            return Optional.of(this.readStringVaule(tlvData, index, length).get());
        }
        return Optional.empty();
    }

    private long bytesToLong(byte[] tlvData, int index) {
        if (tlvData.length < index + 8) {
            return -1L;
        }
        byte[] temp = Arrays.copyOfRange(tlvData, index, index + 8);
        this.reverseByteArray(temp);
        ByteBuffer buffer = ByteBuffer.allocate(8);
        buffer.put(temp, 0, temp.length);
        buffer.flip();
        return buffer.getLong();
    }

    private void reverseByteArray(byte[] temp) {
        for (int i = 0; i < temp.length / 2; ++i) {
            byte swap = temp[i];
            temp[i] = temp[temp.length - 1 - i];
            temp[temp.length - 1 - i] = swap;
        }
    }

    private int bytesToInt(byte[] tlvData, int index) {
        if (tlvData.length < index + 4) {
            return -1;
        }
        byte[] temp = Arrays.copyOfRange(tlvData, index, index + 4);
        this.reverseByteArray(temp);
        ByteBuffer buffer = ByteBuffer.allocate(4);
        buffer.put(temp, 0, temp.length);
        buffer.flip();
        return buffer.getInt();
    }

    private Optional<String> readStringVaule(byte[] tlvData, int index, int length) {
        if (tlvData.length < index + length) {
            return Optional.empty();
        }
        byte[] temp = Arrays.copyOfRange(tlvData, index, index + length);
        ByteBuffer bb = ByteBuffer.allocate(length);
        bb.put(temp);
        bb.flip();
        Charset cs = Charset.forName("UTF-8");
        return Optional.of(cs.decode(bb).toString());
    }

    private int readTlvTag(byte[] tlvData, int index) {
        return this.byteArrayToInt(tlvData, index);
    }

    private int readTlvLength(byte[] tlvData, int index) {
        return this.byteArrayToInt(tlvData, index);
    }

    private int byteArrayToInt(byte[] tlvData, int index) {
        if (tlvData.length < index + 4) {
            return -1;
        }
        return tlvData[index + 0] & 0xFF | (tlvData[index + 1] & 0xFF) << 8 | (tlvData[index + 2] & 0xFF) << 16 | (tlvData[index + 3] & 0xFF) << 24;
    }
}

