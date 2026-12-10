/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.hosscrcpy.a;

import com.huawei.hosscrcpy.a.a;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;

public final class g {
    private static final List<String> a;
    private static final HashMap<String, String> b;
    private static final List<String> c;
    private static final HashMap<String, String> d;

    public static List<String> a() {
        return a;
    }

    public static HashMap<String, String> b() {
        return b;
    }

    public static HashMap<String, String> c() {
        return d;
    }

    public static List<String> d() {
        return c;
    }

    static {
        String string;
        a = new ArrayList<String>();
        b = new HashMap();
        c = new ArrayList<String>();
        d = new HashMap();
        a.add("libscrcpy/libscrcpy_server1.z.so");
        a.add("libscrcpy/libscrcpy_server2.z.so");
        a.add("libscrcpy/libscrcpy_server3.z.so");
        a.add("libscrcpy/libscrcpy_server_5.10-20260114.z.so");
        c.add("libscrcpy/libscrcpy_server_unix_6.3.1-20260113.z.so");
        c.add("libscrcpy/libscrcpy_server_unix_6.4-20260113.z.so");
        c.add("libscrcpy/libscrcpy_server_unix_6.5-20260313.z.so");
        c.add("libscrcpy/libscrcpy_server_unix_6.6-20260418.z.so");
        c.add("libscrcpy/libscrcpy_server_unix_6.6-20260629.z.so");
        c.add("libscrcpy/libscrcpy_server_unix_6.8-20260801.z.so");
        c.add("libscrcpy/libscrcpy_server_unix_6.9-20260801.z.so");
        for (String string2 : a) {
            string = com.huawei.hosscrcpy.a.a.b(string2);
            d.put(string, string2);
        }
        for (String string2 : c) {
            string = com.huawei.hosscrcpy.a.a.b(string2);
            b.put(string, string2);
        }
    }
}

