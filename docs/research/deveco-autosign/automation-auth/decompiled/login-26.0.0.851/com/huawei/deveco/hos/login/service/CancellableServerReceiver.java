/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  io.netty.bootstrap.ServerBootstrap
 *  io.netty.buffer.Unpooled
 *  io.netty.channel.ChannelFuture
 *  io.netty.channel.ChannelFutureListener
 *  io.netty.channel.ChannelHandler
 *  io.netty.channel.ChannelHandlerContext
 *  io.netty.channel.ChannelInitializer
 *  io.netty.channel.ChannelPipeline
 *  io.netty.channel.EventLoopGroup
 *  io.netty.channel.SimpleChannelInboundHandler
 *  io.netty.channel.nio.NioEventLoopGroup
 *  io.netty.channel.socket.SocketChannel
 *  io.netty.channel.socket.nio.NioServerSocketChannel
 *  io.netty.handler.codec.http.DefaultFullHttpResponse
 *  io.netty.handler.codec.http.FullHttpRequest
 *  io.netty.handler.codec.http.HttpHeaderNames
 *  io.netty.handler.codec.http.HttpObjectAggregator
 *  io.netty.handler.codec.http.HttpRequest
 *  io.netty.handler.codec.http.HttpRequestDecoder
 *  io.netty.handler.codec.http.HttpResponseEncoder
 *  io.netty.handler.codec.http.HttpResponseStatus
 *  io.netty.handler.codec.http.HttpVersion
 *  io.netty.handler.codec.http.multipart.DefaultHttpDataFactory
 *  io.netty.handler.codec.http.multipart.HttpDataFactory
 *  io.netty.handler.codec.http.multipart.HttpPostRequestDecoder
 *  io.netty.handler.codec.http.multipart.InterfaceHttpData
 *  io.netty.handler.codec.http.multipart.InterfaceHttpData$HttpDataType
 *  io.netty.handler.codec.http.multipart.MemoryAttribute
 *  io.netty.handler.stream.ChunkedWriteHandler
 *  io.netty.util.concurrent.GenericFutureListener
 */
package com.huawei.deveco.hos.login.service;

import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.util.GrsAddress;
import io.netty.bootstrap.ServerBootstrap;
import io.netty.buffer.Unpooled;
import io.netty.channel.ChannelFuture;
import io.netty.channel.ChannelFutureListener;
import io.netty.channel.ChannelHandler;
import io.netty.channel.ChannelHandlerContext;
import io.netty.channel.ChannelInitializer;
import io.netty.channel.ChannelPipeline;
import io.netty.channel.EventLoopGroup;
import io.netty.channel.SimpleChannelInboundHandler;
import io.netty.channel.nio.NioEventLoopGroup;
import io.netty.channel.socket.SocketChannel;
import io.netty.channel.socket.nio.NioServerSocketChannel;
import io.netty.handler.codec.http.DefaultFullHttpResponse;
import io.netty.handler.codec.http.FullHttpRequest;
import io.netty.handler.codec.http.HttpHeaderNames;
import io.netty.handler.codec.http.HttpObjectAggregator;
import io.netty.handler.codec.http.HttpRequest;
import io.netty.handler.codec.http.HttpRequestDecoder;
import io.netty.handler.codec.http.HttpResponseEncoder;
import io.netty.handler.codec.http.HttpResponseStatus;
import io.netty.handler.codec.http.HttpVersion;
import io.netty.handler.codec.http.multipart.DefaultHttpDataFactory;
import io.netty.handler.codec.http.multipart.HttpDataFactory;
import io.netty.handler.codec.http.multipart.HttpPostRequestDecoder;
import io.netty.handler.codec.http.multipart.InterfaceHttpData;
import io.netty.handler.codec.http.multipart.MemoryAttribute;
import io.netty.handler.stream.ChunkedWriteHandler;
import io.netty.util.concurrent.GenericFutureListener;
import java.io.IOException;
import java.net.Socket;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.Lock;
import java.util.concurrent.locks.ReentrantLock;

public class CancellableServerReceiver {
    private static final String CALLBACK_PATH = "/callback";
    private static final String REQUEST_CANCELLED_STRING = "quit";
    private static final String LOCALHOST = "127.0.0.1";
    private final EventLoopGroup bossGroup = new NioEventLoopGroup();
    private final EventLoopGroup workerGroup = new NioEventLoopGroup();
    private final Condition gotAuthorizationResponse;
    private final Lock lock = new ReentrantLock();
    private ChannelFuture channelFuture;
    private String code;
    private String quiz;
    private String siteId;
    private String host;
    private int port;
    private String clientSecret;

    public CancellableServerReceiver(int localLoginPort, String clientSecret) {
        this(LOCALHOST, localLoginPort, clientSecret);
    }

    CancellableServerReceiver(String host2, int port2, String clientSecret) {
        this.gotAuthorizationResponse = this.lock.newCondition();
        this.host = host2;
        this.port = port2;
        this.clientSecret = clientSecret;
    }

    public void startServer() throws IOException {
        if (this.port == -1) {
            this.port = CancellableServerReceiver.getUnusedPort();
        }
        try {
            ServerBootstrap serverBootstrap = new ServerBootstrap();
            ((ServerBootstrap)serverBootstrap.group(this.bossGroup, this.workerGroup).channel(NioServerSocketChannel.class)).childHandler((ChannelHandler)new ChannelInitializer<SocketChannel>(){

                protected void initChannel(SocketChannel channel) throws Exception {
                    ChannelPipeline pipeline = channel.pipeline();
                    pipeline.addLast("http-decoder", (ChannelHandler)new HttpRequestDecoder());
                    pipeline.addLast("http-aggregator", (ChannelHandler)new HttpObjectAggregator(2048));
                    pipeline.addLast("http-encoder", (ChannelHandler)new HttpResponseEncoder());
                    pipeline.addLast("http-chunked", (ChannelHandler)new ChunkedWriteHandler());
                    pipeline.addLast("callbackHandler", (ChannelHandler)new CallbackHandler());
                }
            });
            this.channelFuture = serverBootstrap.bind(this.host, this.port).sync();
        }
        catch (Exception e) {
            throw new IOException(e);
        }
    }

    public String waitForTempToken() throws IOException {
        this.lock.lock();
        while (this.code == null && this.quiz == null) {
            try {
                this.gotAuthorizationResponse.awaitUninterruptibly();
            }
            finally {
                this.lock.unlock();
            }
        }
        if (this.quiz == null) {
            return this.code + "&siteId=" + this.siteId;
        }
        if (this.quiz.equals(REQUEST_CANCELLED_STRING) || this.quiz.equals("access_denied")) {
            throw new IOException("Request Cancelled!");
        }
        throw new IOException("User authorization failed (" + this.quiz + ")");
    }

    public void stop() throws IOException {
        this.bossGroup.shutdownGracefully();
        this.workerGroup.shutdownGracefully();
        if (this.channelFuture != null) {
            try {
                this.channelFuture.channel().disconnect();
                this.lock.lock();
                try {
                    this.quiz = REQUEST_CANCELLED_STRING;
                    this.code = null;
                    this.gotAuthorizationResponse.signal();
                    this.lock.unlock();
                    this.channelFuture = null;
                }
                catch (Throwable th) {
                    this.lock.unlock();
                    throw new IOException(th);
                }
            }
            catch (Exception e) {
                throw new IOException(e);
            }
        }
    }

    private static int getUnusedPort() throws IOException {
        try (Socket socket = new Socket();){
            socket.bind(null);
            int n = socket.getLocalPort();
            return n;
        }
    }

    class CallbackHandler
    extends SimpleChannelInboundHandler<FullHttpRequest> {
        private static final String AUTH_SUCCESS_LANDING_PAGE = IdeProperties.getLoginWebDeveco("new.login.success.redirect");
        private static final String AUTH_QUIT_LANDING_PAGE = GrsAddress.SPACE_INTRODUCE.getGrsAddress();

        CallbackHandler() {
        }

        protected void channelRead0(ChannelHandlerContext ctx, FullHttpRequest request) throws Exception {
            if (CancellableServerReceiver.CALLBACK_PATH.equals(request.uri())) {
                Map<String, String> requestParams = this.getRequestParams(request);
                if (!CancellableServerReceiver.this.clientSecret.equals(requestParams.get("code"))) {
                    return;
                }
                CancellableServerReceiver.this.lock.lock();
                CancellableServerReceiver.this.quiz = requestParams.get(CancellableServerReceiver.REQUEST_CANCELLED_STRING);
                CancellableServerReceiver.this.code = requestParams.get("tempToken");
                CancellableServerReceiver.this.siteId = requestParams.get("siteId");
                CancellableServerReceiver.this.gotAuthorizationResponse.signal();
                CancellableServerReceiver.this.lock.unlock();
                CallbackHandler.sendRedirect(ctx, CancellableServerReceiver.this.quiz == null ? AUTH_SUCCESS_LANDING_PAGE : AUTH_QUIT_LANDING_PAGE);
            }
        }

        private Map<String, String> getRequestParams(FullHttpRequest request) {
            HttpPostRequestDecoder decoder = new HttpPostRequestDecoder((HttpDataFactory)new DefaultHttpDataFactory(false), (HttpRequest)request);
            List httpPostData = decoder.getBodyHttpDatas();
            HashMap<String, String> params = new HashMap<String, String>();
            for (InterfaceHttpData data : httpPostData) {
                if (!(data instanceof MemoryAttribute)) continue;
                MemoryAttribute attribute = (MemoryAttribute)data;
                if (data.getHttpDataType() != InterfaceHttpData.HttpDataType.Attribute) continue;
                params.put(attribute.getName(), attribute.getValue());
            }
            decoder.destroy();
            return params;
        }

        private static void sendRedirect(ChannelHandlerContext ctx, String uri) {
            DefaultFullHttpResponse response = new DefaultFullHttpResponse(HttpVersion.HTTP_1_1, HttpResponseStatus.FOUND, Unpooled.EMPTY_BUFFER);
            response.headers().set((CharSequence)HttpHeaderNames.LOCATION, (Object)uri);
            ctx.writeAndFlush((Object)response).addListener((GenericFutureListener)ChannelFutureListener.CLOSE);
        }

        public void exceptionCaught(ChannelHandlerContext ctx, Throwable cause) throws Exception {
            if (ctx.channel().isActive()) {
                CallbackHandler.sendRedirect(ctx, AUTH_QUIT_LANDING_PAGE);
            }
        }
    }
}

