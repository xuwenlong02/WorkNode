/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.utils;

import com.ohos.hapsigntool.entity.Options;
import com.ohos.hapsigntool.utils.LogUtils;
import com.ohos.hapsigntool.utils.StringUtils;
import java.io.Console;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Future;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

public class EnterPassword {
    private static final LogUtils LOGGER = new LogUtils(EnterPassword.class);
    private static final String PROMPT_KEY_PWD = "please input KeyPwd (timeout 30 seconds):";
    private static final String PROMPT_KEYSTORE_PWD = "please input KeystorePwd (timeout 30 seconds):";
    private static final String PROMPT_ISSUER_KEY_PWD = "please input IssuerKeyPwd (timeout 30 seconds):";
    private static final String PROMPT_ISSUER_KEYSTORE_PWD = "please input IssuerKeystorePwd (timeout 30 seconds):";
    private static final int MAX_WAIT_TIME = 30000;

    private EnterPassword() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private static char[] readPasswordWithTimeout(String promptMessage) {
        Console console = System.console();
        if (console == null) {
            LOGGER.error("Console not available. Please run in a terminal environment.");
            return new char[0];
        }
        ThreadPoolExecutor executor = new ThreadPoolExecutor(1, 1, 0L, TimeUnit.MILLISECONDS, new LinkedBlockingQueue<Runnable>(1), new ThreadFactory(){

            @Override
            public Thread newThread(Runnable r) {
                Thread thread = new Thread(r);
                thread.setUncaughtExceptionHandler((t, e) -> LOGGER.error("Uncaught exception in thread."));
                thread.setDaemon(true);
                return thread;
            }
        });
        Future<char[]> future = executor.submit(() -> {
            LOGGER.info(promptMessage);
            return console.readPassword();
        });
        try {
            char[] cArray = future.get(30000L, TimeUnit.MILLISECONDS);
            return cArray;
        }
        catch (TimeoutException e) {
            LOGGER.error("No password input, closing input.");
            char[] cArray = new char[]{};
            return cArray;
        }
        catch (InterruptedException | ExecutionException e) {
            char[] cArray = new char[]{};
            return cArray;
        }
        finally {
            executor.shutdownNow();
        }
    }

    private static void enterPasswordOfParameter(Options params, String parameter, String parameterPwd, String promptMessage) {
        String checkParam = params.getString(parameter);
        if (StringUtils.isEmpty(checkParam)) {
            return;
        }
        char[] password = EnterPassword.readPasswordWithTimeout(promptMessage);
        params.put(parameterPwd, password);
    }

    public static void enterPasswordOfKeyAlias(Options params) {
        EnterPassword.enterPasswordOfParameter(params, "keyAlias", "keyPwd", PROMPT_KEY_PWD);
    }

    public static void enterPasswordOfIssuerKeyAlias(Options params) {
        EnterPassword.enterPasswordOfParameter(params, "issuerKeyAlias", "issuerKeyPwd", PROMPT_ISSUER_KEY_PWD);
    }

    public static void enterPasswordOfKeystore(Options params) {
        EnterPassword.enterPasswordOfParameter(params, "keystoreFile", "keystorePwd", PROMPT_KEYSTORE_PWD);
    }

    public static void enterPasswordOfIssuerKeystore(Options params) {
        EnterPassword.enterPasswordOfParameter(params, "issuerKeystoreFile", "issuerKeystorePwd", PROMPT_ISSUER_KEYSTORE_PWD);
    }

    public static void enterPassword(Options params) {
        EnterPassword.enterPasswordOfKeystore(params);
        EnterPassword.enterPasswordOfKeyAlias(params);
    }

    public static void enterPasswordOfIssuer(Options params) {
        EnterPassword.enterPasswordOfIssuerKeystore(params);
        EnterPassword.enterPasswordOfIssuerKeyAlias(params);
    }
}

