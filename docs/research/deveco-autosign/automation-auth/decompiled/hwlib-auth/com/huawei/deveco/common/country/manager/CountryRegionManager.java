/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.country.manager;

import java.security.AccessController;
import java.security.PrivilegedAction;
import java.util.Locale;

public class CountryRegionManager {
    public static String getDefaultRegion() {
        String country = Locale.getDefault().getCountry();
        if (country != null && !country.isEmpty()) {
            return country;
        }
        PrivilegedAction<String> privilegedAction = () -> {
            String code = System.getProperty("user.country");
            if (code == null) {
                return "";
            }
            return code;
        };
        return AccessController.doPrivileged(privilegedAction);
    }
}

