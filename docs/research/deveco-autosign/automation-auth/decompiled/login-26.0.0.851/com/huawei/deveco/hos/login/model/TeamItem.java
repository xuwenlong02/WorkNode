/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login.model;

public class TeamItem {
    private final String teamId;
    private final String teamName;

    public TeamItem(String teamId, String teamName) {
        this.teamId = teamId;
        this.teamName = teamName;
    }

    public String getTeamId() {
        return this.teamId;
    }

    public String getTeamName() {
        return this.teamName;
    }

    public String toString() {
        return this.teamName;
    }
}

