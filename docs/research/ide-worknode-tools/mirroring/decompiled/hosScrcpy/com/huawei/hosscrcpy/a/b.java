/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.hosscrcpy.a;

import com.a.a.a.g_0;
import com.a.a.a.h;
import com.a.a.a.o;
import com.a.a.a.s;
import com.huawei.hosscrcpy.a.c;
import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;

public final class b {
    private static final h a = new h();
    private static final String b = "JsonFastSearchUtil";

    /*
     * Loose catch block
     */
    private static String a(File object, String object2, String string, String string2) {
        if (object == null || !((File)object).exists() || object2 == null || string == null || string2 == null) {
            return null;
        }
        object = new FileInputStream((File)object);
        Throwable throwable = null;
        Object object3 = new BufferedInputStream((InputStream)object);
        Throwable throwable2 = null;
        object2 = com.huawei.hosscrcpy.a.b.a((InputStream)object3, (String)object2, string, string2);
        ((InputStream)object3).close();
        ((InputStream)object).close();
        return object2;
        {
            catch (Throwable throwable3) {
                try {
                    try {
                        try {
                            try {
                                object2 = throwable3;
                                throwable2 = throwable3;
                                throw object2;
                            }
                            catch (Throwable throwable4) {
                                if (throwable2 != null) {
                                    try {
                                        ((InputStream)object3).close();
                                    }
                                    catch (Throwable throwable5) {
                                        throwable2.addSuppressed(throwable5);
                                    }
                                } else {
                                    ((InputStream)object3).close();
                                }
                                throw throwable4;
                            }
                        }
                        catch (Throwable throwable6) {
                            object3 = throwable6;
                            throwable = throwable6;
                            throw object3;
                        }
                    }
                    catch (Throwable throwable7) {
                        if (throwable != null) {
                            try {
                                ((InputStream)object).close();
                            }
                            catch (Throwable throwable8) {
                                throwable.addSuppressed(throwable8);
                            }
                        } else {
                            ((InputStream)object).close();
                        }
                        throw throwable7;
                    }
                }
                catch (IOException iOException) {
                    return null;
                }
            }
        }
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    public static String a(InputStream closeable, String object, String string, String string2) {
        if (object == null) return null;
        if (string == null) return null;
        if (string2 == null) {
            return null;
        }
        try {
            Object object2;
            closeable = ((g_0)a).a((InputStream)closeable);
            Throwable throwable = null;
            try {
                object2 = null;
                boolean bl = false;
                while (((o)closeable).s() != null) {
                    s s2 = ((o)closeable).z();
                    if (s2 == s.f) {
                        String string3 = ((o)closeable).L();
                        ((o)closeable).s();
                        if (((String)object).equals(string3)) {
                            string3 = ((o)closeable).ak();
                            if (string.equals(string3)) {
                                if (object2 != null) {
                                    object = object2;
                                    if (closeable == null) return object;
                                    ((o)closeable).close();
                                    return object;
                                }
                                bl = true;
                            }
                        } else if (string2.equals(string3)) {
                            string3 = ((o)closeable).ak();
                            if (bl) {
                                object = string3;
                                if (closeable == null) return object;
                                ((o)closeable).close();
                                return object;
                            }
                            object2 = string3;
                        }
                    }
                    if (s2 != s.c) continue;
                    object2 = null;
                    bl = false;
                }
            }
            catch (Throwable throwable2) {
                try {
                    object2 = throwable2;
                    throwable = throwable2;
                    throw object2;
                }
                catch (Throwable throwable3) {
                    if (closeable == null) throw throwable3;
                    if (throwable == null) {
                        ((o)closeable).close();
                        throw throwable3;
                    }
                    try {
                        ((o)closeable).close();
                        throw throwable3;
                    }
                    catch (Throwable throwable4) {
                        throwable.addSuppressed(throwable4);
                        throw throwable3;
                    }
                }
            }
            if (closeable == null) return null;
            ((o)closeable).close();
            return null;
        }
        catch (IOException iOException) {
            c.b(b, "An exception occurred during large JSON retrieval.: " + iOException.getMessage());
        }
        return null;
    }
}

