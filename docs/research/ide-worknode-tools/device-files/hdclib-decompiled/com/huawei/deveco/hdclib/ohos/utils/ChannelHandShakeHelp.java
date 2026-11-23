/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.utils;

import java.io.UnsupportedEncodingException;

public class ChannelHandShakeHelp {
    protected static final int HEAD_BUFF_LENGTH = 48;
    private static final String DEFAULT_ENCODING = "UTF-8";
    private static final int OFFSET = 4;
    private static final int LENGTH = 4;
    private static final int COMMAND_LEN = 12;
    private static final char NREAD = ',';
    private static final String OHOS_HEAD = "OHOS HDC";
    private static final String JSOH_HEAD = "JSOH HDC";

    public static byte[] getHeadData(String connectKey) throws UnsupportedEncodingException {
        byte[] headBuff = new byte[48];
        String nread = "" + (char)(headBuff.length - 4);
        System.arraycopy(nread.getBytes(DEFAULT_ENCODING), 0, headBuff, 4 - nread.length(), nread.length());
        System.arraycopy(OHOS_HEAD.getBytes(DEFAULT_ENCODING), 0, headBuff, 4, OHOS_HEAD.length());
        System.arraycopy(connectKey.getBytes(DEFAULT_ENCODING), 0, headBuff, 16, connectKey.length());
        return headBuff;
    }

    public static byte[] getCommandByte(String command) throws UnsupportedEncodingException {
        byte[] commandBytes = command.getBytes(DEFAULT_ENCODING);
        byte[] buff = new byte[commandBytes.length + 4 + 1];
        System.arraycopy(ChannelHandShakeHelp.intToByte(commandBytes.length + 1), 0, buff, 0, 4);
        System.arraycopy(commandBytes, 0, buff, 4, commandBytes.length);
        return buff;
    }

    private static byte[] intToByte(int intValue) {
        byte[] sizeByte = new byte[4];
        for (int count = 0; count < 4; ++count) {
            sizeByte[count] = (byte)(intValue >> 8 * (3 - count) & 0xFF);
        }
        return sizeByte;
    }

    public static byte[] getJSHeadData(String type, String command) throws UnsupportedEncodingException {
        byte[] headBuff = new byte[48];
        String nread = "" + (char)(headBuff.length - 4);
        System.arraycopy(nread.getBytes(DEFAULT_ENCODING), 0, headBuff, 4 - nread.length(), nread.length());
        System.arraycopy(JSOH_HEAD.getBytes(DEFAULT_ENCODING), 0, headBuff, 4, JSOH_HEAD.length());
        System.arraycopy(command.getBytes(DEFAULT_ENCODING), 0, headBuff, 16, command.length());
        return headBuff;
    }
}

