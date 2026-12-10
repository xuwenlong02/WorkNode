/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.client;

import com.huawei.deveco.hdclib.ohos.client.LocalCommand;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.hdclib.ohos.hdc.HdcCommand;

public class LocalClient {
    private final LocalCommand mLocalCommand;

    public LocalClient(HarmonyDebugConnector hdc) {
        this.mLocalCommand = new LocalCommand(hdc);
    }

    public String setRemoteConnect(String ip, String port) {
        String ipFormat = "tconn " + ip;
        String portFormat = ":" + port;
        return this.mLocalCommand.sendLocalCommand(ipFormat + portFormat);
    }

    public String setRemoteConnect(String ipPort) {
        String ipFormat = "tconn " + ipPort;
        return this.mLocalCommand.sendLocalCommand(ipFormat);
    }

    public String removeRemoteConnect(String ip, String port) {
        String ipFormat = "tconn " + ip;
        String portFormat = ":" + port;
        return this.mLocalCommand.sendLocalCommand(ipFormat + portFormat + " -remove");
    }

    public String removeForwardPort(String localnode, String remotenode) {
        String command = "fport rm " + localnode + " " + remotenode;
        HdcCommand hdcCommand = HarmonyDebugConnector.getHdcCommand();
        boolean isSuccess = hdcCommand.executeHdcCommand(command);
        return String.valueOf(isSuccess);
    }

    public String getAllForwardPort() {
        return this.mLocalCommand.sendLocalCommand("fport ls");
    }

    public String setModePort(String port) {
        String portFormat = "tmode port " + port;
        return this.mLocalCommand.sendLocalCommand(portFormat);
    }
}

