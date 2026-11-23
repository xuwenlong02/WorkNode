/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.tools.builtin;

import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.infrastructure.agent.model.dto.ModifyWhiteListRequest;
import com.huawei.codegenie.infrastructure.tools.builtin.store.BuiltinConfigStore;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import java.util.LinkedList;
import java.util.List;
import java.util.Locale;
import javax.swing.Icon;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class BuiltinToolConfigService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(BuiltinToolConfigService.class);
    private static final List<String> DANGEROUS_COMMAND = List.of("hdc", "hdc shell", "node", "node -e", "python", "python -c", "python3", "python3 -c", "sh", "sh -c", "bash", "bash -c", "cmd", "cmd /c", "powershell", "powershell -command", "powershell -c", "zsh", "zsh -c");
    private static volatile BuiltinToolConfigService builtinToolConfigService = null;
    private boolean autoMcpTool;
    private LinkedList<String> cmdWhiteList;

    private BuiltinToolConfigService() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static BuiltinToolConfigService getInstance() {
        if (builtinToolConfigService != null) return builtinToolConfigService;
        Class<BuiltinToolConfigService> clazz = BuiltinToolConfigService.class;
        synchronized (BuiltinToolConfigService.class) {
            if (builtinToolConfigService != null) return builtinToolConfigService;
            builtinToolConfigService = new BuiltinToolConfigService();
            // ** MonitorExit[var0] (shouldn't be in output)
            return builtinToolConfigService;
        }
    }

    public boolean getAutoMcpToolSetting() {
        return this.autoMcpTool;
    }

    public LinkedList<String> getWhiteList() {
        return this.cmdWhiteList;
    }

    public synchronized boolean setToolAutoExecuteMode(boolean autoConfig) {
        this.autoMcpTool = autoConfig;
        return BuiltinConfigStore.getInstance().updateAutoRunConfig(autoConfig ? 1 : 0);
    }

    public synchronized boolean addToWhiteList(ModifyWhiteListRequest request) {
        String command = request.getCommand();
        int result = 0;
        if (DANGEROUS_COMMAND.contains(command.trim().toLowerCase(Locale.ROOT))) {
            result = Messages.showYesNoDialog((Project)request.getProject(), (String)I18nBundle.message((String)"builtin.tool.dangerous.command.warning", (Object[])new Object[]{command}), (String)I18nBundle.message((String)"builtin.tool.dangerous.command.title", (Object[])new Object[0]), (String)I18nBundle.message((String)"builtin.tool.dangerous.command.confirm", (Object[])new Object[0]), (String)I18nBundle.message((String)"builtin.tool.dangerous.command.cancel", (Object[])new Object[0]), (Icon)Messages.getErrorIcon());
        }
        if (result == 0 && !this.cmdWhiteList.contains(command)) {
            this.cmdWhiteList.add(command);
        }
        return BuiltinConfigStore.getInstance().updateWhiteList(this.cmdWhiteList);
    }

    public synchronized boolean removedFromWhitelist(String command) {
        this.cmdWhiteList.remove(command);
        return BuiltinConfigStore.getInstance().updateWhiteList(this.cmdWhiteList);
    }

    public void initialize() {
        this.cmdWhiteList = BuiltinConfigStore.getInstance().getWhiteList();
        this.autoMcpTool = BuiltinConfigStore.getInstance().getAutoRunConfig() == 1;
    }
}

