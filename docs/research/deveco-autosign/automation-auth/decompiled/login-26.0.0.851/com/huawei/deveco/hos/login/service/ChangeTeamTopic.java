/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.util.messages.Topic
 */
package com.huawei.deveco.hos.login.service;

import com.intellij.util.messages.Topic;

public interface ChangeTeamTopic {
    public static final Topic<ChangeTeamTopic> TOPIC = Topic.create((String)"CHANGE_TEAM", ChangeTeamTopic.class);

    public void changeTeam();
}

