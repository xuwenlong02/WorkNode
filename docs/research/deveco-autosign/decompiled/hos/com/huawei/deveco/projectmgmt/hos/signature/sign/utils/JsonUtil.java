/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.fasterxml.jackson.annotation.JsonInclude$Include
 *  com.fasterxml.jackson.databind.DeserializationFeature
 *  com.fasterxml.jackson.databind.ObjectMapper
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.intellij.openapi.diagnostic.Logger;
import java.io.IOException;

public final class JsonUtil {
    private static final Logger LOGGER = Logger.getInstance(JsonUtil.class);
    private static final ObjectMapper SERIALIZER = new ObjectMapper();

    private JsonUtil() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static <T> T fromJson(String jsonStr, Class<T> objClass) {
        ClassLoader contextClassLoader = Thread.currentThread().getContextClassLoader();
        try {
            Thread.currentThread().setContextClassLoader(objClass.getClassLoader());
            Object object = SERIALIZER.readValue(jsonStr, objClass);
            return (T)object;
        }
        catch (IOException e) {
            LOGGER.info("Parser to object error.");
            T t = null;
            return t;
        }
        finally {
            Thread.currentThread().setContextClassLoader(contextClassLoader);
        }
    }

    public static String toJson(Object srcObj) {
        try {
            return SERIALIZER.writeValueAsString(srcObj);
        }
        catch (IOException e) {
            LOGGER.info("jsonStr toJson failed!", (Throwable)e);
            return "";
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static <T> T parseObject(String jsonStr, Class<T> objClass) {
        ClassLoader contextClassLoader = Thread.currentThread().getContextClassLoader();
        try {
            Thread.currentThread().setContextClassLoader(objClass.getClassLoader());
            Object object = JSON.parseObject((String)jsonStr, objClass);
            return (T)object;
        }
        catch (JSONException e) {
            LOGGER.warn("Failed to parse json");
            T t = null;
            return t;
        }
        finally {
            Thread.currentThread().setContextClassLoader(contextClassLoader);
        }
    }

    static {
        SERIALIZER.configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);
        SERIALIZER.setSerializationInclusion(JsonInclude.Include.NON_NULL);
    }
}

