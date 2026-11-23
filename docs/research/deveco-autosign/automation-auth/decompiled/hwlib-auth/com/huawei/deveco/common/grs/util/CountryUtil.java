/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.util;

import com.huawei.deveco.common.grs.util.StringUtil;
import java.security.AccessController;
import java.util.Locale;

public class CountryUtil {
    public static String getCountry() {
        String country = Locale.getDefault().getCountry();
        if (!StringUtil.isEmpty(country)) {
            return country;
        }
        return AccessController.doPrivileged(() -> {
            String code = System.getProperty("user.country");
            if (StringUtil.isEmpty(code)) {
                return "";
            }
            return code;
        });
    }
}

