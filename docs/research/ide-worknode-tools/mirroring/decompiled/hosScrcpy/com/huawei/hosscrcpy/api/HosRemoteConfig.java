/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.hosscrcpy.api;

public class HosRemoteConfig {
    private String sn = "";
    private int scale = 1;
    private String ip = "127.0.0.1";
    private String hdcPort = "8710";
    private int frameRate = 120;
    private int bitRate = 30;
    private int port = 5000;
    private int screenId = 0;
    private String hdcPath = "hdc";
    private int iFrameInterval = 2000;
    private int repeatInterval = 33;
    private String extensionName = "libscreen_casting.z.so";
    private float imageScaleSize = 0.99f;
    private boolean forceUseMobileSo = false;
    private int virtualHeight = 0;

    public HosRemoteConfig(String string) {
        this.sn = string;
    }

    public HosRemoteConfig(String string, String string2) {
        this.sn = string2;
        this.ip = string;
    }

    public boolean isForceUseMobileSo() {
        return this.forceUseMobileSo;
    }

    public void setForceUseMobileSo(boolean bl) {
        this.forceUseMobileSo = bl;
    }

    public void setHdcPath(String string) {
        this.hdcPath = string;
    }

    public String getHdcPath() {
        return this.hdcPath;
    }

    public String getIp() {
        return this.ip;
    }

    public void setIp(String string) {
        this.ip = string;
    }

    public String getHdcPort() {
        return this.hdcPort;
    }

    public void setHdcPort(String string) {
        this.hdcPort = string;
    }

    public String getSn() {
        return this.sn;
    }

    public void setSn(String string) {
        this.sn = string;
    }

    public void setScale(int n2) {
        this.scale = n2;
    }

    public void setFrameRate(int n2) {
        this.frameRate = n2;
    }

    public void setBitRate(int n2) {
        this.bitRate = n2;
    }

    public void setPort(int n2) {
        this.port = n2;
    }

    public void setScreenId(int n2) {
        this.screenId = n2;
    }

    public int getPort() {
        return this.port;
    }

    public void setIFrameInterval(int n2) {
        this.iFrameInterval = n2;
    }

    public void setRepeatInterval(int n2) {
        this.repeatInterval = n2;
    }

    public void setExtensionName(String string, int n2) {
        this.extensionName = string;
        this.port = n2;
    }

    public float getImageScaleSize() {
        return this.imageScaleSize;
    }

    public void setImageScaleSize(float f2) {
        this.imageScaleSize = f2;
    }

    public int getScreenId() {
        return this.screenId;
    }

    public String getExtensionName() {
        return this.extensionName;
    }

    public int getVirtualHeight() {
        return this.virtualHeight;
    }

    public void setVirtualHeight(int n2) {
        this.virtualHeight = n2;
    }

    public String getParams() {
        StringBuilder stringBuilder = new StringBuilder();
        stringBuilder.append("-scale ").append(this.scale);
        stringBuilder.append(" -frameRate ").append(this.frameRate);
        stringBuilder.append(" -bitRate ").append(this.bitRate << 10 << 10);
        stringBuilder.append(" -p ").append(this.port);
        stringBuilder.append(" -iFrameInterval ").append(this.iFrameInterval);
        stringBuilder.append(" -repeatInterval ").append(this.repeatInterval);
        if (this.virtualHeight > 0) {
            stringBuilder.append(" -virtual_keyboard_height ").append(this.virtualHeight);
        }
        return stringBuilder.toString();
    }
}

