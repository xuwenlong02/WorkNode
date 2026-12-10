/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson.JSONArray
 *  com.alibaba.fastjson.JSONObject
 */
package com.huawei.hosscrcpy.api;

import com.alibaba.fastjson.JSONArray;
import com.alibaba.fastjson.JSONObject;
import com.huawei.hosscrcpy.a.c;
import com.huawei.hosscrcpy.a.e;
import com.huawei.hosscrcpy.a.h;
import com.huawei.hosscrcpy.api.HosRemoteDevice;
import com.huawei.hosscrcpy.api.ScreenCapCallback;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.SocketOption;
import java.net.SocketTimeoutException;
import java.net.StandardSocketOptions;
import java.nio.Buffer;
import java.nio.ByteBuffer;
import java.nio.channels.ClosedByInterruptException;
import java.nio.channels.SocketChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.OpenOption;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Objects;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

final class b {
    private static final String a = "/data/local/tmp/agent.so";
    private static final String b = "rm /data/local/tmp/agent.so";
    private static String c = "cat /data/local/tmp/agent.so | grep -a UITEST_AGENT_LIBRARY ";
    private static final String d = "file /system/bin/uitest";
    private static final String e = "/system/bin/uitest start-daemon singleness &";
    private static final String f = "/system/bin/uitest --version";
    private static final String g = "-s %s:%s -t %s file send %s %s";
    private static final String h = "\"kill -9 %s\"";
    private static final String i = "-s %s:%s -t %s fport rm tcp:%d tcp:%d";
    private static final String j = "-s %s:%s -t %s fport tcp:%d tcp:%d";
    private static final String k = "-s %s:%s -t %s fport tcp:%d localabstract:uitest_socket";
    private static final String l = "-s %s:%s -t %s fport rm tcp:%d localabstract:uitest_socket";
    private static final String m = "\"ps -ef | grep uitest\"";
    private static final String n = "UitestServer";
    private static final String o = "5.1.1.3";
    private static final String p = "uitest_agent_1.1.3.so";
    private static final String q = "uitest_agent_1.1.5.so";
    private static final String r = "uitest_agent_1.1.12.so";
    private static final String s = "uitest_agent_1.2.3.so";
    private static final String t = "uitest_agent_x86_1.1.12.so";
    private Socket u;
    private Socket v;
    private static final int w = 8012;
    private String x = "hdc";
    private final String y;
    private final String z;
    private final String A;
    private int B = -1;
    private int C = -1;
    private int D = -1;
    private static final e E = new e();
    private volatile boolean F = false;
    private volatile boolean G = false;
    private final HosRemoteDevice H;
    private boolean I = false;
    private volatile boolean J = false;
    private static byte[] K = "_uitestkit_rpc_message_head_".getBytes(StandardCharsets.UTF_8);
    private static byte[] L = "_uitestkit_rpc_message_tail_".getBytes(StandardCharsets.UTF_8);
    private static final int M = 0x400000;
    private static int N = 4;
    private static int O = 4;
    private static int P = K.length + 4 + 4 + L.length;
    private static int Q = 0xA00000;
    private final byte[] R = new byte[0xA00000];
    private final byte[] S = new byte[0x5000000];
    private ScreenCapCallback T;
    private volatile boolean U = false;

    public b(HosRemoteDevice hosRemoteDevice) {
        this.H = hosRemoteDevice;
        this.y = hosRemoteDevice.getSn();
        this.z = hosRemoteDevice.getIp();
        this.A = hosRemoteDevice.getHdcPort();
        this.x = hosRemoteDevice.getHdcPath();
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    public final void a() {
        boolean bl;
        block45: {
            String[] stringArray;
            Object object;
            String string;
            String[] stringArray2;
            Object object2;
            Object object3;
            block43: {
                block47: {
                    block49: {
                        block48: {
                            int n2;
                            Object object4;
                            Object object5;
                            block42: {
                                block46: {
                                    if (!this.H.isOnline()) {
                                        throw new RuntimeException("can not found device");
                                    }
                                    com.huawei.hosscrcpy.a.c.b(n, "start initSoResource");
                                    object3 = this;
                                    this.I = false;
                                    object2 = ((b)object3).H.executeShellCommand(d, 5);
                                    stringArray2 = ((b)object3).H.executeShellCommand(f, 5);
                                    com.huawei.hosscrcpy.a.c.b(n, "device uitest version : " + (String)stringArray2);
                                    if (com.huawei.hosscrcpy.a.h.a((String)object2) && ((String)object2).contains("x86_64")) {
                                        object2 = t;
                                    } else if (com.huawei.hosscrcpy.api.b.a("5.1.1.2", (String)stringArray2) >= 0) {
                                        object2 = p;
                                    } else if (com.huawei.hosscrcpy.api.b.a(o, (String)stringArray2) == 0) {
                                        object2 = q;
                                    } else if (com.huawei.hosscrcpy.api.b.a("6.0.2.1", (String)stringArray2) >= 0) {
                                        object2 = r;
                                    } else {
                                        ((b)object3).I = true;
                                        object2 = s;
                                    }
                                    stringArray2 = Pattern.compile("\\d{1,3}[.]\\d{1,3}[.]\\d{1,3}");
                                    String string2 = object2;
                                    string = string2.substring(string2.lastIndexOf("_") + 1, ((String)object2).lastIndexOf("."));
                                    com.huawei.hosscrcpy.a.c.b(n, "local agent version :" + string);
                                    object = System.getProperty("java.io.tmpdir");
                                    if (new File((String)object).exists()) break block46;
                                    com.huawei.hosscrcpy.a.c.b(n, "temp folder not exist");
                                    break block43;
                                }
                                try {
                                    stringArray = File.createTempFile((String)object2, "");
                                    object2 = object3.getClass().getClassLoader().getResourceAsStream((String)object2);
                                    object5 = null;
                                    try {
                                        block41: {
                                            object = Files.newOutputStream(stringArray.toPath(), new OpenOption[0]);
                                            object4 = null;
                                            try {
                                                byte[] byArray = new byte[1024];
                                                if (object2 != null) {
                                                    int n3;
                                                    while ((n3 = ((InputStream)object2).read(byArray)) != -1) {
                                                        ((OutputStream)object).write(byArray, 0, n3);
                                                    }
                                                }
                                                if (object == null) break block41;
                                            }
                                            catch (Throwable throwable) {
                                                try {
                                                    Throwable throwable2 = throwable;
                                                    object4 = throwable;
                                                    throw throwable2;
                                                }
                                                catch (Throwable throwable3) {
                                                    if (object == null) throw throwable3;
                                                    if (object4 == null) {
                                                        ((OutputStream)object).close();
                                                        throw throwable3;
                                                    }
                                                    try {
                                                        ((OutputStream)object).close();
                                                        throw throwable3;
                                                    }
                                                    catch (Throwable throwable4) {
                                                        ((Throwable)object4).addSuppressed(throwable4);
                                                        throw throwable3;
                                                    }
                                                }
                                            }
                                            ((OutputStream)object).close();
                                        }
                                        if (object2 == null) break block42;
                                    }
                                    catch (Throwable throwable) {
                                        try {
                                            object = throwable;
                                            object5 = throwable;
                                            throw object;
                                        }
                                        catch (Throwable throwable5) {
                                            if (object2 == null) throw throwable5;
                                            if (object5 == null) {
                                                ((InputStream)object2).close();
                                                throw throwable5;
                                            }
                                            try {
                                                ((InputStream)object2).close();
                                                throw throwable5;
                                            }
                                            catch (Throwable throwable6) {
                                                ((Throwable)object5).addSuppressed(throwable6);
                                                throw throwable5;
                                            }
                                        }
                                    }
                                    ((InputStream)object2).close();
                                }
                                catch (Exception exception) {
                                    com.huawei.hosscrcpy.a.c.b(n, "copy uitest resource error" + exception.getMessage());
                                    break block43;
                                }
                            }
                            object2 = ((b)object3).H.executeShellCommand("cat /data/local/tmp/agent.so | grep -a UITEST_AGENT_LIBRARY ", 5);
                            object5 = ((String)object2).trim();
                            com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "get agent.so version : %s", object5));
                            if (((String)object5).contains("#")) {
                                Object object6 = object5;
                                object5 = ((String)object6).substring(((String)object6).indexOf("#") + 1);
                            }
                            object4 = ((Matcher)(object = stringArray2.matcher((CharSequence)object5))).find() ? ((Matcher)object).group() : "0.0.0";
                            boolean bl2 = false;
                            com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "local agent version %s, device agent version %s", string, object4));
                            String[] stringArray3 = string.split("\\.");
                            stringArray2 = ((String)object4).split("\\.");
                            int n4 = Math.min(stringArray3.length, stringArray2.length);
                            for (n2 = 0; n2 < n4; ++n2) {
                                if (Integer.parseInt(stringArray3[n2]) > Integer.parseInt(stringArray2[n2])) {
                                    bl2 = true;
                                    break;
                                }
                                if (Integer.parseInt(stringArray3[n2]) < Integer.parseInt(stringArray2[n2])) break;
                            }
                            n2 = 0;
                            if (!Objects.equals(stringArray3[1], stringArray2[1])) {
                                bl2 = true;
                                n2 = 1;
                            }
                            if (!bl2) break block47;
                            com.huawei.hosscrcpy.a.c.b(n, "need update agent.so");
                            if (n2 == 0) break block48;
                            com.huawei.hosscrcpy.a.c.b(n, "need force stop uitest");
                            object2 = ((b)object3).n();
                            ((b)object3).H.executeShellCommand(String.format("kill -9 %s", object2), 5);
                            break block49;
                        }
                        if (com.huawei.hosscrcpy.a.h.a(((b)object3).n())) break block43;
                    }
                    ((b)object3).H.executeShellCommand(b, 5);
                    com.huawei.hosscrcpy.a.c.b(n, "remove agent");
                    try {
                        object2 = String.format(Locale.ENGLISH, g, ((b)object3).z, ((b)object3).A, ((b)object3).y, stringArray.getCanonicalPath(), a);
                        object3 = ((b)object3).e((String)object2);
                        com.huawei.hosscrcpy.a.c.b(n, E.a((List<String>)object3, null, true, false));
                    }
                    catch (IOException iOException) {
                        com.huawei.hosscrcpy.a.c.b(n, "get local agent.so CanonicalPath fail : " + iOException);
                        break block43;
                    }
                    finally {
                        stringArray.delete();
                    }
                    com.huawei.hosscrcpy.a.c.b(n, "Update agent finish.");
                    break block43;
                }
                stringArray.delete();
                com.huawei.hosscrcpy.a.c.b(n, "Device agent is up to date!");
            }
            com.huawei.hosscrcpy.a.c.b(n, "start startUitest");
            this.i();
            com.huawei.hosscrcpy.a.c.b(n, "start startUitestService");
            object3 = this;
            object2 = ((b)object3).H.executeShellCommand("cat /data/local/tmp/agent.so | grep -a UITEST_AGENT_LIBRARY ", 5);
            object2 = ((String)object2).trim();
            if (((String)object2).contains("#")) {
                Object object7 = object2;
                object2 = ((String)object7).substring(((String)object7).indexOf("#") + 1);
            }
            com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "get agent.so version : %s", object2));
            stringArray2 = Pattern.compile("\\d{1,3}[.]\\d{1,3}[.]\\d{1,3}");
            stringArray2 = stringArray2.matcher((CharSequence)object2);
            string = stringArray2.find() ? stringArray2.group() : "0.0.0";
            object = "1.2.0".split("\\.");
            stringArray = string.split("\\.");
            int n5 = Math.min(((String[])object).length, stringArray.length);
            for (int i2 = 0; i2 < n5; ++i2) {
                if (Integer.parseInt((String)object[i2]) > Integer.parseInt(stringArray[i2])) {
                    bl = false;
                    break block45;
                } else {
                    if (Integer.parseInt((String)object[i2]) >= Integer.parseInt(stringArray[i2])) continue;
                    bl = true;
                }
                break block45;
            }
            com.huawei.hosscrcpy.a.c.b(n, "use sec connect");
            bl = true;
        }
        ((b)object3).I = bl;
        this.m();
        this.F = true;
        this.G = true;
        com.huawei.hosscrcpy.a.c.b(n, "start startUiTestServer end ");
    }

    public final boolean b() {
        return this.G;
    }

    private void i() {
        List<String> list = this.j();
        if (list.isEmpty()) {
            com.huawei.hosscrcpy.a.c.b(n, "start uitest ...");
            this.H.executeShellCommand(e, 5);
            list = this.j();
            if (list.isEmpty()) {
                com.huawei.hosscrcpy.a.c.b(n, "start uitest failed");
                return;
            }
        } else {
            com.huawei.hosscrcpy.a.c.b(n, "uitest already start...");
        }
    }

    private List<String> j() {
        ArrayList<String> arrayList = new ArrayList<String>();
        String[] stringArray = this.H.executeShellCommand("\"ps -ef | grep singleness\"", 8);
        for (String string : stringArray.split(System.lineSeparator())) {
            if (!string.contains("singleness") || !string.contains("uitest") || string.contains("extension-name") || string.contains("grep")) continue;
            arrayList.add(string.split("\\s+")[1]);
        }
        return arrayList;
    }

    private boolean k() {
        String[] stringArray = this.H.executeShellCommand("cat /data/local/tmp/agent.so | grep -a UITEST_AGENT_LIBRARY ", 5);
        if ((stringArray = stringArray.trim()).contains("#")) {
            String string = stringArray;
            stringArray = string.substring(string.indexOf("#") + 1);
        }
        com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "get agent.so version : %s", new Object[]{stringArray}));
        String[] stringArray2 = Pattern.compile("\\d{1,3}[.]\\d{1,3}[.]\\d{1,3}");
        stringArray = stringArray2.matcher((CharSequence)stringArray);
        stringArray = stringArray.find() ? stringArray.group() : "0.0.0";
        stringArray2 = "1.2.0".split("\\.");
        stringArray = stringArray.split("\\.");
        int n2 = Math.min(stringArray2.length, stringArray.length);
        for (int i2 = 0; i2 < n2; ++i2) {
            if (Integer.parseInt(stringArray2[i2]) > Integer.parseInt(stringArray[i2])) {
                return false;
            }
            if (Integer.parseInt(stringArray2[i2]) >= Integer.parseInt(stringArray[i2])) continue;
            return true;
        }
        com.huawei.hosscrcpy.a.c.b(n, "use sec connect");
        return true;
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private void l() {
        int n2;
        Object object;
        Object object2;
        Object object3;
        Object object4;
        String string;
        String[] stringArray;
        List<String> list;
        block41: {
            this.I = false;
            list = this.H.executeShellCommand(d, 5);
            stringArray = this.H.executeShellCommand(f, 5);
            com.huawei.hosscrcpy.a.c.b(n, "device uitest version : " + (String)stringArray);
            if (com.huawei.hosscrcpy.a.h.a((String)((Object)list)) && ((String)((Object)list)).contains("x86_64")) {
                list = t;
            } else if (com.huawei.hosscrcpy.api.b.a("5.1.1.2", (String)stringArray) >= 0) {
                list = p;
            } else if (com.huawei.hosscrcpy.api.b.a(o, (String)stringArray) == 0) {
                list = q;
            } else if (com.huawei.hosscrcpy.api.b.a("6.0.2.1", (String)stringArray) >= 0) {
                list = r;
            } else {
                this.I = true;
                list = s;
            }
            stringArray = Pattern.compile("\\d{1,3}[.]\\d{1,3}[.]\\d{1,3}");
            String string2 = list;
            string = string2.substring(string2.lastIndexOf("_") + 1, ((String)((Object)list)).lastIndexOf("."));
            com.huawei.hosscrcpy.a.c.b(n, "local agent version :" + string);
            object4 = System.getProperty("java.io.tmpdir");
            if (!new File((String)object4).exists()) {
                com.huawei.hosscrcpy.a.c.b(n, "temp folder not exist");
                return;
            }
            try {
                object4 = File.createTempFile((String)((Object)list), "");
                list = this.getClass().getClassLoader().getResourceAsStream((String)((Object)list));
                object3 = null;
                try {
                    block40: {
                        object2 = Files.newOutputStream(((File)object4).toPath(), new OpenOption[0]);
                        object = null;
                        try {
                            byte[] byArray = new byte[1024];
                            if (list != null) {
                                int n3;
                                while ((n3 = ((InputStream)((Object)list)).read(byArray)) != -1) {
                                    ((OutputStream)object2).write(byArray, 0, n3);
                                }
                            }
                            if (object2 == null) break block40;
                        }
                        catch (Throwable throwable) {
                            try {
                                Throwable throwable2 = throwable;
                                object = throwable;
                                throw throwable2;
                            }
                            catch (Throwable throwable3) {
                                if (object2 == null) throw throwable3;
                                if (object == null) {
                                    ((OutputStream)object2).close();
                                    throw throwable3;
                                }
                                try {
                                    ((OutputStream)object2).close();
                                    throw throwable3;
                                }
                                catch (Throwable throwable4) {
                                    ((Throwable)object).addSuppressed(throwable4);
                                    throw throwable3;
                                }
                            }
                        }
                        ((OutputStream)object2).close();
                    }
                    if (list == null) break block41;
                }
                catch (Throwable throwable) {
                    try {
                        Throwable throwable5 = throwable;
                        object3 = throwable;
                        throw throwable5;
                    }
                    catch (Throwable throwable6) {
                        if (list == null) throw throwable6;
                        if (object3 == null) {
                            ((InputStream)((Object)list)).close();
                            throw throwable6;
                        }
                        try {
                            ((InputStream)((Object)list)).close();
                            throw throwable6;
                        }
                        catch (Throwable throwable7) {
                            ((Throwable)object3).addSuppressed(throwable7);
                            throw throwable6;
                        }
                    }
                }
                ((InputStream)((Object)list)).close();
            }
            catch (Exception exception) {
                com.huawei.hosscrcpy.a.c.b(n, "copy uitest resource error" + exception.getMessage());
                return;
            }
        }
        list = this.H.executeShellCommand("cat /data/local/tmp/agent.so | grep -a UITEST_AGENT_LIBRARY ", 5);
        object3 = ((String)((Object)list)).trim();
        com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "get agent.so version : %s", object3));
        if (((String)object3).contains("#")) {
            Object object5 = object3;
            object3 = ((String)object5).substring(((String)object5).indexOf("#") + 1);
        }
        object = ((Matcher)(object2 = stringArray.matcher((CharSequence)object3))).find() ? ((Matcher)object2).group() : "0.0.0";
        boolean bl = false;
        com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "local agent version %s, device agent version %s", string, object));
        String[] stringArray2 = string.split("\\.");
        stringArray = ((String)object).split("\\.");
        int n4 = Math.min(stringArray2.length, stringArray.length);
        for (n2 = 0; n2 < n4; ++n2) {
            if (Integer.parseInt(stringArray2[n2]) > Integer.parseInt(stringArray[n2])) {
                bl = true;
                break;
            }
            if (Integer.parseInt(stringArray2[n2]) < Integer.parseInt(stringArray[n2])) break;
        }
        n2 = 0;
        if (!Objects.equals(stringArray2[1], stringArray[1])) {
            bl = true;
            n2 = 1;
        }
        if (!bl) {
            ((File)object4).delete();
            com.huawei.hosscrcpy.a.c.b(n, "Device agent is up to date!");
            return;
        }
        com.huawei.hosscrcpy.a.c.b(n, "need update agent.so");
        if (n2 != 0) {
            com.huawei.hosscrcpy.a.c.b(n, "need force stop uitest");
            list = this.n();
            this.H.executeShellCommand(String.format("kill -9 %s", list), 5);
        } else if (com.huawei.hosscrcpy.a.h.a(this.n())) {
            return;
        }
        this.H.executeShellCommand(b, 5);
        com.huawei.hosscrcpy.a.c.b(n, "remove agent");
        try {
            list = String.format(Locale.ENGLISH, g, this.z, this.A, this.y, ((File)object4).getCanonicalPath(), a);
            list = this.e((String)((Object)list));
            com.huawei.hosscrcpy.a.c.b(n, E.a(list, null, true, false));
        }
        catch (IOException iOException) {
            com.huawei.hosscrcpy.a.c.b(n, "get local agent.so CanonicalPath fail : " + iOException);
            return;
        }
        finally {
            ((File)object4).delete();
        }
        com.huawei.hosscrcpy.a.c.b(n, "Update agent finish.");
    }

    private void m() {
        try {
            Object object;
            if (this.B != -1) {
                object = String.format(Locale.ENGLISH, i, this.z, this.A, this.y, this.B, 8012);
                if (this.I) {
                    object = String.format(Locale.ENGLISH, l, this.z, this.A, this.y, this.B);
                }
                object = this.e((String)object);
                object = E.a((List<String>)object, null, false, false);
                com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "remove uitest forward result: %s", object));
            }
            if (this.C != -1) {
                object = String.format(Locale.ENGLISH, i, this.z, this.A, this.y, this.C, 8012);
                if (this.I) {
                    object = String.format(Locale.ENGLISH, l, this.z, this.A, this.y, this.C);
                }
                object = this.e((String)object);
                object = E.a((List<String>)object, null, false, false);
                com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "remove LayoutPort forward result: %s", object));
            }
            if (this.D != -1) {
                object = String.format(Locale.ENGLISH, i, this.z, this.A, this.y, this.D, 8012);
                if (this.I) {
                    object = String.format(Locale.ENGLISH, l, this.z, this.A, this.y, this.D);
                }
                object = this.e((String)object);
                object = E.a((List<String>)object, null, false, false);
                com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "remove ScreenCapture forward result: %s", object));
            }
            this.B = com.huawei.hosscrcpy.api.b.o();
            this.C = com.huawei.hosscrcpy.api.b.o();
            this.D = com.huawei.hosscrcpy.api.b.o();
            object = String.format(Locale.ENGLISH, j, this.z, this.A, this.y, this.B, 8012);
            if (this.I) {
                object = String.format(Locale.ENGLISH, k, this.z, this.A, this.y, this.B);
            }
            object = this.e((String)object);
            E.a((List<String>)object, null, false, false);
            this.u = new Socket(this.H.getIp(), this.B);
            this.u.setTcpNoDelay(true);
            object = String.format(Locale.ENGLISH, j, this.z, this.A, this.y, this.C, 8012);
            if (this.I) {
                object = String.format(Locale.ENGLISH, k, this.z, this.A, this.y, this.C);
            }
            object = this.e((String)object);
            E.a((List<String>)object, null, false, false);
            this.v = new Socket(this.H.getIp(), this.C);
            this.v.setTcpNoDelay(true);
            object = String.format(Locale.ENGLISH, j, this.z, this.A, this.y, this.D, 8012);
            if (this.I) {
                object = String.format(Locale.ENGLISH, k, this.z, this.A, this.y, this.D);
            }
            object = this.e((String)object);
            E.a((List<String>)object, null, false, false);
            com.huawei.hosscrcpy.a.c.b(n, String.format(Locale.ENGLISH, "create uiTest socket success port:%d,%d,%d", this.B, this.C, this.D));
            return;
        }
        catch (Exception exception) {
            com.huawei.hosscrcpy.a.c.a(n, "start uiTest service failed", exception);
            return;
        }
    }

    public final void a(boolean bl) {
        this.J = true;
    }

    public final void c() {
        this.G = false;
        if (this.u != null) {
            try {
                this.u.close();
            }
            catch (IOException iOException) {
                com.huawei.hosscrcpy.a.c.a(n, "stop uiTest server failed", iOException);
            }
            this.u = null;
            com.huawei.hosscrcpy.a.c.b(n, "close uitest socket success");
        }
        if (this.v != null) {
            try {
                this.v.close();
            }
            catch (IOException iOException) {
                com.huawei.hosscrcpy.a.c.a(n, "stop layoutSocket failed", iOException);
            }
            this.v = null;
            com.huawei.hosscrcpy.a.c.b(n, "close layout socket success");
        }
        if (this.B == -1 && this.C == -1 && this.D == -1) {
            return;
        }
        Object object = String.format(Locale.ENGLISH, i, this.z, this.A, this.y, this.B, 8012);
        if (this.I) {
            object = String.format(Locale.ENGLISH, l, this.z, this.A, this.y, this.B);
        }
        object = this.e((String)object);
        E.a((List<String>)object, null, false, false);
        object = String.format(Locale.ENGLISH, i, this.z, this.A, this.y, this.C, 8012);
        if (this.I) {
            object = String.format(Locale.ENGLISH, l, this.z, this.A, this.y, this.C);
        }
        object = this.e((String)object);
        E.a((List<String>)object, null, false, false);
        object = String.format(Locale.ENGLISH, i, this.z, this.A, this.y, this.D, 8012);
        if (this.I) {
            object = String.format(Locale.ENGLISH, l, this.z, this.A, this.y, this.D);
        }
        object = this.e((String)object);
        E.a((List<String>)object, null, false, false);
    }

    private String n() {
        String[] stringArray = this.H.executeShellCommand(m, 5);
        com.huawei.hosscrcpy.a.c.b(n, "grep uitest info: " + (String)stringArray);
        for (String string : stringArray.split(System.lineSeparator())) {
            String[] stringArray2;
            if (!string.contains("uitest start-daemon singleness") || string.contains("--extension-name") || (stringArray2 = string.split("\\s+")).length < 2) continue;
            return stringArray2[1];
        }
        return null;
    }

    private static int o() {
        int n2;
        ServerSocket serverSocket = new ServerSocket(0);
        Throwable throwable = null;
        try {
            n2 = serverSocket.getLocalPort();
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
                            serverSocket.close();
                        }
                        catch (Throwable throwable5) {
                            throwable.addSuppressed(throwable5);
                        }
                    } else {
                        serverSocket.close();
                    }
                    throw throwable4;
                }
            }
            catch (IOException iOException) {
                com.huawei.hosscrcpy.a.c.a(n, "get random server port failed", iOException);
                return 0;
            }
        }
        serverSocket.close();
        return n2;
    }

    private String p() {
        Object object;
        StringBuilder stringBuilder = new StringBuilder();
        int n2 = 0;
        try {
            while (true) {
                Arrays.fill(this.S, (byte)0);
                n2 = this.v.getInputStream().read(this.S);
                if (n2 < 0) continue;
                object = new String(this.S, 0, n2, StandardCharsets.UTF_8);
                if (((String)object).startsWith("_uitestkit_rpc_message_head_")) {
                    Object object2 = object;
                    stringBuilder.append(((String)object2).substring(((String)object2).indexOf("{\"result")));
                } else {
                    stringBuilder.append((String)object);
                }
                if (((String)object).endsWith("_uitestkit_rpc_message_tail_")) break;
            }
            stringBuilder = new StringBuilder(stringBuilder.substring(0, stringBuilder.indexOf("_uitestkit_rpc_message_tail_")));
        }
        catch (IOException iOException) {
            com.huawei.hosscrcpy.a.c.a(n, "read socket throw IOException", iOException);
        }
        if (n2 <= 0) {
            com.huawei.hosscrcpy.a.c.c(n, String.format(Locale.ENGLISH, "get %s bytes from socket", n2));
        }
        if (com.huawei.hosscrcpy.a.h.c(stringBuilder.toString())) {
            object = JSONObject.parseObject((String)stringBuilder.toString());
            if (object.containsKey((Object)"exception")) {
                com.huawei.hosscrcpy.a.c.b(n, String.format("[uitest-socket-out  exception] %s", object.get((Object)"exception")));
            }
            return object.get((Object)"result").toString();
        }
        return "";
    }

    private String q() {
        Arrays.fill(this.R, (byte)0);
        int n2 = 0;
        try {
            this.u.setSoTimeout(2000);
            n2 = this.u.getInputStream().read(this.R);
        }
        catch (SocketTimeoutException socketTimeoutException) {
            com.huawei.hosscrcpy.a.c.c(n, "read socket timeout, killing uitest process");
            String string = this.n();
            if (string != null) {
                this.J = true;
                this.H.executeShellCommand(String.format("kill -9 %s", string), 5);
                this.t();
                if (this.U) {
                    b b2 = this;
                    b2.a(b2.T);
                }
            }
            return "";
        }
        catch (IOException iOException) {
            com.huawei.hosscrcpy.a.c.a(n, "read socket throw IOException", iOException);
        }
        if (n2 <= 0) {
            com.huawei.hosscrcpy.a.c.c(n, String.format(Locale.ENGLISH, "get %s bytes from socket", n2));
            return "";
        }
        String string = new String(this.R, 0, n2, StandardCharsets.UTF_8);
        if (com.huawei.hosscrcpy.a.h.c(string)) {
            try {
                JSONObject jSONObject = JSONObject.parseObject((String)string);
                if (jSONObject.containsKey((Object)"exception")) {
                    com.huawei.hosscrcpy.a.c.b(n, String.format("[uitest-socket-out  exception] %s", jSONObject.get((Object)"exception")));
                }
            }
            catch (Exception exception) {
                com.huawei.hosscrcpy.a.c.c(n, "parse receiveData error: " + exception.getMessage() + ", receiveData : " + string);
            }
        }
        return string;
    }

    public final void a(int n2, int n3) {
        this.d("touchDown", n2, n3);
    }

    public final void b(int n2, int n3) {
        this.d("touchUp", n2, n3);
    }

    public final void c(int n2, int n3) {
        this.d("touchMove", n2, n3);
    }

    public final void a(String string, int n2, int n3) {
        if ("mouseLeft".equals(string)) {
            this.d("ButtonLeftDown", n2, n3);
            return;
        }
        if ("mouseMiddle".equals(string)) {
            this.d("ButtonMiddleDown", n2, n3);
            return;
        }
        if ("mouseRight".equals(string)) {
            this.d("ButtonRightDown", n2, n3);
        }
    }

    public final void b(String string, int n2, int n3) {
        if ("mouseLeft".equals(string)) {
            this.d("ButtonLeftUp", n2, n3);
            return;
        }
        if ("mouseMiddle".equals(string)) {
            this.d("ButtonMiddleUp", n2, n3);
            return;
        }
        if ("mouseRight".equals(string)) {
            this.d("ButtonRightUp", n2, n3);
        }
    }

    public final void c(String string, int n2, int n3) {
        if ("mouseLeft".equals(string)) {
            this.d("ButtonLeftMove", n2, n3);
            return;
        }
        if ("mouseMiddle".equals(string)) {
            this.d("ButtonMiddleMove", n2, n3);
            return;
        }
        if ("mouseRight".equals(string)) {
            this.d("ButtonRightMove", n2, n3);
            return;
        }
        this.d("MouseMove", n2, n3);
    }

    public final void d(int n2, int n3) {
        this.d("AxisUp", n2, n3);
    }

    public final void e(int n2, int n3) {
        this.d("AxisDown", n2, n3);
    }

    public final void f(int n2, int n3) {
        this.d("AxisStop", n2, n3);
    }

    public final String d() {
        return this.r();
    }

    public final void e() {
        this.b("horizontal");
    }

    public final void f() {
        this.b("vertical");
    }

    private void b(String string) {
        if (!this.G) {
            return;
        }
        try {
            int n2 = "horizontal".equals(string) ? 1 : 0;
            JSONObject jSONObject = new JSONObject();
            JSONArray jSONArray = new JSONArray();
            jSONArray.add((Object)n2);
            Object object = new JSONObject();
            object.put("module", (Object)"com.ohos.devicetest.hypiumApiHelper");
            object.put("method", (Object)"callHypiumApi");
            jSONObject.put("api", (Object)"Driver.setDisplayRotation");
            jSONObject.put("args", (Object)jSONArray);
            jSONObject.put("this", (Object)"Driver#0");
            object.put("params", (Object)jSONObject);
            object = object.toString();
            this.c((String)object);
            return;
        }
        catch (Exception exception) {
            this.t();
            com.huawei.hosscrcpy.a.c.a(n, "send rotation event has error", exception);
            return;
        }
    }

    private void d(String string, int n2, int n3) {
        if (!this.G) {
            return;
        }
        try {
            JSONObject jSONObject = new JSONObject();
            JSONObject jSONObject2 = new JSONObject();
            jSONObject2.put("x", (Object)n2);
            jSONObject2.put("y", (Object)n3);
            JSONObject jSONObject3 = new JSONObject();
            jSONObject3.put("module", (Object)"com.ohos.devicetest.hypiumApiHelper");
            jSONObject3.put("method", (Object)"Gestures");
            jSONObject.put("api", (Object)string);
            jSONObject.put("args", (Object)jSONObject2);
            jSONObject3.put("params", (Object)jSONObject);
            string = jSONObject3.toString();
            this.c(string);
            return;
        }
        catch (Exception exception) {
            this.t();
            com.huawei.hosscrcpy.a.c.a(n, "send touch event message has error", exception);
            return;
        }
    }

    private String c(String string) {
        if (this.u == null || !this.F) {
            return null;
        }
        try {
            byte[] byArray = string.getBytes(StandardCharsets.UTF_8);
            if (this.u.isConnected()) {
                com.huawei.hosscrcpy.a.c.a(n, "send uitest request: " + string);
                this.u.getOutputStream().write(byArray);
                return this.q();
            }
            com.huawei.hosscrcpy.a.c.b(n, "socket is not connected");
        }
        catch (IOException iOException) {
            this.t();
            com.huawei.hosscrcpy.a.c.a(n, "send uitest request has error", iOException);
        }
        return null;
    }

    private String d(String string) {
        if (this.v == null || !this.F) {
            return null;
        }
        try {
            byte[] byArray = string.getBytes(StandardCharsets.UTF_8);
            ByteBuffer byteBuffer = ByteBuffer.allocate(byArray.length + P);
            byteBuffer.put(K).putInt(1145141919).putInt(byArray.length).put(byArray).put(L);
            if (this.v.isConnected()) {
                com.huawei.hosscrcpy.a.c.a(n, "send uitest request: " + string);
                this.v.getOutputStream().write(byteBuffer.array());
                return this.p();
            }
            com.huawei.hosscrcpy.a.c.b(n, "socket is not connected");
        }
        catch (IOException iOException) {
            this.t();
            com.huawei.hosscrcpy.a.c.a(n, "send uitest request has error", iOException);
        }
        return null;
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    private void a(ScreenCapCallback screenCapCallback, String object) {
        block18: {
            this.J = false;
            com.huawei.hosscrcpy.a.c.b(n, "start sendImageScreenCaptureRequest");
            try {
                SocketChannel socketChannel = SocketChannel.open();
                Throwable throwable = null;
                try {
                    socketChannel.configureBlocking(true);
                    socketChannel.setOption((SocketOption)StandardSocketOptions.TCP_NODELAY, Boolean.TRUE);
                    socketChannel.connect(new InetSocketAddress(this.z, this.D));
                    while (!socketChannel.finishConnect()) {
                    }
                    com.huawei.hosscrcpy.a.c.b(n, "Image channel finished!");
                    byte[] byArray = ((String)object).getBytes(StandardCharsets.UTF_8);
                    object = byArray;
                    ByteBuffer byteBuffer = ByteBuffer.allocate(byArray.length + P);
                    byteBuffer.put(K).putInt(1145141919).putInt(((Object)object).length).put((byte[])object).put(L);
                    byteBuffer.position(0);
                    while (byteBuffer.hasRemaining()) {
                        socketChannel.write(byteBuffer);
                    }
                    object = ByteBuffer.allocate(0x400000);
                    int n2 = socketChannel.read((ByteBuffer)object);
                    screenCapCallback.onReady();
                    com.huawei.hosscrcpy.a.c.b(n, "Image callBack onReady!");
                    while (n2 != -1) {
                        int n3;
                        n2 = socketChannel.read((ByteBuffer)object);
                        ((ByteBuffer)object).flip();
                        while ((n3 = ((Buffer)object).remaining()) >= P) {
                            ((ByteBuffer)object).mark();
                            byte[] byArray2 = new byte[K.length];
                            ((ByteBuffer)object).get(byArray2);
                            if (!Arrays.equals(byArray2, K)) {
                                throw new RuntimeException("Verify message head failed on channel");
                            }
                            ((ByteBuffer)object).getInt();
                            int n4 = ((ByteBuffer)object).getInt();
                            if (n4 <= 0) throw new RuntimeException("Verify message length failed on channel: ");
                            if (n4 > 0x400000 - P) {
                                throw new RuntimeException("Verify message length failed on channel: ");
                            }
                            if (n3 < P + n4) {
                                ((ByteBuffer)object).reset();
                                break;
                            }
                            byte[] byArray3 = new byte[n4];
                            byte[] byArray4 = new byte[L.length];
                            ((ByteBuffer)object).get(byArray3);
                            ((ByteBuffer)object).get(byArray4);
                            if (!Arrays.equals(byArray4, L)) {
                                throw new RuntimeException("Verify message tail failed on channel");
                            }
                            screenCapCallback.onData(ByteBuffer.wrap(byArray3));
                        }
                        ((ByteBuffer)object).compact();
                    }
                    if (socketChannel == null) break block18;
                }
                catch (Throwable throwable2) {
                    try {
                        object = throwable2;
                        throwable = throwable2;
                        throw object;
                    }
                    catch (Throwable throwable3) {
                        if (socketChannel == null) throw throwable3;
                        if (throwable == null) {
                            socketChannel.close();
                            throw throwable3;
                        }
                        try {
                            socketChannel.close();
                            throw throwable3;
                        }
                        catch (Throwable throwable4) {
                            throwable.addSuppressed(throwable4);
                            throw throwable3;
                        }
                    }
                }
                socketChannel.close();
            }
            catch (ClosedByInterruptException closedByInterruptException) {
                com.huawei.hosscrcpy.a.c.c(n, "ScreenCapture interrupted by shutdown, ignoring");
                return;
            }
            catch (Exception exception) {
                this.t();
                screenCapCallback.onException(exception);
                com.huawei.hosscrcpy.a.c.a(n, "send ScreenCapture request has error", exception);
                return;
            }
        }
        com.huawei.hosscrcpy.a.c.b(n, "image ScreenCapture exit");
        if (this.H.isOnline()) return;
        screenCapCallback.onException(new RuntimeException(String.format("%s device is offline", this.H.getSn())));
    }

    private String r() {
        if (!this.G) {
            return null;
        }
        try {
            Object object = new JSONObject();
            JSONObject jSONObject = new JSONObject();
            jSONObject.put("module", (Object)"com.ohos.devicetest.hypiumApiHelper");
            jSONObject.put("method", (Object)"Captures");
            object.put("api", (Object)"captureLayout");
            jSONObject.put("params", object);
            object = jSONObject.toString();
            return this.d((String)object);
        }
        catch (Exception exception) {
            this.t();
            com.huawei.hosscrcpy.a.c.a(n, "send getLayoutData message has error", exception);
            return null;
        }
    }

    public final String g() {
        if (!this.G || this.v == null) {
            return null;
        }
        try {
            Object object;
            Object object2;
            block12: {
                int n2;
                Object object3 = new JSONObject();
                object2 = new JSONObject();
                object2.put("module", (Object)"com.ohos.devicetest.hypiumApiHelper");
                object2.put("method", (Object)"Captures");
                object3.put("api", (Object)"captureLayout");
                object2.put("params", object3);
                object3 = object2.toString();
                byte[] byArray = object3.getBytes(StandardCharsets.UTF_8);
                object3 = byArray;
                object2 = ByteBuffer.allocate(byArray.length + P);
                ((ByteBuffer)object2).put(K).putInt(1145141919).putInt(((JSONObject)object3).length).put((byte[])object3).put(L);
                if (!this.v.isConnected()) {
                    com.huawei.hosscrcpy.a.c.b(n, "layout socket is not connected");
                    return null;
                }
                this.v.getOutputStream().write(((ByteBuffer)object2).array());
                this.v.getOutputStream().flush();
                object3 = this;
                object2 = new StringBuilder();
                int n3 = -1;
                int n4 = 0;
                boolean bl = false;
                while (true) {
                    int n5;
                    Arrays.fill(object3.S, (byte)0);
                    int n6 = object3.v.getInputStream().read(object3.S);
                    if (n6 < 0) break block12;
                    String string = new String(object3.S, 0, n6, StandardCharsets.UTF_8);
                    if (n3 == -1 && (n5 = string.indexOf("{\"result")) != -1) {
                        n3 = n5;
                        ((StringBuilder)object2).append(string.substring(n5));
                        bl = true;
                        char[] cArray = string.substring(n5).toCharArray();
                        int n7 = cArray.length;
                        for (int i2 = 0; i2 < n7; ++i2) {
                            n5 = cArray[i2];
                            if (n5 == 123) {
                                ++n4;
                                continue;
                            }
                            if (n5 != 125) continue;
                            --n4;
                        }
                        if (n4 != 0 || !string.contains("_uitestkit_rpc_message_tail_")) continue;
                        int n8 = string.indexOf("_uitestkit_rpc_message_tail_");
                        Object object4 = object2;
                        ((StringBuilder)object4).delete(((StringBuilder)object4).length() - (string.length() - n8), ((StringBuilder)object2).length());
                        break block12;
                    }
                    if (!bl) continue;
                    ((StringBuilder)object2).append(string);
                    for (int i2 : string.toCharArray()) {
                        if (i2 == 123) {
                            ++n4;
                            continue;
                        }
                        if (i2 != 125) continue;
                        --n4;
                    }
                    if (string.contains("_uitestkit_rpc_message_tail_")) {
                        int n9 = string.indexOf("_uitestkit_rpc_message_tail_");
                        Object object5 = object2;
                        ((StringBuilder)object5).delete(((StringBuilder)object5).length() - (string.length() - n9), ((StringBuilder)object2).length());
                        break block12;
                    }
                    if (n4 == 0 && ((StringBuilder)object2).length() > 0 && (n2 = ((StringBuilder)object2).indexOf("_uitestkit_rpc_message_tail_")) != -1) break;
                }
                ((StringBuilder)object2).delete(n2, ((StringBuilder)object2).length());
            }
            if (com.huawei.hosscrcpy.a.h.b((String)(object = ((StringBuilder)object2).toString()))) {
                return null;
            }
            object = ((String)object).getBytes(StandardCharsets.UTF_8);
            ByteArrayInputStream byteArrayInputStream = new ByteArrayInputStream((byte[])object);
            return com.huawei.hosscrcpy.a.b.a(byteArrayInputStream, "bundleName", "com.huawei.hmos.virtualkeyboard", "bounds");
        }
        catch (Exception exception) {
            this.t();
            com.huawei.hosscrcpy.a.c.a(n, "getVirtualKeyboardBounds has error", exception);
            return null;
        }
    }

    private String s() {
        Object object;
        StringBuilder stringBuilder;
        block8: {
            int n2;
            stringBuilder = new StringBuilder();
            int n3 = -1;
            int n4 = 0;
            boolean bl = false;
            while (true) {
                int n5;
                Arrays.fill(this.S, (byte)0);
                int n6 = this.v.getInputStream().read(this.S);
                if (n6 < 0) break block8;
                String string = new String(this.S, 0, n6, StandardCharsets.UTF_8);
                if (n3 == -1 && (n5 = string.indexOf("{\"result")) != -1) {
                    n3 = n5;
                    stringBuilder.append(string.substring(n5));
                    bl = true;
                    char[] cArray = string.substring(n5).toCharArray();
                    int n7 = cArray.length;
                    for (int i2 = 0; i2 < n7; ++i2) {
                        n5 = cArray[i2];
                        if (n5 == 123) {
                            ++n4;
                            continue;
                        }
                        if (n5 != 125) continue;
                        --n4;
                    }
                    if (n4 != 0 || !string.contains("_uitestkit_rpc_message_tail_")) continue;
                    int n8 = string.indexOf("_uitestkit_rpc_message_tail_");
                    StringBuilder stringBuilder2 = stringBuilder;
                    stringBuilder2.delete(stringBuilder2.length() - (string.length() - n8), stringBuilder.length());
                    break block8;
                }
                if (!bl) continue;
                stringBuilder.append(string);
                for (int i2 : string.toCharArray()) {
                    if (i2 == 123) {
                        ++n4;
                        continue;
                    }
                    if (i2 != 125) continue;
                    --n4;
                }
                if (string.contains("_uitestkit_rpc_message_tail_")) {
                    int n9 = string.indexOf("_uitestkit_rpc_message_tail_");
                    StringBuilder stringBuilder3 = stringBuilder;
                    stringBuilder3.delete(stringBuilder3.length() - (string.length() - n9), stringBuilder.length());
                    break block8;
                }
                if (n4 == 0 && stringBuilder.length() > 0 && (n2 = stringBuilder.indexOf("_uitestkit_rpc_message_tail_")) != -1) break;
            }
            stringBuilder.delete(n2, stringBuilder.length());
        }
        if (com.huawei.hosscrcpy.a.h.b((String)(object = stringBuilder.toString()))) {
            return null;
        }
        object = ((String)object).getBytes(StandardCharsets.UTF_8);
        ByteArrayInputStream byteArrayInputStream = new ByteArrayInputStream((byte[])object);
        return com.huawei.hosscrcpy.a.b.a(byteArrayInputStream, "bundleName", "com.huawei.hmos.virtualkeyboard", "bounds");
    }

    public final void a(String string) {
        if (!this.G) {
            return;
        }
        try {
            JSONObject jSONObject = new JSONObject();
            JSONObject jSONObject2 = new JSONObject();
            JSONObject jSONObject3 = new JSONObject();
            jSONObject3.put("savePath", (Object)string);
            string = new JSONObject();
            string.put("options", (Object)jSONObject3);
            jSONObject2.put("module", (Object)"com.ohos.devicetest.hypiumApiHelper");
            jSONObject2.put("method", (Object)"Captures");
            jSONObject.put("api", (Object)"captureLayout");
            jSONObject.put("args", (Object)string);
            jSONObject2.put("params", (Object)jSONObject);
            string = jSONObject2.toString();
            this.c(string);
            return;
        }
        catch (Exception exception) {
            this.t();
            com.huawei.hosscrcpy.a.c.a(n, "invokeGetLayout has error", exception);
            return;
        }
    }

    private void t() {
        this.F = false;
        this.i();
        this.m();
        this.F = true;
    }

    public final void a(ScreenCapCallback screenCapCallback) {
        if (!this.G) {
            return;
        }
        this.T = screenCapCallback;
        this.U = true;
        try {
            Object object = new JSONObject();
            JSONObject jSONObject = new JSONObject();
            jSONObject.put("displayId", (Object)this.H.getScreenId());
            jSONObject.put("scale", (Object)Float.valueOf(this.H.getImageScaleSize()));
            JSONObject jSONObject2 = new JSONObject();
            jSONObject2.put("options", (Object)jSONObject);
            object.put("api", (Object)"startCaptureScreen");
            object.put("args", (Object)jSONObject2);
            jSONObject = new JSONObject();
            jSONObject.put("module", (Object)"com.ohos.devicetest.hypiumApiHelper");
            jSONObject.put("method", (Object)"Captures");
            jSONObject.put("params", object);
            object = jSONObject.toString();
            this.a(screenCapCallback, (String)object);
            return;
        }
        catch (Exception exception) {
            this.t();
            com.huawei.hosscrcpy.a.c.a(n, "send startScreenCapture event has error", exception);
            return;
        }
    }

    public final void h() {
        if (!this.G) {
            return;
        }
        try {
            Object object = new JSONObject();
            object.put("api", (Object)"stopCaptureScreen");
            JSONObject jSONObject = new JSONObject();
            object.put("args", (Object)jSONObject);
            jSONObject = new JSONObject();
            jSONObject.put("module", (Object)"com.ohos.devicetest.hypiumApiHelper");
            jSONObject.put("method", (Object)"Captures");
            jSONObject.put("params", object);
            object = jSONObject.toString();
            this.c((String)object);
            return;
        }
        catch (Exception exception) {
            this.t();
            com.huawei.hosscrcpy.a.c.a(n, "send stopCaptureScreen message has error", exception);
            return;
        }
    }

    public static int a(String stringArray, String object) {
        try {
            object = ((String)object).split(System.lineSeparator());
            object = object[((String[])object).length - 1];
            stringArray = stringArray.split("\\.");
            object = ((String)object).split("\\.");
            int n2 = Math.min(stringArray.length, ((Object)object).length);
            for (int i2 = 0; i2 < n2; ++i2) {
                if (Integer.parseInt(stringArray[i2]) > Integer.parseInt((String)object[i2])) {
                    return 1;
                }
                if (Integer.parseInt(stringArray[i2]) >= Integer.parseInt((String)object[i2])) continue;
                return -1;
            }
            return 0;
        }
        catch (Exception exception) {
            com.huawei.hosscrcpy.a.c.b(n, "parse uitest version fail:" + exception);
            return -1;
        }
    }

    private List<String> e(String string) {
        ArrayList<String> arrayList = new ArrayList<String>();
        arrayList.add(this.x);
        arrayList.addAll(Arrays.asList(string.split(" ")));
        return arrayList;
    }
}

