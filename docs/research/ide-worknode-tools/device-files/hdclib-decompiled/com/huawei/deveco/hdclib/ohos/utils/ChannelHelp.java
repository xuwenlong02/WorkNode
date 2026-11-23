/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.hdclib.ohos.utils;

import com.intellij.openapi.diagnostic.Logger;
import java.io.IOException;
import java.net.SocketException;
import java.nio.ByteBuffer;
import java.nio.channels.SocketChannel;
import java.nio.charset.Charset;
import java.util.concurrent.TimeoutException;

public class ChannelHelp {
    private static final Logger LOG = Logger.getInstance(ChannelHelp.class);
    private static final String TAG = "ChannelHelp";
    private static final String DEFAULT_ENCODING = "UTF-8";
    private static final long WAIT_TIME = 5L;
    private static final int DEFAULT_TIMEOUT = 5000;
    private static final String RST_EXCEPTION = "Connection reset";

    public static void write(SocketChannel chan, byte[] data) throws TimeoutException, IOException {
        if (chan == null || data == null) {
            throw new IllegalArgumentException("chan or data is null");
        }
        ByteBuffer buf = ByteBuffer.wrap(data, 0, data.length);
        int numWaits = 0;
        while (buf.position() != buf.limit()) {
            int count = chan.write(buf);
            if (count < 0) {
                throw new IOException("write: channel EOF");
            }
            if (count == 0) {
                ChannelHelp.threadSleep((long)numWaits * 5L, "write");
                ++numWaits;
                continue;
            }
            numWaits = 0;
        }
    }

    static void read(SocketChannel chan, byte[] data) throws TimeoutException, IOException {
        ByteBuffer buf = ByteBuffer.wrap(data, 0, data.length);
        int numWaits = 0;
        while (buf.position() != buf.limit()) {
            int count = chan.read(buf);
            if (count == 0) {
                ChannelHelp.threadSleep((long)numWaits * 5L, "read");
                ++numWaits;
                continue;
            }
            if (count < 0) {
                throw new IOException("read: channel EOF");
            }
            numWaits = 0;
        }
    }

    private static void threadSleep(long time, String type) throws TimeoutException {
        if (time > 5000L) {
            LOG.info(String.format("ChannelHelper timeout in %s", type));
            throw new TimeoutException();
        }
        try {
            Thread.sleep(5L);
        }
        catch (InterruptedException error) {
            LOG.info(String.format("ChannelHelper interruptedException in %s", type));
        }
    }

    public static String readServer(SocketChannel socket, byte[] buffer) throws IOException {
        if (socket == null || buffer == null) {
            throw new IllegalArgumentException("socket or buffer is null");
        }
        return ChannelHelp.readServer(socket, buffer, Charset.forName(DEFAULT_ENCODING));
    }

    public static String readServer(SocketChannel socket, byte[] buffer, Charset charset) throws IOException {
        if (socket == null || buffer == null || charset == null) {
            throw new IllegalArgumentException("socket, buffer or charset is null");
        }
        ByteBuffer buf = ByteBuffer.wrap(buffer, 0, buffer.length);
        while (buf.position() != buf.limit()) {
            try {
                int count = socket.read(buf);
                if (count < 0) {
                    socket.close();
                    break;
                }
                if (count != 0) continue;
                break;
            }
            catch (SocketException se) {
                if (se.getMessage() != null && se.getMessage().contains(RST_EXCEPTION)) {
                    socket.close();
                    continue;
                }
                throw se;
            }
        }
        return new String(buffer, 0, buf.position(), charset);
    }

    public static HdcResponse readHdcResponse(SocketChannel chan) throws TimeoutException, IOException {
        HdcResponse resp = new HdcResponse();
        byte[] reply = new byte[48];
        ChannelHelp.read(chan, reply);
        resp.setOkay(ChannelHelp.isOHOS(reply));
        return resp;
    }

    public static HdcResponse getHeadResponse(SocketChannel channel) {
        HdcResponse resp = null;
        try {
            resp = ChannelHelp.readHdcResponse(channel);
        }
        catch (IOException | TimeoutException error) {
            LOG.info(String.format("DeviceMonitor getHeadResponse %s", error.getMessage()));
        }
        return resp;
    }

    public static HdcResponse readDebugClientResponse(SocketChannel chan) throws TimeoutException, IOException {
        HdcResponse resp = new HdcResponse();
        byte[] reply = new byte[48];
        ChannelHelp.read(chan, reply);
        if (ChannelHelp.isJDWP(reply)) {
            resp.setOkay(true);
            resp.msg = new String(reply, DEFAULT_ENCODING);
        } else {
            resp.setOkay(false);
        }
        return resp;
    }

    private static boolean isOHOS(byte[] rep) {
        boolean isOhos = rep[4] == 79 && rep[5] == 72 && rep[6] == 79 && rep[7] == 83;
        boolean isHdc = rep[9] == 72 && rep[10] == 68 && rep[11] == 67;
        return isOhos && isHdc;
    }

    private static boolean isJDWP(byte[] reply) {
        boolean isHel = reply[9] == 72 && reply[10] == 69 && reply[11] == 76;
        boolean isLo = reply[12] == 76 && reply[13] == 79;
        return isHel && isLo;
    }

    public static class HdcResponse {
        private boolean isOkay;
        private String msg;

        HdcResponse() {
        }

        public boolean isOkay() {
            return this.isOkay;
        }

        public void setOkay(boolean isOkay) {
            this.isOkay = isOkay;
        }

        public String getMsg() {
            return this.msg;
        }

        public void setMsg(String msg) {
            this.msg = msg;
        }
    }
}

