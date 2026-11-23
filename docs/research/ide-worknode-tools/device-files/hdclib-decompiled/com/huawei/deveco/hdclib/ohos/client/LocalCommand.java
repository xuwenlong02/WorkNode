/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.hdclib.ohos.client;

import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.hdclib.ohos.utils.ChannelHandShakeHelp;
import com.huawei.deveco.hdclib.ohos.utils.ChannelHelp;
import com.intellij.openapi.diagnostic.Logger;
import java.io.IOException;
import java.nio.channels.SocketChannel;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeoutException;

class LocalCommand {
    private static final Logger LOG = Logger.getInstance(LocalCommand.class);
    private static final int DEFAULT_TIMEOUT = 20;
    private HarmonyDebugConnector mHdc;
    private SocketChannel mHdcConnection;
    private ExecutorService mCachedThreadPool = Executors.newCachedThreadPool();

    protected LocalCommand(HarmonyDebugConnector hdc) {
        this.mHdc = hdc;
    }

    protected String sendLocalCommand(String command) {
        if (command.isEmpty()) {
            LOG.info("empty command");
            return "empty";
        }
        return this.sendCommand(command);
    }

    private String sendCommand(String command) {
        ChannelHelp.HdcResponse ohos = null;
        if (this.mHdc == null) {
            return "hdc is empty";
        }
        this.setHdcSocketChannel(this.mHdc);
        this.anotherThreadToCloseSocket(this.mHdcConnection, 20);
        ohos = this.getHeadResponse(this.mHdcConnection);
        if (ohos == null || !ohos.isOkay()) {
            return "verify";
        }
        this.sendHeadRequest("");
        if (this.mHdcConnection != null) {
            this.sendRequest(command);
        }
        return this.getIncomingData();
    }

    private void sendRequest(String command) {
        try {
            ChannelHelp.write(this.mHdcConnection, ChannelHandShakeHelp.getCommandByte(command));
        }
        catch (IOException | TimeoutException error) {
            LOG.info(String.format("LocalCommand sendRequest %s", error.getMessage()));
        }
    }

    private void setHdcSocketChannel(HarmonyDebugConnector hdc) {
        try {
            this.mHdcConnection = SocketChannel.open(hdc.getSocketAddress());
            this.mHdcConnection.socket().setTcpNoDelay(true);
        }
        catch (IOException error) {
            LOG.info(String.format("LocalCommand setHdcSocketChannel openHdcConnection failed %s", error.getMessage()));
        }
    }

    private ChannelHelp.HdcResponse getHeadResponse(SocketChannel channel) {
        ChannelHelp.HdcResponse resp = null;
        try {
            resp = ChannelHelp.readHdcResponse(channel);
        }
        catch (IOException | TimeoutException error) {
            LOG.info(String.format("LocalCommand getHeadResponse %s", error.getMessage()));
        }
        return resp;
    }

    private void sendHeadRequest(String connectKey) {
        try {
            ChannelHelp.write(this.mHdcConnection, ChannelHandShakeHelp.getHeadData(connectKey));
        }
        catch (IOException | TimeoutException error) {
            LOG.info(String.format("LocalCommand sendHeadRequest %s", error.getMessage()));
        }
    }

    /*
     * Exception decompiling
     */
    private String getIncomingData() {
        /*
         * This method has failed to decompile.  When submitting a bug report, please provide this stack trace, and (if you hold appropriate legal rights) the relevant class file.
         * 
         * org.benf.cfr.reader.util.ConfusedCFRException: Tried to end blocks [2[DOLOOP]], but top level block is 0[TRYBLOCK]
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.processEndingBlocks(Op04StructuredStatement.java:435)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.buildNestedBlocks(Op04StructuredStatement.java:484)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op03SimpleStatement.createInitialStructuredBlock(Op03SimpleStatement.java:736)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisInner(CodeAnalyser.java:850)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisOrWrapFail(CodeAnalyser.java:278)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysis(CodeAnalyser.java:201)
         *     at org.benf.cfr.reader.entities.attributes.AttributeCode.analyse(AttributeCode.java:94)
         *     at org.benf.cfr.reader.entities.Method.analyse(Method.java:531)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseMid(ClassFile.java:1055)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseTop(ClassFile.java:942)
         *     at org.benf.cfr.reader.Driver.doJarVersionTypes(Driver.java:257)
         *     at org.benf.cfr.reader.Driver.doJar(Driver.java:139)
         *     at org.benf.cfr.reader.CfrDriverImpl.analyse(CfrDriverImpl.java:76)
         *     at org.benf.cfr.reader.Main.main(Main.java:54)
         */
        throw new IllegalStateException("Decompilation failed");
    }

    private void anotherThreadToCloseSocket(SocketChannel socketCh, int timeOut) {
        this.mCachedThreadPool.execute(() -> this.closeSocketByTimeOut(socketCh, timeOut));
    }

    private void closeSocketByTimeOut(SocketChannel socketChannel, int timeOut) {
        try {
            int count = 0;
            do {
                Thread.sleep(1000L);
            } while (++count < timeOut);
            socketChannel.close();
        }
        catch (IOException | InterruptedException e) {
            LOG.info(String.format("LocalCommand closeSocketByTimeOut %s", e.getMessage()));
        }
    }
}

