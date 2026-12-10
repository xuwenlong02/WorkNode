/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.protobuf.ByteString
 *  io.grpc.CallOptions
 *  io.grpc.Channel
 *  io.grpc.ManagedChannel
 *  io.grpc.ManagedChannelBuilder
 *  io.grpc.stub.ClientCalls
 */
package com.huawei.hosscrcpy.api;

import com.google.protobuf.ByteString;
import com.huawei.hosscrcpy.a.a;
import com.huawei.hosscrcpy.a.c;
import com.huawei.hosscrcpy.a.e;
import com.huawei.hosscrcpy.a.g;
import com.huawei.hosscrcpy.a.h;
import com.huawei.hosscrcpy.a.i;
import com.huawei.hosscrcpy.api.HosRemoteConfig;
import com.huawei.hosscrcpy.api.ScreenCapCallback;
import com.huawei.hosscrcpy.api.Size;
import com.huawei.hosscrcpy.api.b;
import com.huawei.hosscrcpy.protocol.Scrcpy;
import com.huawei.hosscrcpy.protocol.ScrcpyServiceGrpc;
import io.grpc.CallOptions;
import io.grpc.Channel;
import io.grpc.ManagedChannel;
import io.grpc.ManagedChannelBuilder;
import io.grpc.stub.ClientCalls;
import java.io.File;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.ByteBuffer;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Timer;
import java.util.TimerTask;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class HosRemoteDevice {
    private int a = 5000;
    private String b = "hdc";
    private float c = 0.99f;
    private static final String d = "-s %s:%s list targets";
    private static final String e = "/system/bin/uitest start-daemon singleness --extension-name %s -p 5000 &";
    private static final String f = "/system/bin/uitest start-daemon singleness --extension-name %s %s &";
    private static final String g = "\"file /system/lib64/libCPHMediaEngine.z.so\"";
    private static final String h = "/data/local/tmp/%s";
    private static final String i = "/system/bin/uitest --version";
    private static final String j = "rm /data/local/tmp/%s";
    private static final String k = "127.0.0.1";
    private static final String l = "power-shell wakeup";
    private static final String m = "-s %s:%s -t %s file send %s %s";
    private static final String n = "\"kill -9 %s\"";
    private static final String o = "-s %s:%s -t %s fport rm tcp:%d tcp:%d";
    private static final String p = "-s %s:%s -t %s fport tcp:%d tcp:%d";
    private static final String q = "-s %s:%s -t %s fport rm tcp:%d localabstract:scrcpy_grpc_socket";
    private static final String r = "-s %s:%s -t %s fport tcp:%d localabstract:scrcpy_grpc_socket";
    private static final String s = "HosRemoteDevice";
    private static final Object t = new Object();
    private static final int u = 36000;
    private static final int v = 1000;
    private String w = "127.0.0.1";
    private String x = "8710";
    private static final Pattern y = Pattern.compile("width (\\d+), height (\\d+)");
    private static final Pattern z = Pattern.compile("width: (\\d+), height: (\\d+)");
    private ExecutorService A = Executors.newFixedThreadPool(1);
    private ExecutorService B = Executors.newFixedThreadPool(1);
    private ExecutorService C = Executors.newSingleThreadExecutor();
    private CountDownLatch D = new CountDownLatch(1);
    private int E = 0;
    private String F = "";
    private volatile Iterator<Scrcpy.ReplyMessage> G;
    private Size H = null;
    private b I = null;
    private volatile boolean J = false;
    private HosRemoteConfig K;
    public static final String MOUSE_LEFT = "mouseLeft";
    public static final String MOUSE_RIGHT = "mouseRight";
    public static final String MOUSE_MIDDLE = "mouseMiddle";
    private boolean L = false;
    private ScrcpyServiceGrpc.c M;
    private static final String N = com.huawei.hosscrcpy.a.a.b("libscrcpy/libscrcpy_server_emulator.z.so");
    private String O = "libscreen_casting.z.so";
    private boolean P = false;
    private volatile Timer Q = new Timer();

    public HosRemoteDevice(String string) {
        this.F = string;
        this.I = new b(this);
    }

    public HosRemoteDevice(String string, String string2) {
        this.F = string2;
        this.w = string;
        this.I = new b(this);
    }

    public HosRemoteDevice(HosRemoteConfig hosRemoteConfig) {
        this.F = hosRemoteConfig.getSn();
        this.w = hosRemoteConfig.getIp();
        this.K = hosRemoteConfig;
        this.b = hosRemoteConfig.getHdcPath();
        this.x = hosRemoteConfig.getHdcPort();
        this.c = hosRemoteConfig.getImageScaleSize();
        this.O = hosRemoteConfig.getExtensionName();
        this.L = hosRemoteConfig.isForceUseMobileSo();
        this.I = new b(this);
    }

    public int getScreenId() {
        if (this.K != null) {
            return this.K.getScreenId();
        }
        return 0;
    }

    public float getImageScaleSize() {
        return this.c;
    }

    public String getSn() {
        return this.F;
    }

    public void startCaptureScreen(ScreenCapCallback screenCapCallback) {
        boolean bl;
        boolean bl2;
        if (!this.isOnline()) {
            screenCapCallback.onException(new RuntimeException("can not found device"));
            return;
        }
        this.E = this.e();
        if (this.E == 0) {
            screenCapCallback.onException(new RuntimeException("get random server port failed"));
            return;
        }
        Object object = this.executeShellCommand(i, 5);
        Object object2 = "4.1.4.6".split("\\.");
        Object object3 = object2;
        Object object4 = object;
        com.huawei.hosscrcpy.a.c.b(s, "device uitest version : " + (String)object4);
        if (!(com.huawei.hosscrcpy.a.h.b((String)object4) ? true : com.huawei.hosscrcpy.a.i.a((String)object4, (String[])object3, "^\\d{1,3}.\\d{1,3}.\\d{1,3}.\\d{1,3}"))) {
            screenCapCallback.onException(new RuntimeException("system version is not supported, please upgrade system version!"));
            return;
        }
        this.B.shutdownNow();
        this.B = Executors.newFixedThreadPool(1);
        this.B.submit(() -> {
            this.I.a();
            HosRemoteDevice hosRemoteDevice = this;
            try {
                String string = hosRemoteDevice.I.g();
                if (com.huawei.hosscrcpy.a.h.c(string)) {
                    String[] stringArray = string.replace("][", ",").replace("[", "").replace("]", "");
                    if ((stringArray = stringArray.split(",")).length == 4) {
                        int n2 = Integer.parseInt(stringArray[1].trim());
                        int n3 = Integer.parseInt(stringArray[3].trim());
                        hosRemoteDevice.K.setVirtualHeight(n3 -= n2);
                        com.huawei.hosscrcpy.a.c.b(s, "virtual keyboard bounds: " + string + ", height: " + n3);
                    }
                }
            }
            catch (Exception exception) {
                com.huawei.hosscrcpy.a.c.c(s, "get virtual keyboard height error: " + exception);
            }
            this.D.countDown();
        });
        object2 = String.format(h, this.O);
        String string = this.executeShellCommand(String.format("md5sum %s", object2), 8);
        string = string.split("\\s+")[0].trim();
        com.huawei.hosscrcpy.a.c.b(s, String.format("device %s md5 : %s", object2, string));
        this.P = com.huawei.hosscrcpy.api.b.a("6.0.2.1", (String)object) < 0;
        object = this.P ? com.huawei.hosscrcpy.a.g.b() : com.huawei.hosscrcpy.a.g.c();
        object2 = this.P ? com.huawei.hosscrcpy.a.g.d() : com.huawei.hosscrcpy.a.g.a();
        HashMap<String, String> hashMap = com.huawei.hosscrcpy.a.g.c();
        HashMap<String, String> hashMap2 = com.huawei.hosscrcpy.a.g.b();
        object4 = this;
        object3 = ((HosRemoteDevice)object4).executeShellCommand(g, 5);
        com.huawei.hosscrcpy.a.c.b(s, "check cloud device resource result :" + (String)object3);
        boolean bl3 = bl2 = com.huawei.hosscrcpy.a.h.c((String)object3) && !((String)object3).contains("No such file or directory");
        if (!this.L && string.equals(N)) {
            com.huawei.hosscrcpy.a.c.b(s, "device so is cloud resource ");
            this.h();
            this.a();
            if (this.b().isEmpty()) {
                screenCapCallback.onException(new RuntimeException("can not find scrcpy pid"));
                this.c();
                return;
            }
            bl = true;
        } else if (bl2 && !this.L) {
            com.huawei.hosscrcpy.a.c.b(s, "device so is cloud resource ");
            this.h();
            this.a(bl2, "");
            this.a();
            if (this.b().isEmpty()) {
                screenCapCallback.onException(new RuntimeException("can not find scrcpy pid"));
                this.c();
                return;
            }
            bl = true;
        } else if (hashMap.containsKey(string) || hashMap2.containsKey(string)) {
            this.h();
            this.a();
            this.P = hashMap2.containsKey(string);
            if (!this.b().isEmpty()) {
                HosRemoteDevice hosRemoteDevice = this;
                hosRemoteDevice.a(hosRemoteDevice.P);
                this.J = false;
                com.huawei.hosscrcpy.a.c.b(s, "enter createChannel");
                this.Q.cancel();
                this.Q = new Timer(true);
                this.Q.schedule((TimerTask)new com.huawei.hosscrcpy.api.a(this, (HashMap)object, (List)object2, screenCapCallback), 5000L);
                this.A.shutdownNow();
                this.A = Executors.newFixedThreadPool(1);
                this.a(screenCapCallback);
                return;
            }
            bl = this.a(string, (HashMap<String, String>)object, (List<String>)object2);
        } else {
            com.huawei.hosscrcpy.a.c.b(s, "not found match md5");
            if (!this.L && bl2) {
                this.h();
                this.a(bl2, "");
                this.a();
                if (this.b().isEmpty()) {
                    screenCapCallback.onException(new RuntimeException("can not find scrcpy pid"));
                    this.c();
                    return;
                }
                bl = true;
            } else {
                bl = this.a(string, (HashMap<String, String>)object, (List<String>)object2);
            }
        }
        if (!bl) {
            this.c();
            screenCapCallback.onException(new RuntimeException("can not find scrcpy pid"));
            return;
        }
        HosRemoteDevice hosRemoteDevice = this;
        hosRemoteDevice.a(hosRemoteDevice.P);
        this.J = false;
        com.huawei.hosscrcpy.a.c.b(s, "enter createChannel");
        this.A.shutdownNow();
        this.A = Executors.newFixedThreadPool(1);
        this.a(screenCapCallback);
    }

    private boolean a(String string, HashMap<String, String> hashMap, List<String> list) {
        boolean bl = false;
        if (hashMap.size() == 1) {
            bl = this.b(list.get(0));
        } else {
            for (int i2 = list.size() - 1; i2 >= 0; --i2) {
                String string2 = list.get(i2);
                String string3 = "";
                for (Map.Entry<String, String> entry : hashMap.entrySet()) {
                    if (!string2.equals(entry.getValue())) continue;
                    string3 = entry.getKey();
                    break;
                }
                if (!string3.equals(string) && (bl = this.b(string2))) break;
            }
        }
        return bl;
    }

    private void a(boolean bl, String string) {
        com.huawei.hosscrcpy.a.c.b(s, "push scrcpy resource");
        if (bl) {
            com.huawei.hosscrcpy.a.c.b(s, "push cloud device resource");
            this.a("libscrcpy/libscrcpy_server_emulator.z.so");
            return;
        }
        this.a(string);
    }

    private void a() {
        String string;
        com.huawei.hosscrcpy.a.c.b(s, "enter startScrcpy");
        if (!this.b().isEmpty()) {
            com.huawei.hosscrcpy.a.c.b(s, "check scrcpy pid exist");
            return;
        }
        this.d();
        if (this.K != null) {
            string = this.K.getParams();
            string = String.format(Locale.ENGLISH, f, this.O, string);
            this.a = this.K.getPort();
        } else {
            string = String.format(Locale.ENGLISH, e, this.O);
            this.a = 5000;
        }
        com.huawei.hosscrcpy.a.c.b(s, "startScrcpy cmd " + string);
        this.executeShellCommand(string, 5);
        com.huawei.hosscrcpy.a.c.b(s, "start scrcpy finish");
    }

    private void a(ScreenCapCallback screenCapCallback) {
        this.A.submit(() -> {
            ManagedChannel managedChannel = null;
            try {
                String string = String.format(Locale.ENGLISH, "%s:%d", this.getIp(), this.E);
                com.huawei.hosscrcpy.a.c.b(s, "enter build channel");
                Thread.sleep(1000L);
                managedChannel = ManagedChannelBuilder.forTarget((String)string).usePlaintext().maxInboundMessageSize(0x6400000).build();
                this.M = ScrcpyServiceGrpc.a(managedChannel);
                com.huawei.hosscrcpy.a.c.b(s, "enter start channel");
                Scrcpy.Empty empty = Scrcpy.Empty.getDefaultInstance();
                ScrcpyServiceGrpc.c c2 = this.M;
                this.G = ClientCalls.blockingServerStreamingCall((Channel)c2.getChannel(), ScrcpyServiceGrpc.a(), (CallOptions)c2.getCallOptions(), (Object)empty);
                com.huawei.hosscrcpy.a.c.b(s, "finish start channel");
                boolean bl = false;
                CompletableFuture.runAsync(() -> this.executeShellCommand(l, 5));
                com.huawei.hosscrcpy.a.c.b(s, "execute wakeup 1");
                screenCapCallback.onReady();
                com.huawei.hosscrcpy.a.c.b(s, "onReady done");
                while (!this.J && this.G != null && this.G.hasNext()) {
                    if (!bl) {
                        if (this.Q != null) {
                            this.Q.cancel();
                        }
                        bl = true;
                        CompletableFuture.runAsync(() -> this.executeShellCommand(l, 5));
                        com.huawei.hosscrcpy.a.c.b(s, "execute wakeup 2");
                    }
                    Scrcpy.ReplyMessage replyMessage = this.G.next();
                    ByteString byteString = replyMessage.getPayloadMap().get("data").getValBytes();
                    ByteBuffer byteBuffer = ByteBuffer.wrap(byteString.toByteArray());
                    screenCapCallback.onData(byteBuffer);
                }
                com.huawei.hosscrcpy.a.c.b(s, "screen exit");
                if (managedChannel == null) return;
            }
            catch (Exception exception) {
                com.huawei.hosscrcpy.a.c.b(s, "createChannel error : " + exception);
                boolean bl = this.J;
                if (managedChannel != null) {
                    managedChannel.shutdownNow();
                }
                this.stopCaptureScreen();
                if (bl) return;
                if (this.Q != null) {
                    this.Q.cancel();
                }
                screenCapCallback.onException(exception);
                return;
            }
            finally {
                if (managedChannel == null) return;
                managedChannel.shutdownNow();
            }
            managedChannel.shutdownNow();
            return;
        });
    }

    private void a(String string) {
        Object object = System.getProperty("java.io.tmpdir");
        Object object2 = String.format(h, this.O);
        if (!new File((String)object).exists()) {
            com.huawei.hosscrcpy.a.c.b(s, "temp folder not exist");
            return;
        }
        object = com.huawei.hosscrcpy.a.a.a(string);
        if (object == null) {
            return;
        }
        try {
            Object object3 = this.executeShellCommand(String.format("md5sum %s", object2), 8);
            String string2 = com.huawei.hosscrcpy.a.a.a((File)object);
            object3 = ((String)object3).split("\\s+")[0].trim();
            com.huawei.hosscrcpy.a.c.b(s, String.format("device %s md5 : %s", object2, object3));
            com.huawei.hosscrcpy.a.c.b(s, String.format("local %s md5 : %s", ((File)object).getName(), string2));
            if (((String)object3).equals(string2)) {
                return;
            }
            this.d();
            object2 = String.format(Locale.ENGLISH, j, this.O);
            this.executeShellCommand((String)object2, 5);
            object2 = String.format(h, this.O);
            object2 = String.format(Locale.ENGLISH, m, this.w, this.x, this.F, ((File)object).getPath(), object2);
            object2 = this.c((String)object2);
            object3 = new e();
            object2 = ((e)object3).a((List<String>)object2, null, false, true);
            com.huawei.hosscrcpy.a.c.b(s, String.format("push %s result %s", string, object2));
            return;
        }
        catch (Exception exception) {
            com.huawei.hosscrcpy.a.c.b(s, "copy scrcpy resources error : " + exception);
            return;
        }
        finally {
            ((File)object).delete();
        }
    }

    private List<String> b() {
        ArrayList<String> arrayList = new ArrayList<String>();
        String[] stringArray = this.executeShellCommand("\"ps -ef | grep singleness\"", 8);
        for (String string : stringArray.split(System.lineSeparator())) {
            if (!string.contains("singleness") || !string.contains(this.O) && !string.contains("-p " + this.a) || !string.contains("extension-name") || string.contains("grep")) continue;
            arrayList.add(string.split("\\s+")[1]);
        }
        return arrayList;
    }

    private void a(boolean bl) {
        Object object = t;
        synchronized (object) {
            Object object2 = String.format(Locale.ENGLISH, p, this.w, this.x, this.F, this.E, this.a);
            if (bl) {
                object2 = String.format(Locale.ENGLISH, r, this.w, this.x, this.F, this.E);
            }
            Object object3 = this.c((String)object2);
            object2 = new e();
            object3 = ((e)object2).a((List<String>)object3, null, false, false, 3L);
            com.huawei.hosscrcpy.a.c.b(s, String.format(Locale.ENGLISH, "createForward result: %s", object3));
            return;
        }
    }

    private void c() {
        if (this.E == 0) {
            return;
        }
        List<String> list = String.format(Locale.ENGLISH, o, this.w, this.x, this.F, this.E, this.a);
        list = this.c((String)((Object)list));
        e e2 = new e();
        e2.a(list, null, false, false, 3L);
        list = String.format(Locale.ENGLISH, q, this.w, this.x, this.F, this.E);
        list = this.c((String)((Object)list));
        e2.a(list, null, false, false, 3L);
    }

    private void d() {
        try {
            Object object = this.b();
            if (!object.isEmpty()) {
                object = object.iterator();
                while (object.hasNext()) {
                    String string = (String)object.next();
                    string = String.format(Locale.ENGLISH, n, string);
                    this.executeShellCommand(string, 5);
                }
            }
        }
        catch (Exception exception) {
            com.huawei.hosscrcpy.a.c.b(s, "stop scrcpy server fail");
        }
        com.huawei.hosscrcpy.a.c.b(s, "stop scrcpy service");
    }

    public void stopCaptureScreen() {
        this.stopCaptureScreen(true);
    }

    public void stopCaptureScreen(boolean bl) {
        try {
            this.J = true;
            this.c();
            this.d();
            this.I.a(true);
            if (bl) {
                this.I.c();
                this.B.shutdownNow();
            }
            return;
        }
        catch (Exception exception) {
            com.huawei.hosscrcpy.a.c.c(s, "stopCaptureScreen error:" + exception);
            return;
        }
    }

    private int e() {
        CompletableFuture<Integer> completableFuture = CompletableFuture.supplyAsync(() -> {
            int n2 = 0;
            try {
                n2 = HosRemoteDevice.a(36000, 1000);
                if (!k.equals(this.w)) {
                    if (!this.a(n2)) {
                        throw new RuntimeException(n2 + " port was used!");
                    }
                } else {
                    ServerSocket serverSocket = new ServerSocket(n2);
                    serverSocket.close();
                }
                return n2;
            }
            catch (Exception exception) {
                com.huawei.hosscrcpy.a.c.c(s, "getRandomServerPort 1 fail, port:" + n2);
                try {
                    n2 = HosRemoteDevice.a(36000, 1000);
                    if (!k.equals(this.w)) {
                        if (!this.a(n2)) {
                            throw new RuntimeException(n2 + " port was used!");
                        }
                    } else {
                        ServerSocket serverSocket = new ServerSocket(n2);
                        serverSocket.close();
                    }
                    return n2;
                }
                catch (Exception exception2) {
                    com.huawei.hosscrcpy.a.c.c(s, "getRandomServerPort 2 fail, port:" + n2);
                    return 0;
                }
            }
        });
        try {
            return completableFuture.get(4L, TimeUnit.SECONDS);
        }
        catch (Exception exception) {
            com.huawei.hosscrcpy.a.c.a(s, "getRandomServerPort error", exception);
            return HosRemoteDevice.a(36000, 1000);
        }
    }

    private boolean a(int n2) {
        Socket socket = new Socket();
        Throwable throwable = null;
        try {
            socket.connect(new InetSocketAddress(this.w, n2));
        }
        catch (Throwable throwable2) {
            try {
                try {
                    Throwable throwable3 = throwable2;
                    throwable = throwable2;
                    throw throwable3;
                }
                catch (Throwable throwable4) {
                    if (throwable != null) {
                        try {
                            socket.close();
                        }
                        catch (Throwable throwable5) {
                            throwable.addSuppressed(throwable5);
                        }
                    } else {
                        socket.close();
                    }
                    throw throwable4;
                }
            }
            catch (Exception exception) {
                return true;
            }
        }
        socket.close();
        return false;
    }

    private static int a(int n2, int n3) {
        return new SecureRandom().nextInt(1000) + 36000;
    }

    public String executeShellCommand(String object, int n2) {
        object = String.format(Locale.ENGLISH, "-s %s:%s -t %s shell %s", this.w, this.x, this.F, object);
        object = this.c((String)object);
        e e2 = new e();
        return e2.a((List<String>)object, null, false, false, n2);
    }

    public Size getScreenSize(boolean bl) {
        if (this.H != null && !bl) {
            return this.H;
        }
        if (!this.isOnline()) {
            throw new RuntimeException("can not found device");
        }
        String[] stringArray = this.executeShellCommand("snapshot_display -f /data/local/tmp/screen.jpeg", 5);
        com.huawei.hosscrcpy.a.c.b(s, String.format(Locale.ENGLISH, "get screenshot info : %s", new Object[]{stringArray}));
        stringArray = stringArray.split("\n");
        int n2 = stringArray.length;
        for (int i2 = 0; i2 < n2; ++i2) {
            Object object = stringArray[i2];
            Matcher matcher = y.matcher((CharSequence)object);
            object = z.matcher((CharSequence)object);
            if (matcher.find()) {
                int n3 = Integer.parseInt(matcher.group(1));
                n2 = Integer.parseInt(matcher.group(2));
                this.H = new Size(n3, n2);
                return this.H;
            }
            if (!((Matcher)object).find()) continue;
            int n4 = Integer.parseInt(((Matcher)object).group(1));
            n2 = Integer.parseInt(((Matcher)object).group(2));
            this.H = new Size(n4, n2);
            return this.H;
        }
        this.H = new Size(1344, 2776);
        return this.H;
    }

    private static boolean a(String string, String[] stringArray) {
        com.huawei.hosscrcpy.a.c.b(s, "device uitest version : " + string);
        if (com.huawei.hosscrcpy.a.h.b(string)) {
            return true;
        }
        return com.huawei.hosscrcpy.a.i.a(string, stringArray, "^\\d{1,3}.\\d{1,3}.\\d{1,3}.\\d{1,3}");
    }

    public boolean isOnline() {
        Object object = String.format(d, this.w, this.x);
        object = this.c((String)object);
        e e2 = new e();
        boolean bl = ((String)(object = e2.a((List<String>)object, null, false, false, 5L))).contains(this.F);
        if (!bl) {
            com.huawei.hosscrcpy.a.c.b(s, "device not online");
        }
        return bl;
    }

    public void onTouchDown(int n2, int n3) {
        if (this.I != null) {
            this.I.a(n2, n3);
        }
    }

    public void onTouchUp(int n2, int n3) {
        if (this.I != null) {
            this.I.b(n2, n3);
        }
    }

    public void onTouchMove(int n2, int n3) {
        if (this.I != null) {
            this.I.c(n2, n3);
        }
    }

    public void onMouseUp(String string, int n2, int n3) {
        if (this.I != null) {
            if (MOUSE_LEFT.equals(string)) {
                this.I.b(MOUSE_LEFT, n2, n3);
                return;
            }
            if (MOUSE_MIDDLE.equals(string)) {
                this.I.b(MOUSE_MIDDLE, n2, n3);
                return;
            }
            if (MOUSE_RIGHT.equals(string)) {
                this.I.b(MOUSE_RIGHT, n2, n3);
            }
        }
    }

    public void onMouseMove(String string, int n2, int n3) {
        if (this.I != null) {
            if (MOUSE_LEFT.equals(string)) {
                this.I.c(MOUSE_LEFT, n2, n3);
                return;
            }
            if (MOUSE_MIDDLE.equals(string)) {
                this.I.c(MOUSE_MIDDLE, n2, n3);
                return;
            }
            if (MOUSE_RIGHT.equals(string)) {
                this.I.c(MOUSE_RIGHT, n2, n3);
                return;
            }
            this.I.c(null, n2, n3);
        }
    }

    public void onMouseDown(String string, int n2, int n3) {
        if (this.I != null) {
            if (MOUSE_LEFT.equals(string)) {
                this.I.a(MOUSE_LEFT, n2, n3);
                return;
            }
            if (MOUSE_MIDDLE.equals(string)) {
                this.I.a(MOUSE_MIDDLE, n2, n3);
                return;
            }
            if (MOUSE_RIGHT.equals(string)) {
                this.I.a(MOUSE_RIGHT, n2, n3);
            }
        }
    }

    public void onMouseWheelUp(int n2, int n3) {
        if (this.I != null) {
            this.I.d(n2, n3);
        }
    }

    public void onMouseWheelDown(int n2, int n3) {
        if (this.I != null) {
            this.I.e(n2, n3);
        }
    }

    public void onMouseWheelStop(int n2, int n3) {
        if (this.I != null) {
            this.I.f(n2, n3);
        }
    }

    public String getLayout() {
        if (this.I != null) {
            return this.I.d();
        }
        return null;
    }

    public void invokeGenerateLayout(String string) {
        if (this.I != null) {
            this.I.a(string);
        }
    }

    public void setRotationHorizontal() {
        if (this.I != null) {
            this.I.e();
        }
    }

    public void setRotationVertical() {
        if (this.I != null) {
            this.I.f();
        }
    }

    public String getIp() {
        return this.w;
    }

    public void stopImageScreenCapture() {
        if (this.I != null) {
            if (!this.I.b()) {
                this.I.a();
            }
            this.I.h();
        }
        if (this.C != null) {
            this.C.shutdownNow();
            try {
                this.C.awaitTermination(1L, TimeUnit.SECONDS);
                return;
            }
            catch (InterruptedException interruptedException) {
                Thread.currentThread().interrupt();
            }
        }
    }

    public void startImageScreenCapture(ScreenCapCallback screenCapCallback) {
        if (this.I != null) {
            if (!this.I.b()) {
                com.huawei.hosscrcpy.a.c.b(s, "uitest not running");
                this.I.a();
            }
            if (this.C != null) {
                this.C.shutdownNow();
                try {
                    this.C.awaitTermination(1L, TimeUnit.SECONDS);
                }
                catch (InterruptedException interruptedException) {
                    Thread.currentThread().interrupt();
                }
            }
            this.C = Executors.newSingleThreadExecutor();
            this.C.submit(() -> this.I.a(screenCapCallback));
            return;
        }
        com.huawei.hosscrcpy.a.c.b(s, "uitestServer is null");
    }

    private boolean f() {
        String string = this.executeShellCommand(g, 5);
        com.huawei.hosscrcpy.a.c.b(s, "check cloud device resource result :" + string);
        return com.huawei.hosscrcpy.a.h.c(string) && !string.contains("No such file or directory");
    }

    public String getHdcPath() {
        return this.b;
    }

    public String getHdcPort() {
        return this.x;
    }

    private boolean b(String string) {
        if (this.b().isEmpty()) {
            com.huawei.hosscrcpy.a.c.b(s, "start scrcpy fail, try to use " + string);
            this.a(false, string);
            this.a();
            boolean bl = this.b().isEmpty();
            return !bl;
        }
        return true;
    }

    private List<String> c(String string) {
        ArrayList<String> arrayList = new ArrayList<String>();
        arrayList.add(this.b);
        arrayList.addAll(Arrays.asList(string.split(" ")));
        return arrayList;
    }

    public void requestIDRFrame() {
        if (this.M != null) {
            try {
                Scrcpy.Empty empty = Scrcpy.Empty.getDefaultInstance();
                ScrcpyServiceGrpc.c c2 = this.M;
                Scrcpy.ReplyEndMessage cfr_ignored_0 = (Scrcpy.ReplyEndMessage)ClientCalls.blockingUnaryCall((Channel)c2.getChannel(), ScrcpyServiceGrpc.c(), (CallOptions)c2.getCallOptions(), (Object)empty);
                return;
            }
            catch (Exception exception) {
                com.huawei.hosscrcpy.a.c.c(s, "request IDRFrame failed: " + exception);
            }
        }
    }

    private void g() {
        try {
            String string = this.I.g();
            if (com.huawei.hosscrcpy.a.h.c(string)) {
                String[] stringArray = string.replace("][", ",").replace("[", "").replace("]", "");
                if ((stringArray = stringArray.split(",")).length == 4) {
                    int n2 = Integer.parseInt(stringArray[1].trim());
                    int n3 = Integer.parseInt(stringArray[3].trim());
                    this.K.setVirtualHeight(n3 -= n2);
                    com.huawei.hosscrcpy.a.c.b(s, "virtual keyboard bounds: " + string + ", height: " + n3);
                }
            }
            return;
        }
        catch (Exception exception) {
            com.huawei.hosscrcpy.a.c.c(s, "get virtual keyboard height error: " + exception);
            return;
        }
    }

    private void h() {
        try {
            this.D.await();
            return;
        }
        catch (InterruptedException interruptedException) {
            com.huawei.hosscrcpy.a.c.c(s, "wait for virtualHeight init interrupted: " + interruptedException);
            Thread.currentThread().interrupt();
            return;
        }
    }

    static /* synthetic */ boolean a(HosRemoteDevice hosRemoteDevice) {
        return hosRemoteDevice.P;
    }

    static /* synthetic */ void a(HosRemoteDevice hosRemoteDevice, boolean bl) {
        hosRemoteDevice.a(bl);
    }

    static /* synthetic */ String b(HosRemoteDevice hosRemoteDevice) {
        return hosRemoteDevice.O;
    }

    static /* synthetic */ boolean a(HosRemoteDevice hosRemoteDevice, String string, HashMap hashMap, List list) {
        return hosRemoteDevice.a(string, hashMap, list);
    }

    static /* synthetic */ boolean b(HosRemoteDevice hosRemoteDevice, boolean bl) {
        hosRemoteDevice.J = false;
        return false;
    }

    static /* synthetic */ ExecutorService c(HosRemoteDevice hosRemoteDevice) {
        return hosRemoteDevice.A;
    }

    static /* synthetic */ ExecutorService a(HosRemoteDevice hosRemoteDevice, ExecutorService executorService) {
        hosRemoteDevice.A = executorService;
        return hosRemoteDevice.A;
    }

    static /* synthetic */ void a(HosRemoteDevice hosRemoteDevice, ScreenCapCallback screenCapCallback) {
        hosRemoteDevice.a(screenCapCallback);
    }

    static /* synthetic */ b d(HosRemoteDevice hosRemoteDevice) {
        return hosRemoteDevice.I;
    }
}

