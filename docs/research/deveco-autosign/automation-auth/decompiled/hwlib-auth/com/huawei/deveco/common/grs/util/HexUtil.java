/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.common.grs.util;

import com.huawei.deveco.common.grs.util.StringUtil;
import java.util.Locale;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class HexUtil {
    private static final Logger LOGGER = LoggerFactory.getLogger(HexUtil.class);
    private static final char[] HEX_CHAR_TABLE = new char[]{'0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f'};
    private static final String HEX_CHAR_STR = "0123456789ABCDEF";
    private static final String EMPTY_STR = "";

    public static byte[] hexString2ByteArray(String hexString) {
        if (StringUtil.isEmpty(hexString)) {
            return new byte[0];
        }
        String upperCaseHexString = hexString.toUpperCase(Locale.ENGLISH);
        int length = upperCaseHexString.length() / 2;
        char[] hexChars = upperCaseHexString.toCharArray();
        byte[] bytes = new byte[length];
        for (int i = 0; i < length; ++i) {
            int pos = i * 2;
            bytes[i] = (byte)(HexUtil.charToByte(hexChars[pos]) << 4 | HexUtil.charToByte(hexChars[pos + 1]));
        }
        return bytes;
    }

    public static String byteArray2HexString(byte[] byteArray) {
        if (byteArray == null || byteArray.length == 0) {
            LOGGER.warn("HexUtil byteArray is empty");
            return EMPTY_STR;
        }
        StringBuilder hex = new StringBuilder(2 * byteArray.length);
        for (byte by : byteArray) {
            hex.append(HEX_CHAR_TABLE[(by & 0xF0) >> 4]).append(HEX_CHAR_TABLE[by & 0xF]);
        }
        return hex.toString();
    }

    private static byte charToByte(char ch) {
        int pos = HEX_CHAR_STR.indexOf(ch);
        if (pos == -1) {
            throw new IllegalArgumentException("invalid char " + ch);
        }
        return (byte)pos;
    }
}

