/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.util;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.projectmgmt.hos.utils.HosCommonConstant;
import com.huawei.deveco.projectmgmt.hos.utils.PathSecurityUtil;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

public class StringJsonParserUtil {
    private static final Logger LOGGER = Logger.getInstance(StringJsonParserUtil.class);

    public static Map<String, String> parseStringJson(String modulePath) {
        LinkedHashMap<String, String> stringResourceMap = new LinkedHashMap<String, String>();
        if (!PathSecurityUtil.isPathSafe(modulePath)) {
            LOGGER.warn("the module path is unsafe.");
            return stringResourceMap;
        }
        Path stringJsonPath = Paths.get(modulePath, HosCommonConstant.STRING_JSON_PATH);
        if (!Files.exists(stringJsonPath, new LinkOption[0]) || !Files.isRegularFile(stringJsonPath, new LinkOption[0])) {
            LOGGER.warn(String.format(Locale.ROOT, "string.json not found at path: %s", stringJsonPath));
            return stringResourceMap;
        }
        try {
            String content = Files.readString(stringJsonPath);
            JSONObject root = JSON.parseObject((String)content);
            JSONArray stringArray = root.getJSONArray("string");
            if (stringArray == null || stringArray.isEmpty()) {
                LOGGER.warn(String.format(Locale.ROOT, "string array is empty or null in string.json at path: %s", stringJsonPath));
                return stringResourceMap;
            }
            for (int i = 0; i < stringArray.size(); ++i) {
                JSONObject item = stringArray.getJSONObject(i);
                String name = item.getString("name");
                String value = item.getString("value");
                if (!StringUtil.isNotEmpty((String)name)) continue;
                stringResourceMap.put(name, value != null ? value : "");
            }
            return stringResourceMap;
        }
        catch (IOException e) {
            LOGGER.warn(String.format(Locale.ROOT, "Failed to read string.json from '%s': %s", stringJsonPath, e.getMessage()));
            return stringResourceMap;
        }
        catch (JSONException e) {
            LOGGER.warn(String.format(Locale.ROOT, "Failed to parse string.json from '%s': %s", stringJsonPath, e.getMessage()));
            return stringResourceMap;
        }
    }
}

