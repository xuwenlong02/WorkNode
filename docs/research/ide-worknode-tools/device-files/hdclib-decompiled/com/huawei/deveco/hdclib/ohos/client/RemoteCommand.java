/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.internal.DebugAttachDetector
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hdclib.ohos.client;

import com.huawei.deveco.hdclib.ohos.client.CallBackReceiver;
import com.huawei.deveco.hdclib.ohos.client.CanCancelReceiver;
import com.huawei.deveco.hdclib.ohos.dfx.ExceptionData;
import com.huawei.deveco.hdclib.ohos.dfx.HiLogCollectReceiver;
import com.huawei.deveco.hdclib.ohos.dfx.LogCollectUtil;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.hdclib.ohos.utils.ChannelHandShakeHelp;
import com.huawei.deveco.hdclib.ohos.utils.ChannelHelp;
import com.huawei.deveco.hdclib.ohos.utils.HdcUtil;
import com.huawei.deveco.hdclib.ohos.utils.TraceHelp;
import com.intellij.internal.DebugAttachDetector;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.channels.SocketChannel;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.SynchronousQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import org.apache.commons.lang3.StringUtils;

class RemoteCommand {
    private static final Logger LOG = Logger.getInstance(RemoteCommand.class);
    private static final String TAG = "RemoteCommand";
    private static final String SEPARATOR = "\n";
    private static final int ERROR_RESULT_STATE = -1;
    private static final int INT_BYTES_LENGTH = 4;
    private static final ThreadLocal<String> SPLIT_HILOGLINE_THREADLOCAL = new ThreadLocal();
    private static final int HI_LOG_COUNT = 3;
    private static final int COLLECT_TIME = 10000;
    private static final int DEFAULT_TIME_OUT = 3000;
    private static final String TIMEOUT_TEMPLATE = "executeRemoteCommand timed out after ";
    private static final String TIMEOUT_TEMPLATE_MS = "ms";
    private static Set<String> commands = ConcurrentHashMap.newKeySet();
    private static final int MAX_COUNT = 3;
    private static final AtomicInteger COUNT = new AtomicInteger(0);
    private static final ExecutorService EXECUTORSERVICE = new ThreadPoolExecutor(1, 1, 0L, TimeUnit.MILLISECONDS, new SynchronousQueue<Runnable>(), new ThreadPoolExecutor.DiscardPolicy());
    private static final Long MAX_TIME = Instant.parse("9999-12-31T23:59:59.999Z").toEpochMilli();
    private static final int MAX_BUFFER_MEMORY = 524288;
    private static final String TCP = "TCP";
    private static final String LOCAL_IP = "127.0.0.1";
    private static final String WIFI_VERIFY_MESSAGE = "HDC command timed out. Verify that the Wi\u2011Fi connection is stable.";
    private static volatile boolean isNotifiedWifiVerify = false;
    private HarmonyDebugConnector mHdc;
    private String mDevicesId;
    private volatile boolean isNeedExit;
    private ExecutorService mCachedThreadPool = Executors.newCachedThreadPool();
    private String connectType = "";

    protected RemoteCommand(HarmonyDebugConnector hdc, String connectKey) {
        this.mHdc = hdc;
        this.mDevicesId = connectKey;
        this.isNeedExit = false;
    }

    protected String sendRemoteCommand(String command, int timeOut) throws TimeoutException {
        SocketChannel socketChannel = this.tryRequest(command, timeOut, null, false);
        if (socketChannel == null) {
            TraceHelp.traceHdcCommandFail(command, "execute sendRemoteCommand exception");
            return "execute sendRemoteCommand exception";
        }
        return this.getIncomingData(command, 0, socketChannel, timeOut);
    }

    protected String sendRemoteCommandWithTime(String command, CallBackReceiver recv, int timeOut) {
        SocketChannel socketChannel = this.tryRequest(command, timeOut, recv, false);
        if (socketChannel == null) {
            TraceHelp.traceHdcCommandFail(command, "execute sendRemoteCommand exception");
            return "execute sendRemoteCommand exception";
        }
        this.threadToGetDataAndSend(command, socketChannel, recv);
        return "please check call back";
    }

    protected void sendRemoteCommandWithReceiver(String command, CanCancelReceiver receiver) {
        SocketChannel socketChannel = this.tryRequest(command, 0, receiver, false);
        if (socketChannel == null) {
            TraceHelp.traceHdcCommandFail(command, "execute sendRemoteCommand exception");
            return;
        }
        this.mCachedThreadPool.execute(() -> this.getCallbackDataAndSend(command, socketChannel, receiver));
    }

    protected void stopSend() {
        this.isNeedExit = true;
        this.mCachedThreadPool.shutdownNow();
    }

    protected String getFirstLine(String command, int timeOut) throws TimeoutException {
        SocketChannel socketChannel = this.tryRequest(command, timeOut, null, false);
        if (socketChannel == null) {
            TraceHelp.traceHdcCommandFail(command, "execute sendRemoteCommand exception");
            return "execute sendRemoteCommand exception";
        }
        return this.getIncomingData(command, 1, socketChannel, timeOut);
    }

    private SocketChannel tryRequest(String command, int timeOut, CallBackReceiver receiver, boolean isDFX) {
        SocketChannel socketChannel;
        if (command.isEmpty()) {
            return null;
        }
        if (this.mHdc == null) {
            return null;
        }
        try {
            ChannelHelp.HdcResponse ohos;
            socketChannel = SocketChannel.open(this.mHdc.getSocketAddress());
            socketChannel.socket().setTcpNoDelay(true);
            if (timeOut > 0) {
                this.detectTimeoutAndCloseSocket(command, socketChannel, timeOut, receiver, isDFX);
            }
            if ((ohos = this.getHeadResponse(socketChannel)) == null || !ohos.isOkay()) {
                socketChannel.close();
                return null;
            }
            this.sendHeadRequest(socketChannel, this.mDevicesId);
            this.sendRequest(socketChannel, command);
        }
        catch (IOException e) {
            LOG.info(String.format("RemoteCommand sendCommand %s", e.getMessage()));
            return null;
        }
        return socketChannel;
    }

    private void threadToGetDataAndSend(String command, SocketChannel socketChannel, CallBackReceiver recv) {
        this.mCachedThreadPool.execute(() -> {
            if (command.equals("shell hilog") || command.equals("shell hilog -v wrap") || command.equals("shell hilog -v long")) {
                this.getCallbackDataAndSend(command, socketChannel, recv);
            } else {
                this.getDataAndSend(command, socketChannel, recv);
            }
        });
    }

    private void sendRequest(SocketChannel socketChannel, String command) {
        try {
            ChannelHelp.write(socketChannel, ChannelHandShakeHelp.getCommandByte(command));
        }
        catch (IOException | TimeoutException error) {
            LOG.info(String.format("RemoteCommand sendRequest %s", error.getMessage()));
        }
    }

    private ChannelHelp.HdcResponse getHeadResponse(SocketChannel channel) {
        ChannelHelp.HdcResponse resp = null;
        try {
            resp = ChannelHelp.readHdcResponse(channel);
        }
        catch (IOException | TimeoutException error) {
            LOG.info(String.format("RemoteCommand getHeadResponse %s", error.getMessage()));
        }
        return resp;
    }

    private void sendHeadRequest(SocketChannel socketChannel, String connectKey) {
        try {
            ChannelHelp.write(socketChannel, ChannelHandShakeHelp.getHeadData(connectKey));
        }
        catch (IOException | TimeoutException error) {
            LOG.info(String.format("RemoteCommand sendHeadRequest %s", error.getMessage()));
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Loose catch block
     */
    private String getIncomingData(String command, int line, SocketChannel socketCh, int milliSecTimeout) throws TimeoutException {
        StringBuilder result;
        block14: {
            long start;
            block13: {
                String currentResult;
                start = Instant.now().toEpochMilli();
                result = new StringBuilder();
                do {
                    byte[] headSize;
                    String restSize;
                    this.checkTimeOut(start, milliSecTimeout, null);
                    if (!socketCh.isConnected() || (restSize = ChannelHelp.readServer(socketCh, headSize = new byte[4])).isEmpty()) break block13;
                    ByteBuffer buffer = ByteBuffer.wrap(headSize);
                    buffer.order(ByteOrder.BIG_ENDIAN);
                    if (buffer.remaining() < 4) {
                        LOG.warn("Not enough bytes in buffer to read an int");
                        break block13;
                    }
                    int size = buffer.getInt();
                    if (size > 524288) {
                        LOG.warn("Size is too large to fit into memory");
                        break block13;
                    }
                    result.append(ChannelHelp.readServer(socketCh, new byte[size], StandardCharsets.UTF_8));
                } while (line == 0 || (currentResult = result.toString()).length() - currentResult.replace(SEPARATOR, "").length() < line);
                result = new StringBuilder(this.getStartLines(currentResult, line));
            }
            try {
                socketCh.close();
            }
            catch (IOException e) {
                LOG.info(String.format("RemoteCommand getIncomingData socket close %s", e.getMessage()));
            }
            break block14;
            catch (IOException e) {
                try {
                    TraceHelp.traceHdcCommandFail(command, "IOException");
                    LOG.info(String.format("RemoteCommand getIncomingData %s", e.getMessage()));
                    this.checkTimeOut(start, milliSecTimeout, null);
                }
                catch (Throwable throwable) {
                    try {
                        socketCh.close();
                    }
                    catch (IOException e2) {
                        LOG.info(String.format("RemoteCommand getIncomingData socket close %s", e2.getMessage()));
                    }
                    throw throwable;
                }
                try {
                    socketCh.close();
                }
                catch (IOException e3) {
                    LOG.info(String.format("RemoteCommand getIncomingData socket close %s", e3.getMessage()));
                }
            }
        }
        String commandResult = result.toString().trim();
        TraceHelp.checkResult(command, commandResult);
        return commandResult;
    }

    private void checkTimeOut(long start, int milliSecTimeout, CallBackReceiver receiver) throws TimeoutException {
        if (milliSecTimeout > 0 && Instant.now().toEpochMilli() - start > (long)milliSecTimeout) {
            String failMessage = TIMEOUT_TEMPLATE + milliSecTimeout + TIMEOUT_TEMPLATE_MS;
            TimeoutException timeoutException = new TimeoutException(failMessage);
            if (receiver != null) {
                receiver.onThrowable(timeoutException);
            }
            throw timeoutException;
        }
    }

    private String getStartLines(String currentResult, int line) {
        String[] split = currentResult.split(SEPARATOR);
        StringBuilder result = new StringBuilder();
        for (int i = 0; i < split.length; ++i) {
            result.append(split[i]);
            if (i == line - 1) break;
            result.append(SEPARATOR);
        }
        return result.toString();
    }

    private void detectTimeoutAndCloseSocket(String command, SocketChannel socketCh, int milliSecTimeout, CallBackReceiver receiver, boolean isDFX) {
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            block11: {
                long start = Instant.now().toEpochMilli();
                while (socketCh.isConnected() && !this.isCancel(receiver)) {
                    this.checkTimeOut(start, milliSecTimeout, receiver);
                    HdcUtil.threadSleep(1L);
                }
                try {
                    socketCh.close();
                }
                catch (IOException ex) {
                    LOG.info(String.format("RemoteCommand closeSocketByTimeOut %s", ex.getMessage()));
                }
                break block11;
                catch (TimeoutException e) {
                    try {
                        EXECUTORSERVICE.execute(() -> this.dealTimeout(command, isDFX));
                        TraceHelp.traceHdcCommandFail(command, e.getMessage());
                        LOG.info(String.format("RemoteCommand closeSocketByTimeOut %s", e.getMessage()));
                    }
                    catch (Throwable throwable) {
                        try {
                            socketCh.close();
                        }
                        catch (IOException ex) {
                            LOG.info(String.format("RemoteCommand closeSocketByTimeOut %s", ex.getMessage()));
                        }
                        throw throwable;
                    }
                    try {
                        socketCh.close();
                    }
                    catch (IOException ex) {
                        LOG.info(String.format("RemoteCommand closeSocketByTimeOut %s", ex.getMessage()));
                    }
                }
            }
        });
    }

    private void dealTimeout(String command, boolean isDFX) {
        if (StringUtils.equals((CharSequence)this.connectType, (CharSequence)TCP) && !StringUtils.startsWith((CharSequence)this.mDevicesId, (CharSequence)LOCAL_IP) && !isNotifiedWifiVerify) {
            HdcUtil.showNotification(HarmonyDebugConnector.TAG, WIFI_VERIFY_MESSAGE, NotificationType.WARNING);
            isNotifiedWifiVerify = true;
        }
        if (COUNT.get() >= 3) {
            return;
        }
        ExceptionData exceptionData = new ExceptionData(Instant.now().toEpochMilli(), this.getDeviceTime(), "timeOut", LogCollectUtil.getAnonymousCommand(command));
        this.collectLog(exceptionData, isDFX);
    }

    private boolean isCancel(CallBackReceiver receiver) {
        CanCancelReceiver recv;
        return receiver instanceof CanCancelReceiver && (recv = (CanCancelReceiver)receiver).isCancelled();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Loose catch block
     */
    private void getDataAndSend(String command, SocketChannel socket, CallBackReceiver recv) {
        block13: {
            String data = "";
            do {
                if (!socket.isConnected()) {
                    TraceHelp.checkResult(command, data);
                    break;
                }
                if (this.isCancel(recv)) break;
                data = this.readData(socket);
                if (StringUtils.isEmpty((CharSequence)data)) {
                    socket.close();
                    recv.flush();
                    TraceHelp.checkResult(command, data);
                    break;
                }
                recv.processData(data);
                if (socket.isConnected()) continue;
                recv.flush();
                TraceHelp.checkResult(command, data);
                break;
            } while (!this.isNeedExit);
            try {
                socket.close();
            }
            catch (IOException e) {
                LOG.info(String.format("RemoteCommand getDataAndSend socket close %s", e.getMessage()));
            }
            break block13;
            catch (IOException error) {
                try {
                    TraceHelp.traceHdcCommandFail(command, "IOException");
                    LOG.info(String.format("RemoteCommand getDataAndSend %s", error.getMessage()));
                }
                catch (Throwable throwable) {
                    try {
                        socket.close();
                    }
                    catch (IOException e) {
                        LOG.info(String.format("RemoteCommand getDataAndSend socket close %s", e.getMessage()));
                    }
                    throw throwable;
                }
                try {
                    socket.close();
                }
                catch (IOException e) {
                    LOG.info(String.format("RemoteCommand getDataAndSend socket close %s", e.getMessage()));
                }
            }
        }
    }

    private String readData(SocketChannel socket) {
        try {
            byte[] bufferSize = new byte[4];
            ChannelHelp.readServer(socket, bufferSize);
            ByteBuffer buffer = ByteBuffer.wrap(bufferSize);
            buffer.order(ByteOrder.BIG_ENDIAN);
            if (buffer.remaining() >= 4) {
                int size = buffer.getInt();
                return ChannelHelp.readServer(socket, new byte[size], StandardCharsets.UTF_8);
            }
            LOG.info("Not enough bytes in buffer to read an int");
        }
        catch (IOException error) {
            LOG.info(String.format("RemoteCommand readData %s", error.getMessage()));
        }
        return "";
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Loose catch block
     */
    private void getCallbackDataAndSend(String command, SocketChannel socketChannel, CallBackReceiver recv) {
        block12: {
            String result = "";
            do {
                if (!socketChannel.isConnected()) {
                    TraceHelp.checkResult(command, result);
                    break;
                }
                if (this.isCancel(recv)) break;
                int size = this.getPackageSize(socketChannel);
                if (-1 == size || StringUtils.isEmpty((CharSequence)(result = ChannelHelp.readServer(socketChannel, new byte[size], StandardCharsets.UTF_8)))) continue;
                this.processDataForLines(result, recv);
            } while (!this.isNeedExit);
            SPLIT_HILOGLINE_THREADLOCAL.remove();
            try {
                socketChannel.close();
            }
            catch (IOException e) {
                LOG.info(String.format("RemoteCommand getHilogDataAndSend socket close %s", e.getMessage()));
            }
            break block12;
            catch (IOException error) {
                try {
                    TraceHelp.traceHdcCommandFail(command, "IOException");
                    LOG.info(String.format("RemoteCommand getHilogDataAndSend %s", error.getMessage()));
                    SPLIT_HILOGLINE_THREADLOCAL.remove();
                }
                catch (Throwable throwable) {
                    SPLIT_HILOGLINE_THREADLOCAL.remove();
                    try {
                        socketChannel.close();
                    }
                    catch (IOException e) {
                        LOG.info(String.format("RemoteCommand getHilogDataAndSend socket close %s", e.getMessage()));
                    }
                    throw throwable;
                }
                try {
                    socketChannel.close();
                }
                catch (IOException e) {
                    LOG.info(String.format("RemoteCommand getHilogDataAndSend socket close %s", e.getMessage()));
                }
            }
        }
    }

    private void processDataForLines(String result, CallBackReceiver recv) {
        if (StringUtils.isEmpty((CharSequence)result) || recv == null) {
            return;
        }
        int separatorIndex = result.lastIndexOf(SEPARATOR);
        if (separatorIndex < 0) {
            String splitHiLogLine = SPLIT_HILOGLINE_THREADLOCAL.get();
            if (!StringUtils.isEmpty((CharSequence)splitHiLogLine)) {
                SPLIT_HILOGLINE_THREADLOCAL.set(splitHiLogLine + result);
            } else {
                SPLIT_HILOGLINE_THREADLOCAL.set(result);
            }
        } else {
            String lines = result.substring(0, separatorIndex);
            String splitHiLogLine = SPLIT_HILOGLINE_THREADLOCAL.get();
            SPLIT_HILOGLINE_THREADLOCAL.remove();
            if (!StringUtils.isEmpty((CharSequence)splitHiLogLine)) {
                recv.processData(splitHiLogLine + lines);
            } else {
                recv.processData(lines);
            }
            if (separatorIndex < result.length() - 1) {
                SPLIT_HILOGLINE_THREADLOCAL.set(result.substring(separatorIndex + 1));
            }
        }
    }

    private int getPackageSize(SocketChannel socketChannel) throws IOException {
        byte[] bufferSize = new byte[4];
        ChannelHelp.readServer(socketChannel, bufferSize);
        ByteBuffer buffer = ByteBuffer.wrap(bufferSize);
        buffer.order(ByteOrder.BIG_ENDIAN);
        if (buffer.remaining() < 4) {
            LOG.warn("Not enough bytes in buffer to read an int");
            return -1;
        }
        return buffer.getInt();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void collectLog(ExceptionData exceptionData, boolean isDFX) {
        if (COUNT.get() >= 3 || isDFX || DebugAttachDetector.isAttached() || "UNKNOWN_COMMAND".equals(exceptionData.command()) || this.happened(exceptionData.command())) {
            return;
        }
        CountDownLatch countDownLatch = new CountDownLatch(3);
        HiLogCollectReceiver coreLogReceiver = new HiLogCollectReceiver(exceptionData, "core", countDownLatch);
        HiLogCollectReceiver kmsgLogReceiver = new HiLogCollectReceiver(exceptionData, "kmsg", countDownLatch);
        HiLogCollectReceiver onlyPreReleaseLogReceiver = new HiLogCollectReceiver(exceptionData, "only_prerelease", countDownLatch);
        this.sendCollectHilogCommand(String.format(Locale.ENGLISH, "shell hilog -t %s", "core"), coreLogReceiver);
        this.sendCollectHilogCommand(String.format(Locale.ENGLISH, "shell hilog -t %s", "kmsg"), kmsgLogReceiver);
        this.sendCollectHilogCommand(String.format(Locale.ENGLISH, "shell hilog -t %s", "only_prerelease"), onlyPreReleaseLogReceiver);
        try {
            boolean await = countDownLatch.await(10000L, TimeUnit.MILLISECONDS);
            if (!await) {
                LOG.info("Timed out waiting for receiver to collect log");
            }
        }
        catch (InterruptedException error) {
            LOG.info("Interrupted while waiting for countDownLatch");
        }
        finally {
            coreLogReceiver.cancel();
            kmsgLogReceiver.cancel();
            onlyPreReleaseLogReceiver.cancel();
        }
        COUNT.incrementAndGet();
        String uniqueId = UUID.randomUUID().toString();
        TraceHelp.timeOutDfxTrace(uniqueId, exceptionData);
        LogCollectUtil.notifyCollectLog("0000001", uniqueId);
    }

    private void sendCollectHilogCommand(String command, CallBackReceiver receiver) {
        SocketChannel socketChannel = this.tryRequest(command, 10000, receiver, true);
        if (socketChannel == null) {
            TraceHelp.traceHdcCommandFail(command, "execute sendRemoteCommand exception");
            return;
        }
        this.mCachedThreadPool.execute(() -> this.getCallbackDataAndSend(command, socketChannel, receiver));
    }

    private long getDeviceTime() {
        String command = "shell date +%s%3N";
        SocketChannel socketChannel = this.tryRequest(command, 3000, null, true);
        if (socketChannel == null) {
            TraceHelp.traceHdcCommandFail(command, "execute sendRemoteCommand exception");
            return MAX_TIME;
        }
        try {
            String time = this.getIncomingData(command, 0, socketChannel, 3000);
            if (time.isEmpty()) {
                return MAX_TIME;
            }
            return Long.parseLong(time);
        }
        catch (NumberFormatException | TimeoutException e) {
            return MAX_TIME;
        }
    }

    private boolean happened(String command) {
        if (commands.contains(command)) {
            return true;
        }
        commands.add(command);
        return false;
    }

    public void setConnectType(String connection) {
        this.connectType = connection;
    }
}

