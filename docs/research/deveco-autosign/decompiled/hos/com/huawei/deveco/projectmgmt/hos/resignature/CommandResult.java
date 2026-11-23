/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

public class CommandResult {
    private final int exitCode;
    private final String output;
    private final String error;

    public CommandResult(int exitCode, String output, String error) {
        this.exitCode = exitCode;
        this.output = output == null ? "" : output;
        this.error = error == null ? "" : error;
    }

    public boolean isSuccess() {
        return this.exitCode == 0;
    }

    public int getExitCode() {
        return this.exitCode;
    }

    public String getOutput() {
        return this.output;
    }

    public String getError() {
        return this.error;
    }
}

