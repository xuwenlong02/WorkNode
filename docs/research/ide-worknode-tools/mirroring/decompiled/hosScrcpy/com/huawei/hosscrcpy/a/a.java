/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.hosscrcpy.a;

import com.huawei.hosscrcpy.a.c;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.OpenOption;
import java.security.MessageDigest;
import java.util.Locale;

public class a {
    private static final String a = "FileUtil";

    /*
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    private static String c(String object) {
        String string = "";
        try {
            object = a.class.getClassLoader().getResourceAsStream((String)object);
            Throwable throwable = null;
            try {
                ByteArrayOutputStream byteArrayOutputStream = new ByteArrayOutputStream();
                byte[] byArray = new byte[1024];
                while (true) {
                    int n2;
                    block16: {
                        try {
                            assert (object != null);
                            n2 = ((InputStream)object).read(byArray);
                            if (n2 == -1) {
                            }
                            break block16;
                        }
                        catch (IOException iOException) {
                            c.b(a, String.format(Locale.ENGLISH, "read resources file error : %s", iOException.getMessage()));
                        }
                        break;
                    }
                    byteArrayOutputStream.write(byArray, 0, n2);
                }
                string = byteArrayOutputStream.toString(String.valueOf(StandardCharsets.UTF_8));
                if (object == null) return string;
            }
            catch (Throwable throwable2) {
                try {
                    Throwable throwable3 = throwable2;
                    throwable = throwable2;
                    throw throwable3;
                }
                catch (Throwable throwable4) {
                    if (object == null) throw throwable4;
                    if (throwable != null) {
                        try {
                            ((InputStream)object).close();
                            throw throwable4;
                        }
                        catch (Throwable throwable5) {
                            throwable.addSuppressed(throwable5);
                        }
                        throw throwable4;
                    } else {
                        ((InputStream)object).close();
                    }
                    throw throwable4;
                }
            }
            ((InputStream)object).close();
            return string;
        }
        catch (IOException iOException) {
            c.b(a, String.format(Locale.ENGLISH, "read resources file error : %s", iOException.getMessage()));
        }
        return string;
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    public static File a(String object) {
        try {
            File file = File.createTempFile((String)object, "");
            object = a.class.getClassLoader().getResourceAsStream((String)object);
            Throwable throwable = null;
            try {
                block18: {
                    OutputStream outputStream = Files.newOutputStream(file.toPath(), new OpenOption[0]);
                    Throwable throwable2 = null;
                    try {
                        byte[] byArray = new byte[1024];
                        if (object != null) {
                            int n2;
                            while ((n2 = ((InputStream)object).read(byArray)) != -1) {
                                outputStream.write(byArray, 0, n2);
                            }
                        }
                        if (outputStream == null) break block18;
                    }
                    catch (Throwable throwable3) {
                        try {
                            Throwable throwable4 = throwable3;
                            throwable2 = throwable3;
                            throw throwable4;
                        }
                        catch (Throwable throwable5) {
                            if (outputStream == null) throw throwable5;
                            if (throwable2 == null) {
                                outputStream.close();
                                throw throwable5;
                            }
                            try {
                                outputStream.close();
                                throw throwable5;
                            }
                            catch (Throwable throwable6) {
                                throwable2.addSuppressed(throwable6);
                                throw throwable5;
                            }
                        }
                    }
                    outputStream.close();
                }
                if (object == null) return file;
            }
            catch (Throwable throwable7) {
                try {
                    Throwable throwable8 = throwable7;
                    throwable = throwable7;
                    throw throwable8;
                }
                catch (Throwable throwable9) {
                    if (object == null) throw throwable9;
                    if (throwable == null) {
                        ((InputStream)object).close();
                        throw throwable9;
                    }
                    try {
                        ((InputStream)object).close();
                        throw throwable9;
                    }
                    catch (Throwable throwable10) {
                        throwable.addSuppressed(throwable10);
                        throw throwable9;
                    }
                }
            }
            ((InputStream)object).close();
            return file;
        }
        catch (Exception exception) {
            c.b(a, "createTempFileFromResources error" + exception.getMessage());
            return null;
        }
    }

    public static String a(File object) {
        Object object2;
        object = new FileInputStream((File)object);
        Throwable throwable = null;
        try {
            int n2;
            object2 = MessageDigest.getInstance("MD5");
            Object object3 = new byte[1024];
            while ((n2 = ((FileInputStream)object).read((byte[])object3)) != -1) {
                ((MessageDigest)object2).update((byte[])object3, 0, n2);
            }
            object2 = ((MessageDigest)object2).digest();
            object3 = new StringBuilder();
            for (Object object4 : object2) {
                ((StringBuilder)object3).append(Integer.toString((object4 & 0xFF) + 256, 16).substring(1));
            }
            object2 = ((StringBuilder)object3).toString();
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
                            ((FileInputStream)object).close();
                        }
                        catch (Throwable throwable5) {
                            throwable.addSuppressed(throwable5);
                        }
                    } else {
                        ((FileInputStream)object).close();
                    }
                    throw throwable4;
                }
            }
            catch (Exception exception) {
                return "";
            }
        }
        ((FileInputStream)object).close();
        return object2;
    }

    private static String a(byte[] byArray) {
        StringBuilder stringBuilder = new StringBuilder();
        for (byte by : byArray) {
            String string = String.format("%02x", by & 0xFF);
            stringBuilder.append(string);
        }
        return stringBuilder.toString();
    }

    public static String b(String object) {
        block15: {
            InputStream inputStream = a.class.getClassLoader().getResourceAsStream((String)object);
            Throwable throwable = null;
            try {
                int n2;
                if (inputStream == null) {
                    throw new IOException("Resource not found: " + (String)object);
                }
                object = MessageDigest.getInstance("MD5");
                Object object2 = new byte[4096];
                while ((n2 = inputStream.read((byte[])object2)) != -1) {
                    ((MessageDigest)object).update((byte[])object2, 0, n2);
                }
                byte[] byArray = ((MessageDigest)object).digest();
                object = byArray;
                object = byArray;
                object2 = new StringBuilder();
                for (Object object3 : object) {
                    String string = String.format("%02x", object3 & 0xFF);
                    ((StringBuilder)object2).append(string);
                }
                object = ((StringBuilder)object2).toString();
                if (inputStream == null) break block15;
            }
            catch (Throwable throwable2) {
                try {
                    try {
                        object = throwable2;
                        throwable = throwable2;
                        throw object;
                    }
                    catch (Throwable throwable3) {
                        if (inputStream != null) {
                            if (throwable != null) {
                                try {
                                    inputStream.close();
                                }
                                catch (Throwable throwable4) {
                                    throwable.addSuppressed(throwable4);
                                }
                            } else {
                                inputStream.close();
                            }
                        }
                        throw throwable3;
                    }
                }
                catch (Exception exception) {
                    return null;
                }
            }
            inputStream.close();
        }
        return object;
    }
}

