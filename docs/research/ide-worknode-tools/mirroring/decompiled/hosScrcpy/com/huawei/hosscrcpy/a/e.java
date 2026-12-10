/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.hosscrcpy.a;

import com.huawei.hosscrcpy.a.c;
import com.huawei.hosscrcpy.a.f;
import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.nio.charset.Charset;
import java.util.List;
import java.util.Timer;
import java.util.TimerTask;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

public final class e {
    private static final String a = "ProcessExecutor";
    private static final long b = 8L;

    public final String a(List<String> list, File file, boolean bl, boolean bl2) {
        return this.a(list, null, bl, bl2, 8L);
    }

    public final String a(List<String> list, File file, boolean bl, boolean bl2, long l2) {
        return this.a(list, file, bl, bl2, Charset.defaultCharset().name(), l2);
    }

    private String a(List<String> object, File object2, boolean bl, boolean bl2, String string, long l2) {
        StringBuilder stringBuilder = new StringBuilder();
        Timer timer = new Timer();
        try {
            object = new ProcessBuilder((List<String>)object);
            ((ProcessBuilder)object).redirectErrorStream(true);
            if (object2 != null) {
                ((ProcessBuilder)object).directory((File)object2);
            }
            object = ((ProcessBuilder)object).start();
            try {
                object2 = CompletableFuture.runAsync(() -> e.a((Process)object, string, stringBuilder, bl, bl2, l2));
                timer.schedule((TimerTask)new f(this, (Process)object, (CompletableFuture)object2), l2 * 1000L);
                ((CompletableFuture)object2).get(l2, TimeUnit.SECONDS);
            }
            catch (Exception exception) {
                object = stringBuilder.toString();
                timer.cancel();
                return object;
            }
        }
        catch (Exception exception) {
            stringBuilder.append("ErrorMessage:").append(System.lineSeparator());
            stringBuilder.append(exception);
        }
        finally {
            timer.cancel();
        }
        return stringBuilder.toString();
    }

    private static /* synthetic */ void a(Process process, String object, StringBuilder stringBuilder, boolean bl, boolean bl2, long l2) {
        try {
            String string;
            BufferedReader bufferedReader = new BufferedReader(new InputStreamReader(process.getInputStream(), (String)object));
            Throwable throwable = null;
            try {
                while ((string = bufferedReader.readLine()) != null) {
                    stringBuilder.append(string).append(System.lineSeparator());
                    if (!bl) continue;
                    c.b(a, string);
                }
            }
            catch (Throwable throwable2) {
                try {
                    object = throwable2;
                    throwable = throwable2;
                    throw object;
                }
                catch (Throwable throwable3) {
                    if (throwable != null) {
                        try {
                            bufferedReader.close();
                        }
                        catch (Throwable throwable4) {
                            throwable.addSuppressed(throwable4);
                        }
                    } else {
                        bufferedReader.close();
                    }
                    throw throwable3;
                }
            }
            bufferedReader.close();
            bufferedReader = new BufferedReader(new InputStreamReader(process.getErrorStream(), (String)object));
            throwable = null;
            try {
                boolean bl3 = true;
                if (bl2) {
                    while ((string = bufferedReader.readLine()) != null) {
                        if (bl3) {
                            stringBuilder.append("ErrorMessage:").append(System.lineSeparator());
                            bl3 = false;
                        }
                        stringBuilder.append(string).append(System.lineSeparator());
                        if (!bl) continue;
                        c.b(a, string);
                    }
                }
            }
            catch (Throwable throwable5) {
                try {
                    object = throwable5;
                    throwable = throwable5;
                    throw object;
                }
                catch (Throwable throwable6) {
                    if (throwable != null) {
                        try {
                            bufferedReader.close();
                        }
                        catch (Throwable throwable7) {
                            throwable.addSuppressed(throwable7);
                        }
                    } else {
                        bufferedReader.close();
                    }
                    throw throwable6;
                }
            }
            bufferedReader.close();
            process.waitFor(l2, TimeUnit.SECONDS);
            return;
        }
        catch (Exception exception) {
            c.c(a, "process error: " + exception.getMessage());
            return;
        }
        finally {
            process.destroyForcibly();
        }
    }
}

