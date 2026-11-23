/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.agent.model.dto;

import com.alibaba.fastjson2.annotation.JSONField;
import com.intellij.openapi.project.Project;
import lombok.Generated;

public class ModifyWhiteListRequest {
    private Project project;
    @JSONField(name="command")
    private String command;

    @Generated
    public ModifyWhiteListRequest() {
    }

    @Generated
    public Project getProject() {
        return this.project;
    }

    @Generated
    public String getCommand() {
        return this.command;
    }

    @Generated
    public void setProject(Project project) {
        this.project = project;
    }

    @Generated
    public void setCommand(String command) {
        this.command = command;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ModifyWhiteListRequest)) {
            return false;
        }
        ModifyWhiteListRequest other = (ModifyWhiteListRequest)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Project this$project = this.getProject();
        Project other$project = other.getProject();
        if (this$project == null ? other$project != null : !this$project.equals(other$project)) {
            return false;
        }
        String this$command = this.getCommand();
        String other$command = other.getCommand();
        return !(this$command == null ? other$command != null : !this$command.equals(other$command));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ModifyWhiteListRequest;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Project $project = this.getProject();
        result = result * 59 + ($project == null ? 43 : $project.hashCode());
        String $command = this.getCommand();
        result = result * 59 + ($command == null ? 43 : $command.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "ModifyWhiteListRequest(project=" + String.valueOf(this.getProject()) + ", command=" + this.getCommand() + ")";
    }
}

