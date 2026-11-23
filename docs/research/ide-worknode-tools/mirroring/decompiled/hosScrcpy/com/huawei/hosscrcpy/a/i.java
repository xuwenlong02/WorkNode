/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.hosscrcpy.a;

import com.huawei.hosscrcpy.a.c;
import com.huawei.hosscrcpy.a.h;
import java.util.regex.Pattern;

public final class i {
    private static final String a = "VersionUtil";

    public static boolean a(String stringArray, String[] stringArray2, String string) {
        stringArray = stringArray.trim();
        try {
            stringArray = stringArray.split("\n");
            for (int i2 = stringArray.length - 1; i2 >= 0; --i2) {
                if (!h.c(stringArray[i2]) || !Pattern.matches(string, stringArray[i2])) continue;
                String[] stringArray3 = stringArray[i2].split("\\.");
                for (int i3 = 0; i3 < stringArray3.length; ++i3) {
                    if (Integer.parseInt(stringArray3[i3]) > Integer.parseInt(stringArray2[i3])) {
                        return true;
                    }
                    if (Integer.parseInt(stringArray3[i3]) >= Integer.parseInt(stringArray2[i3])) continue;
                    return false;
                }
            }
        }
        catch (Exception exception) {
            c.c(a, "parse version fail: " + exception);
        }
        return true;
    }
}

