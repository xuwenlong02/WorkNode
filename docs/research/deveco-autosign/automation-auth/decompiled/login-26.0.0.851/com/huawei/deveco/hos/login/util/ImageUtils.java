/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hos.login.util;

import com.huawei.deveco.hos.login.util.CommonUtils;
import com.intellij.openapi.diagnostic.Logger;
import java.awt.image.BufferedImage;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Optional;
import javax.imageio.ImageIO;
import org.apache.commons.lang3.StringUtils;

public class ImageUtils {
    private static final Logger LOG = Logger.getInstance(ImageUtils.class);

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static Optional<BufferedImage> getBufferImageFromResources(String url) {
        if (StringUtils.isEmpty((CharSequence)url)) {
            return Optional.empty();
        }
        BufferedImage image = null;
        InputStream is = null;
        try {
            ClassLoader classLoader = CommonUtils.class.getClassLoader();
            if (classLoader == null) {
                Optional<BufferedImage> optional = Optional.empty();
                return optional;
            }
            is = classLoader.getResourceAsStream(url);
            if (is == null) {
                is = new FileInputStream(new File(url));
            }
            image = ImageIO.read(is);
            CommonUtils.closeStream(is);
        }
        catch (IOException e) {
            LOG.error(e.getMessage());
        }
        finally {
            CommonUtils.closeStream(is);
        }
        return Optional.ofNullable(image);
    }
}

