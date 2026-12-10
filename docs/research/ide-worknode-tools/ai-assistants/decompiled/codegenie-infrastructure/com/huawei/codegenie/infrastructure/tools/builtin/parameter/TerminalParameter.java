/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.tools.builtin.parameter;

import com.alibaba.fastjson2.annotation.JSONField;
import lombok.Generated;

public class TerminalParameter {
    private String command;
    @JSONField(defaultValue="30")
    private Long timeout;

    @Generated
    public TerminalParameter() {
    }

    @Generated
    public String getCommand() {
        return this.command;
    }

    @Generated
    public Long getTimeout() {
        return this.timeout;
    }

    @Generated
    public void setCommand(String command) {
        this.command = command;
    }

    @Generated
    public void setTimeout(Long timeout) {
        this.timeout = timeout;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof TerminalParameter)) {
            return false;
        }
        TerminalParameter other = (TerminalParameter)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Long this$timeout = this.getTimeout();
        Long other$timeout = other.getTimeout();
        if (this$timeout == null ? other$timeout != null : !((Object)this$timeout).equals(other$timeout)) {
            return false;
        }
        String this$command = this.getCommand();
        String other$command = other.getCommand();
        return !(this$command == null ? other$command != null : !this$command.equals(other$command));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof TerminalParameter;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Long $timeout = this.getTimeout();
        result = result * 59 + ($timeout == null ? 43 : ((Object)$timeout).hashCode());
        String $command = this.getCommand();
        result = result * 59 + ($command == null ? 43 : $command.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "TerminalParameter(command=" + this.getCommand() + ", timeout=" + this.getTimeout() + ")";
    }
}

