/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.common.grs;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONReader;
import com.huawei.deveco.common.grs.GrsBean;
import com.huawei.deveco.common.grs.GrsProperties;
import com.huawei.deveco.common.grs.GrsTask;
import com.huawei.deveco.common.grs.api.GrsService;
import com.huawei.deveco.common.grs.net.NetClient;
import com.huawei.deveco.common.grs.util.StringUtil;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.channels.FileChannel;
import java.nio.channels.FileLock;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Future;
import java.util.function.Consumer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

abstract class AbstractGrs
implements GrsService {
    private static final Logger LOGGER = LoggerFactory.getLogger(AbstractGrs.class);
    private static final String EMPTY_STR = "";
    private static final int REQUEST_INTERVAL = 300000;
    private static final String LCK = "lck";
    private static final String CACHE_FILENAME = "grs.json";
    private static final String TMP = "tmp";
    protected NetClient netClient;
    private final GrsProperties grsProperties = new GrsProperties();
    private final Object futureLock = new Object();
    private volatile GrsBean grsCache;
    private volatile Future<?> futureCache;
    private String cachePath;

    AbstractGrs(String cachePath, NetClient netClient) {
        if (cachePath != null) {
            if (AbstractGrs.containsTraversalSegment(cachePath)) {
                LOGGER.warn("cachePath contains path traversal segments, ignore caching");
            } else {
                this.cachePath = cachePath + File.separator + CACHE_FILENAME;
            }
        }
        this.netClient = netClient;
        this.init();
    }

    private static boolean containsTraversalSegment(String path) {
        String normalized = path.replace('\\', '/');
        for (String segment : normalized.split("/")) {
            if (!"..".equals(segment)) continue;
            return true;
        }
        return false;
    }

    private void init() {
        this.deserializeCache();
    }

    @Override
    public String getUrl(String serviceName, String key, String countryCode) {
        if (StringUtil.isEmpty(countryCode)) {
            return EMPTY_STR;
        }
        GrsBean finalGrsBean = this.getGrsBean(serviceName, key, countryCode);
        if (finalGrsBean == null || !finalGrsBean.getCountryCode().equals(countryCode)) {
            return EMPTY_STR;
        }
        return finalGrsBean.getUrl(serviceName, key);
    }

    private GrsBean getGrsBean(String serviceName, String key, String countryCode) {
        GrsBean grsBean = this.grsCache;
        if (this.needQueryFromServer(grsBean, serviceName, key, countryCode)) {
            this.refreshGrsCache(serviceName, key, countryCode);
        }
        grsBean = this.grsCache;
        return grsBean;
    }

    protected abstract ExecutorService getExecutorService();

    protected abstract void refreshGrsCache(String var1, String var2, String var3);

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    protected Future<?> getGrsBeanFuture(String serviceName, String key, String countryCode) {
        Object object = this.futureLock;
        synchronized (object) {
            Future<?> future = this.futureCache;
            if (future != null) {
                return future;
            }
            GrsBean grsCacheSnapshot = this.grsCache;
            if (!this.needQueryFromServer(grsCacheSnapshot, serviceName, key, countryCode)) {
                return null;
            }
            this.futureCache = future = this.getExecutorService().submit(this.getGrsTask(countryCode));
            return future;
        }
    }

    private GrsTask getGrsTask(String countryCode) {
        return new GrsTask(countryCode, this.grsProperties.getGrsUrls(), this.netClient, grsBean -> {
            try {
                if (grsBean != null) {
                    this.grsCache = grsBean;
                    this.serialize((GrsBean)grsBean);
                }
            }
            finally {
                Object object = this.futureLock;
                synchronized (object) {
                    this.futureCache = null;
                }
            }
        });
    }

    protected void serialize(GrsBean grsBean) {
        this.wrapFileOperation(cacheFile -> {
            File tmpFile = this.getSuffixFile((File)cacheFile, TMP);
            if (!this.writeToTmpFile(tmpFile, grsBean)) {
                LOGGER.warn("write grs cache to tmp file failed");
                this.deleteFile(tmpFile);
                return;
            }
            this.rename(tmpFile, (File)cacheFile);
        });
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void wrapFileOperation(Consumer<File> consumer) {
        if (!this.isCachePathValid()) {
            return;
        }
        File srcFile = new File(this.cachePath);
        File lockFile = this.getSuffixFile(srcFile, LCK);
        try (FileOutputStream outputStream = new FileOutputStream(lockFile);
             FileChannel channel = outputStream.getChannel();
             FileLock fileLock = channel.tryLock();){
            if (fileLock == null) {
                LOGGER.warn("cannot get lock, give up");
                return;
            }
            consumer.accept(srcFile);
        }
        catch (IOException e) {
            LOGGER.error("wrap file encounter exception {}", (Object)e.getMessage());
        }
        finally {
            this.deleteFile(lockFile);
        }
    }

    private boolean deleteFile(File fileToBeDelete) {
        try {
            Files.deleteIfExists(fileToBeDelete.toPath());
            return true;
        }
        catch (IOException e) {
            LOGGER.warn("delete file {} failed", (Object)fileToBeDelete.getName());
            return false;
        }
    }

    private void rename(File srcFile, File desFile) {
        try {
            Files.move(srcFile.toPath(), desFile.toPath(), StandardCopyOption.REPLACE_EXISTING);
        }
        catch (IOException e) {
            LOGGER.warn("rename {} to {} failed", (Object)srcFile.getName(), (Object)desFile.getName());
        }
    }

    private boolean writeToTmpFile(File tmpFile, GrsBean grsBean) {
        boolean bl;
        FileOutputStream outputStream = new FileOutputStream(tmpFile);
        try {
            JSON.writeTo((OutputStream)outputStream, (Object)grsBean);
            bl = true;
        }
        catch (Throwable throwable) {
            try {
                try {
                    ((OutputStream)outputStream).close();
                }
                catch (Throwable throwable2) {
                    throwable.addSuppressed(throwable2);
                }
                throw throwable;
            }
            catch (IOException e) {
                LOGGER.warn("save grs cache failed");
                return false;
            }
        }
        ((OutputStream)outputStream).close();
        return bl;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void deserializeCache() {
        if (!this.isCachePathValid()) {
            return;
        }
        File srcFile = new File(this.cachePath);
        if (!srcFile.exists()) {
            LOGGER.info("cache file not exist!");
            return;
        }
        ClassLoader oldClassLoader = Thread.currentThread().getContextClassLoader();
        try (FileInputStream inputStream = new FileInputStream(srcFile);){
            Thread.currentThread().setContextClassLoader(GrsBean.class.getClassLoader());
            this.grsCache = (GrsBean)JSON.parseObject((InputStream)inputStream, GrsBean.class, (JSONReader.Feature[])new JSONReader.Feature[0]);
        }
        catch (FileNotFoundException e) {
            LOGGER.warn("cache file {} not found", (Object)srcFile.getName());
        }
        catch (IOException e) {
            LOGGER.warn("deserialize cache file {} not found", (Object)srcFile.getName());
        }
        catch (JSONException e) {
            LOGGER.warn("deserialize cache file {} failed, parse json failed", (Object)srcFile.getName());
        }
        catch (Exception e) {
            LOGGER.warn("deserialize cache file failed, unknown reason {}", (Object)e.getMessage());
        }
        finally {
            Thread.currentThread().setContextClassLoader(oldClassLoader);
        }
    }

    private boolean isCachePathValid() {
        if (this.cachePath == null || this.cachePath.isEmpty()) {
            LOGGER.debug("cache path not set.");
            return false;
        }
        return true;
    }

    private File getSuffixFile(File orig, String suffix) {
        return new File(String.valueOf(orig) + "." + suffix);
    }

    protected boolean needQueryFromServer(GrsBean grsBean, String serviceName, String key, String countryCode) {
        if (grsBean == null) {
            return true;
        }
        if (!countryCode.equals(grsBean.getCountryCode())) {
            return true;
        }
        long currentMillis = System.currentTimeMillis();
        if (Math.abs(currentMillis - grsBean.getLastRequestTime()) < 300000L) {
            return false;
        }
        if (StringUtil.isEmpty(grsBean.getUrl(serviceName, key))) {
            return true;
        }
        return Math.abs(currentMillis - grsBean.getLastRequestTime()) > grsBean.getExpireAge();
    }
}

