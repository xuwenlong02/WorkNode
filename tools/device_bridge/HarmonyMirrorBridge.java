/* WorkNode's standalone host bridge. The vendor JARs remain in the user's IDE.
 * stdout: WBMR + type:u8 + length:u32be + payload. type 1=status JSON,
 * type 2=width:u32be,height:u32be,stride:u32be,RGB24; type 3=error JSON.
 * stdin: one JSON command per line. No IntelliJ/Swing classes are used.
 */
import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.hosscrcpy.api.HosRemoteConfig;
import com.huawei.hosscrcpy.api.HosRemoteDevice;
import com.huawei.hosscrcpy.api.ScreenCapCallback;
import java.io.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.lang.reflect.Field;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;
import org.bytedeco.ffmpeg.avcodec.*;
import org.bytedeco.ffmpeg.avutil.*;
import org.bytedeco.ffmpeg.swscale.SwsContext;
import org.bytedeco.ffmpeg.global.avcodec;
import org.bytedeco.ffmpeg.global.avutil;
import org.bytedeco.ffmpeg.global.swscale;
import org.bytedeco.javacpp.*;

public final class HarmonyMirrorBridge {
    private static final DataOutputStream OUT = new DataOutputStream(
        new BufferedOutputStream(new FileOutputStream(FileDescriptor.out), 65536));
    private static final AtomicBoolean STOPPING = new AtomicBoolean();
    private static volatile HosRemoteDevice device;
    private static volatile Decoder decoder;
    private static final CountDownLatch FINISHED = new CountDownLatch(1);
    private static final CountDownLatch STARTUP_FINISHED = new CountDownLatch(1);
    private static final CountDownLatch CLEANUP_FINISHED = new CountDownLatch(1);
    private static final Map<String, String> OWNED_PROCESSES = new ConcurrentHashMap<>();
    private static volatile String extension;
    private static volatile List<String> hdcCommand;
    private static final AtomicBoolean INSPECTING = new AtomicBoolean();
    private static final ExecutorService INSPECTOR = Executors.newSingleThreadExecutor(task -> {
        Thread thread=new Thread(task,"worknode-controls"); thread.setDaemon(true); return thread;
    });
    private static final MirrorInputQueue<JSONObject> INPUTS = new MirrorInputQueue<>(256,
        HarmonyMirrorBridge::mergeInput);
    private static final ExecutorService INPUT_WORKER = Executors.newSingleThreadExecutor(task -> {
        Thread thread=new Thread(task,"worknode-device-input"); thread.setDaemon(true); return thread;
    });

    private static JSONObject mergeInput(JSONObject previous, JSONObject next) {
        String type=next.getString("type");
        if (!Objects.equals(type,previous.getString("type"))) return null;
        if ("touch_move".equals(type) || "mouse_hover".equals(type)) return next;
        if (!"text".equals(type)) return null;
        String left=previous.getString("text"),right=next.getString("text");
        if (left==null || right==null) return null;
        String joined=left+right;
        if (joined.getBytes(StandardCharsets.UTF_8).length>16384) return null;
        return new JSONObject(Map.of("type","text","text",joined));
    }

    private static void inspect(String request) {
        if (!INSPECTING.compareAndSet(false,true)) {
            inspectionReply(request,null,"控件查询仍在进行，请稍后重试"); return;
        }
        INSPECTOR.execute(() -> {
            try {
                Geometry geometry=decoder.geometry;
                if (geometry==null) throw new IOException("No video geometry");
                String layout=device.getLayout();
                if (layout==null || layout.getBytes(StandardCharsets.UTF_8).length>1800000)
                    throw new IOException("Device layout unavailable or too large");
                byte[] result=JSON.toJSONBytes(Map.of("request_id",request,"layout",layout,
                    "source_size",List.of(geometry.sourceWidth(),geometry.sourceHeight())));
                if (result.length>2097152) throw new IOException("Layout packet too large");
                packet(4,result);
            } catch (Throwable e) { inspectionReply(request,null,"设备控件树暂不可用"); }
            finally { INSPECTING.set(false); }
        });
    }

    private static void inspectionReply(String request,String ignored,String message) {
        try { packet(4,JSON.toJSONBytes(Map.of("request_id",request,"error",message))); }
        catch (IOException ignoredError) {}
    }

    private static void inputText(String text) throws Exception {
        inputText(text,null);
    }

    private static void inputText(String text,String location) throws Exception {
        inputText(text,location,location!=null);
    }

    private static void inputText(String text,String location,boolean replace) throws Exception {
        String marker="__WN_TEXT_"+UUID.randomUUID().toString().replace("-","")+"__";
        // Windows HDC argv loses supplementary code points: only ASCII base64
        // crosses the client; decode on the device without a temporary file.
        String script=MirrorTextCommand.script(text,location,marker,replace);
        List<String> command=new ArrayList<>(hdcCommand); command.add("shell"); command.add(script);
        Process process=new ProcessBuilder(command).redirectErrorStream(true).start();
        CompletableFuture<byte[]> captured=CompletableFuture.supplyAsync(() -> {
            try { return process.getInputStream().readNBytes(65537); }
            catch (IOException e) { return new byte[0]; }
        });
        try {
            if (!process.waitFor(8,TimeUnit.SECONDS)) throw new IOException("Text input timed out");
            byte[] output=captured.get(2,TimeUnit.SECONDS);
            String response=new String(output,StandardCharsets.UTF_8);
            if (process.exitValue()!=0 || output.length>65536 || !response.strip().endsWith(marker+"0"))
                throw new IOException("Device text input failed");
        } finally {
            if (process.isAlive()) process.destroyForcibly();
            captured.cancel(true);
        }
    }

    private static synchronized void packet(int type, byte[] payload) throws IOException {
        OUT.writeInt(0x57424d52); // WBMR
        OUT.writeByte(type);
        OUT.writeInt(payload.length);
        OUT.write(payload);
        OUT.flush();
    }

    private static void status(String state, String message) {
        try { packet(1, JSON.toJSONBytes(Map.of("state", state, "message", message,
                                                "protocol", 1))); }
        catch (IOException e) { FINISHED.countDown(); }
    }

    private static void error(Throwable error) {
        String message = error.getMessage();
        if (message == null || message.isBlank()) message = error.toString();
        try { packet(3, JSON.toJSONBytes(Map.of("message", message))); }
        catch (IOException ignored) {}
        error.printStackTrace(System.err);
        FINISHED.countDown();
    }

    private static Map<String, String> options(String[] args) {
        Map<String, String> result = new HashMap<>();
        for (int i=0; i<args.length; i++) {
            if (args[i].equals("--probe")) result.put("probe", "true");
            else if (args[i].startsWith("--") && i+1<args.length)
                result.put(args[i].substring(2), args[++i]);
            else throw new IllegalArgumentException("Invalid bridge argument");
        }
        return result;
    }

    private static void rejectExistingDaemon(String hdc, String host, String port,
                                               String serial) throws Exception {
        Process process = new ProcessBuilder(hdc, "-s", host+":"+port, "-t", serial,
                    "shell", "ps -ef").redirectErrorStream(true).start();
        // ps -ef exceeds a Windows pipe buffer on real devices. Drain stdout
        // while waiting; waitFor-before-read deadlocks even when HDC succeeds.
        CompletableFuture<byte[]> captured = CompletableFuture.supplyAsync(() -> {
            try { return process.getInputStream().readNBytes(2*1024*1024+1); }
            catch (IOException e) { throw new CompletionException(e); }
        });
        if (!process.waitFor(12, TimeUnit.SECONDS)) {
            process.destroyForcibly();
            throw new IOException("Timed out checking device uitest ownership");
        }
        byte[] bytes=captured.get(3,TimeUnit.SECONDS);
        if (bytes.length>2*1024*1024) throw new IOException("Device process list exceeds ownership check limit");
        String output = new String(bytes, StandardCharsets.UTF_8);
        if (process.exitValue()!=0 || output.contains("[Fail]") || output.contains("[Error]"))
            throw new IOException("Cannot check device uitest ownership: "+output.strip());
        for (MirrorProcessOwnership.Daemon daemon:MirrorProcessOwnership.parse(output))
            throw new IOException("设备 "+serial+" 的 UITest 正被占用："+daemon.description()
                +"。请等待或先停止对应测试/投屏，再启动 WorkNode 投屏。");
    }

    private static void shutdown() {
        if (!STOPPING.compareAndSet(false, true)) {
            try { CLEANUP_FINISHED.await(12,TimeUnit.SECONDS); }
            catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            return;
        }
        INSPECTOR.shutdownNow();
        INPUTS.close();
        INPUT_WORKER.shutdownNow();
        // Do not race vendor startup: otherwise it can create a forward/daemon
        // after stopCaptureScreen has already returned. Python keeps reading
        // ownership snapshots and can clean them if its deadline forces exit.
        try { STARTUP_FINISHED.await(9,TimeUnit.SECONDS); }
        catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        // Python has already checked ownership before startup. Never call this on --probe.
        HosRemoteDevice active = device;
        if (active != null) {
            rememberResources();
            try { active.stopCaptureScreen(); }
            catch (Throwable e) { e.printStackTrace(System.err); }
            // HosRemoteDevice closes its control sockets but leaves the base uitest
            // daemon alive. Only stop a PID recorded after a clean ownership check,
            // and only if its current command is still identical.
            try {
                Map<String,String> current = processCommands(active.executeShellCommand("ps -ef",5));
                for (Map.Entry<String,String> owned: OWNED_PROCESSES.entrySet()) {
                    if (owned.getValue().equals(current.get(owned.getKey())))
                        active.executeShellCommand("kill -9 "+owned.getKey(),3);
                }
            } catch (Throwable e) { e.printStackTrace(System.err); }
        }
        Decoder activeDecoder = decoder;
        if (activeDecoder != null) {
            try { activeDecoder.close(); }
            catch (Throwable e) { e.printStackTrace(System.err); }
        }
        FINISHED.countDown();
        CLEANUP_FINISHED.countDown();
    }

    private static Map<String,String> processCommands(String output) {
        Map<String,String> result = new HashMap<>();
        for (MirrorProcessOwnership.Daemon daemon:MirrorProcessOwnership.parse(output))
            result.put(daemon.pid(),daemon.command());
        return result;
    }

    private static Object field(Object object,String name) throws Exception {
        Field field=object.getClass().getDeclaredField(name);
        field.setAccessible(true);
        return field.get(object);
    }

    private static synchronized void rememberResources() {
        rememberResources(false);
    }

    private static synchronized void rememberResources(boolean startupOwner) {
        HosRemoteDevice active=device;
        if (active==null) return;
        try {
            for (MirrorProcessOwnership.Daemon daemon:
                    MirrorProcessOwnership.parse(active.executeShellCommand("ps -ef",5)))
                if ((!STOPPING.get() || startupOwner) && daemon.ownedBy(extension))
                    OWNED_PROCESSES.putIfAbsent(daemon.pid(),daemon.command());
            List<Map<String,Object>> forwards=new ArrayList<>();
            int host=(Integer)field(active,"E");
            boolean unix=(Boolean)field(active,"P");
            if (host>0) forwards.add(Map.of("local","tcp:"+host,"remote",
                    unix?"localabstract:scrcpy_grpc_socket":"tcp:"+field(active,"a")));
            Object controls=field(active,"I");
            boolean controlUnix=(Boolean)field(controls,"I");
            for (String name: List.of("B","C","D")) {
                int port=(Integer)field(controls,name);
                if (port>0) forwards.add(Map.of("local","tcp:"+port,"remote",
                        controlUnix?"localabstract:uitest_socket":"tcp:8012"));
            }
            packet(1,JSON.toJSONBytes(Map.of("state","resources","forwards",forwards,
                    "processes",new HashMap<>(OWNED_PROCESSES),"extension",extension)));
        } catch (Throwable e) {
            // Static field names are version-specific. A missing field is explicit;
            // ordinary vendor cleanup still runs, never remove guessed mappings.
            System.err.println("Cannot snapshot bridge resources: "+e);
        }
    }

    private static void inputLoop() {
        try (BufferedReader input = new BufferedReader(new InputStreamReader(System.in,
                                                        StandardCharsets.UTF_8))) {
            String line;
            while (!STOPPING.get() && (line=input.readLine())!=null) {
                if (line.length()>65536) throw new IOException("Input command too long");
                JSONObject cmd = JSON.parseObject(line);
                String type = cmd.getString("type");
                if ("stop".equals(type)) break;
                if ("inspect".equals(type)) {
                    inspect(cmd.getString("request_id"));
                } else if (!INPUTS.offer(cmd)) {
                    status("input_error","设备输入队列繁忙，请稍后重试");
                }
            }
        } catch (Throwable e) { if (!STOPPING.get()) error(e); }
        finally { shutdown(); }
    }

    private static void dispatchInput() {
        try {
            JSONObject cmd;
            while (!STOPPING.get() && (cmd=INPUTS.take())!=null) {
                String type=cmd.getString("type");
                HosRemoteDevice current = device;
                if (current == null) continue;
                int x = cmd.getIntValue("x"), y = cmd.getIntValue("y");
                if (type.startsWith("touch_") || type.startsWith("mouse_")) {
                    Geometry geometry=decoder.geometry;
                    if (geometry==null) throw new IOException("No video geometry for input");
                    x=geometry.sourceX(x);
                    y=geometry.sourceY(y);
                }
                switch (type) {
                    case "barrier" -> packet(4,JSON.toJSONBytes(Map.of(
                        "request_id",cmd.getString("request_id"),"ok",true)));
                    case "touch_down" -> current.onTouchDown(x,y);
                    case "touch_move" -> current.onTouchMove(x,y);
                    case "touch_up" -> current.onTouchUp(x,y);
                    case "mouse_hover" -> current.onMouseMove(null,x,y);
                    case "mouse_down" -> current.onMouseDown(cmd.getString("button"),x,y);
                    case "mouse_move" -> current.onMouseMove(cmd.getString("button"),x,y);
                    case "mouse_up" -> current.onMouseUp(cmd.getString("button"),x,y);
                    case "rotate" -> {
                        if (cmd.getBooleanValue("horizontal")) current.setRotationHorizontal();
                        else current.setRotationVertical();
                    }
                    case "key" -> {
                        int key = cmd.getIntValue("key_code");
                        if (key<0 || key>4095) throw new IOException("Invalid key code");
                        current.executeShellCommand("uinput -K -d "+key+" -u "+key, 3);
                    }
                    case "request_idr" -> current.requestIDRFrame();
                    case "select_all" -> current.executeShellCommand("uinput -K -d 2072 -d 2017 -u 2017 -u 2072",3);
                    case "text" -> {
                        try { inputText(cmd.getString("text")); }
                        catch (Throwable e) {
                            if (!STOPPING.get()) status("input_error","设备文本输入失败，请检查系统是否支持 uitest uiInput text");
                        }
                    }
                    case "replace_text", "focus_text", "replace_focused_text" -> {
                        String request=cmd.getString("request_id");
                        try {
                            String location=null;
                            if (!type.equals("replace_focused_text")) {
                                Geometry geometry=decoder.geometry;
                                if (geometry==null) throw new IOException("No video geometry");
                                int sourceX=geometry.sourceX(x),sourceY=geometry.sourceY(y);
                                if (type.equals("focus_text")) {
                                    // Focus through the connected mirror's touch channel,
                                    // then let the host verify focus before editing text.
                                    current.onTouchDown(sourceX,sourceY);
                                    try { TimeUnit.MILLISECONDS.sleep(60); }
                                    finally { current.onTouchUp(sourceX,sourceY); }
                                } else location=sourceX+" "+sourceY;
                            }
                            if (!type.equals("focus_text")) inputText(cmd.getString("text"),location,true);
                            packet(4,JSON.toJSONBytes(Map.of("request_id",request,"ok",true)));
                        } catch (Throwable e) {
                            inspectionReply(request,null,"设备文本回填失败，请刷新后重试");
                        }
                    }
                    default -> throw new IOException("Unsupported input: "+type);
                }
            }
        } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        catch (Throwable e) { if (!STOPPING.get()) error(e); }
    }

    public static void main(String[] args) {
        // Native/vendor output must not corrupt our binary stdout protocol.
        System.setOut(new PrintStream(System.err, true, StandardCharsets.UTF_8));
        try {
            Map<String,String> opt = options(args);
            decoder = new Decoder(Integer.parseInt(opt.getOrDefault("max-size","1080")));
            Class.forName("com.huawei.hosscrcpy.protocol.ScrcpyServiceGrpc");
            Class.forName("io.grpc.netty.shaded.io.grpc.netty.NettyChannelBuilder");
            // A class-load-only probe misses transitive errors swallowed inside
            // the vendor ExecutorService. Build an idle loopback channel (no RPC
            // and no device connection) to validate the complete gRPC runtime.
            io.grpc.ManagedChannel probeChannel = io.grpc.ManagedChannelBuilder
                    .forAddress("127.0.0.1",1).usePlaintext().build();
            probeChannel.shutdownNow();
            if (opt.containsKey("probe")) {
                Geometry.selfTest();
                status("probe_ok", "H.264 decoder, JNI and HosRemoteDevice dependencies loaded");
                decoder.close();
                return;
            }
            String serial = Objects.requireNonNull(opt.get("serial"), "Missing serial");
            String hdc = Objects.requireNonNull(opt.get("hdc"), "Missing hdc");
            String host = opt.getOrDefault("host", "127.0.0.1");
            String port = opt.getOrDefault("port", "8710");
            hdcCommand=List.of(hdc,"-s",host+":"+port,"-t",serial);
            rejectExistingDaemon(hdc,host,port,serial);
            HosRemoteConfig config = new HosRemoteConfig(serial);
            config.setHdcPath(hdc);
            config.setIp(host);
            config.setHdcPort(port);
            config.setFrameRate(Integer.parseInt(opt.getOrDefault("fps","15")));
            config.setBitRate(Integer.parseInt(opt.getOrDefault("bitrate","8")));
            extension=opt.getOrDefault("extension", "libworknode_screen_casting.z.so");
            config.setExtensionName(extension,
                                    Integer.parseInt(opt.getOrDefault("video-port","5000")));
            device = new HosRemoteDevice(config);
            Runtime.getRuntime().addShutdownHook(new Thread(HarmonyMirrorBridge::shutdown));
            INPUT_WORKER.execute(HarmonyMirrorBridge::dispatchInput);
            Thread input = new Thread(HarmonyMirrorBridge::inputLoop,"worknode-mirror-input");
            input.setDaemon(true);
            input.start();
            status("connecting", "Starting Harmony video stream");
            Thread resources=new Thread(() -> {
                while (STARTUP_FINISHED.getCount()>0) {
                    rememberResources(true);
                    try { Thread.sleep(500); }
                    catch (InterruptedException e) { return; }
                }
            },"worknode-mirror-startup-resources");
            resources.setDaemon(true);
            resources.start();
            try {
              if (!STOPPING.get()) device.startCaptureScreen(new ScreenCapCallback() {
                public void onData(ByteBuffer data) {
                    if (STOPPING.get()) return;
                    try {
                        byte[] copy = new byte[data.remaining()];
                        data.get(copy);
                        decoder.feed(copy);
                    } catch (Throwable e) { error(e); }
                }
                public void onReady() {
                    rememberResources();
                    status("connected", "Waiting for first video frame");
                }
                public void onException(Throwable e) { if (!STOPPING.get()) error(e); }
              });
              rememberResources(true);
            } finally { STARTUP_FINISHED.countDown(); }
            FINISHED.await();
            shutdown();
        } catch (Throwable e) { STARTUP_FINISHED.countDown(); error(e); shutdown(); }
        finally { STARTUP_FINISHED.countDown(); System.exit(0); }
    }

    private record Geometry(int sourceWidth,int sourceHeight,int width,int height) {
        static Geometry fit(int sourceWidth,int sourceHeight,int maxSize) {
            double ratio=Math.min(1.0,(double)maxSize/Math.max(sourceWidth,sourceHeight));
            return new Geometry(sourceWidth,sourceHeight,Math.max(1,(int)Math.round(sourceWidth*ratio)),
                                Math.max(1,(int)Math.round(sourceHeight*ratio)));
        }
        private static int map(int coordinate,int displayed,int original) throws IOException {
            if (coordinate<0 || coordinate>=displayed) throw new IOException("Input outside video");
            return displayed==1?0:(int)Math.round((double)coordinate*(original-1)/(displayed-1));
        }
        int sourceX(int x) throws IOException { return map(x,width,sourceWidth); }
        int sourceY(int y) throws IOException { return map(y,height,sourceHeight); }
        static void selfTest() throws IOException {
            Geometry portrait=fit(1260,2720,720), landscape=fit(2720,1260,720);
            if (portrait.width!=334 || portrait.height!=720 || landscape.width!=720 || landscape.height!=334
                    || portrait.sourceX(0)!=0 || portrait.sourceX(333)!=1259
                    || portrait.sourceY(719)!=2719 || landscape.sourceX(719)!=2719
                    || fit(320,240,1080).width!=320)
                throw new IOException("Video geometry self-test failed");
        }
    }

    private static final class Decoder implements AutoCloseable {
        private AVCodecContext codec;
        private AVCodecParserContext parser;
        private AVFrame frame;
        private AVFrame rgb;
        private AVPacket packet;
        private SwsContext scaler;
        private int width, height;
        private final int maxSize;
        private volatile Geometry geometry;
        private boolean closed;

        Decoder(int maxSize) throws IOException {
            if (maxSize<128 || maxSize>8192) throw new IOException("Invalid maximum video size");
            this.maxSize=maxSize;
            AVCodec decoder = avcodec.avcodec_find_decoder(avcodec.AV_CODEC_ID_H264);
            if (decoder==null) throw new IOException("H.264 decoder unavailable");
            codec = avcodec.avcodec_alloc_context3(decoder);
            parser = avcodec.av_parser_init(avcodec.AV_CODEC_ID_H264);
            frame = avutil.av_frame_alloc();
            rgb = avutil.av_frame_alloc();
            packet = avcodec.av_packet_alloc();
            if (codec==null || parser==null || frame==null || rgb==null || packet==null ||
                    avcodec.avcodec_open2(codec,decoder,(PointerPointer)null)<0)
                throw new IOException("Cannot initialize H.264 decoder");
        }

        synchronized void feed(byte[] bytes) throws IOException {
            if (closed || bytes.length==0) return;
            byte[] padded = Arrays.copyOf(bytes, bytes.length+64);
            try (BytePointer data = new BytePointer(padded);
                 BytePointer parsed = new BytePointer(); IntPointer size = new IntPointer(1)) {
                int offset=0;
                while (offset<bytes.length && !STOPPING.get()) {
                    int used=avcodec.av_parser_parse2(parser,codec,parsed,size,
                        data.position(offset),bytes.length-offset,avutil.AV_NOPTS_VALUE,
                        avutil.AV_NOPTS_VALUE,0);
                    if (used<0) throw new IOException("Invalid H.264 stream");
                    offset+=used;
                    if (size.get()>0) {
                        packet.data(parsed).size(size.get());
                        int sent=avcodec.avcodec_send_packet(codec,packet);
                        if (sent<0) throw new IOException("H.264 packet rejected: "+sent);
                        while (avcodec.avcodec_receive_frame(codec,frame)==0) {
                            try { emitFrame(); } finally { avutil.av_frame_unref(frame); }
                        }
                        avcodec.av_packet_unref(packet);
                    }
                    if (used==0 && size.get()==0) break;
                }
            }
        }

        private void emitFrame() throws IOException {
            int w=frame.width(), h=frame.height();
            if (w<=0 || h<=0 || (long)w*h>20000000)
                throw new IOException("Unsupported video frame dimensions");
            Geometry dimensions=Geometry.fit(w,h,maxSize);
            int outWidth=dimensions.width, outHeight=dimensions.height;
            if (outWidth!=width || outHeight!=height) {
                avutil.av_frame_unref(rgb);
                rgb.width(outWidth).height(outHeight).format(avutil.AV_PIX_FMT_RGB24);
                if (avutil.av_frame_get_buffer(rgb,1)<0)
                    throw new IOException("Cannot allocate RGB frame");
                width=outWidth; height=outHeight;
            }
            scaler=swscale.sws_getCachedContext(scaler,w,h,frame.format(),outWidth,outHeight,
                    avutil.AV_PIX_FMT_RGB24,swscale.SWS_FAST_BILINEAR,null,null,(DoublePointer)null);
            if (scaler==null) throw new IOException("Cannot convert video frame");
            if (avutil.av_frame_make_writable(rgb)<0) throw new IOException("RGB frame not writable");
            swscale.sws_scale(scaler,frame.data(),frame.linesize(),0,h,rgb.data(),rgb.linesize());
            int stride=rgb.linesize(0), length=Math.multiplyExact(stride,outHeight);
            byte[] pixels=new byte[length];
            rgb.data(0).position(0).get(pixels);
            ByteArrayOutputStream body=new ByteArrayOutputStream(length+12);
            DataOutputStream header=new DataOutputStream(body);
            geometry=dimensions;
            header.writeInt(outWidth); header.writeInt(outHeight); header.writeInt(stride); header.write(pixels);
            HarmonyMirrorBridge.packet(2,body.toByteArray());
        }

        public synchronized void close() {
            if (closed) return;
            closed=true;
            if (scaler!=null) swscale.sws_freeContext(scaler);
            if (packet!=null) avcodec.av_packet_free(packet);
            if (rgb!=null) avutil.av_frame_free(rgb);
            if (frame!=null) avutil.av_frame_free(frame);
            if (parser!=null) avcodec.av_parser_close(parser);
            if (codec!=null) avcodec.avcodec_free_context(codec);
        }
    }
}
