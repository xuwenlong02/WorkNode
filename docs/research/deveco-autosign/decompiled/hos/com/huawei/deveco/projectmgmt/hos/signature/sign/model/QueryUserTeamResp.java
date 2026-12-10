/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.UserTeamInfo;
import java.util.ArrayList;
import java.util.List;

public class QueryUserTeamResp {
    private final List<UserTeamInfo> teams = new ArrayList<UserTeamInfo>();

    public List<UserTeamInfo> getTeams() {
        return this.teams;
    }
}

