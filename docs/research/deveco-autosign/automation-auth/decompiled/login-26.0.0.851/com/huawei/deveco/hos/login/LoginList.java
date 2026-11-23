/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 */
package com.huawei.deveco.hos.login;

import com.huawei.deveco.hos.login.LoginObserver;
import com.huawei.deveco.hos.login.LogoutObserver;
import com.intellij.openapi.project.Project;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class LoginList {
    private static final Map<Project, List<LoginObserver>> LOGIN_MAP = new HashMap<Project, List<LoginObserver>>();
    private static final Map<Project, List<LogoutObserver>> LOGOUT_MAP = new HashMap<Project, List<LogoutObserver>>();
    private static final Map<Project, List<LoginObserver>> REMOVE_MAP = new HashMap<Project, List<LoginObserver>>();

    private LoginList() {
    }

    public static Map<Project, List<LoginObserver>> getLoginMap() {
        return LOGIN_MAP;
    }

    public static Map<Project, List<LogoutObserver>> getLogoutMap() {
        return LOGOUT_MAP;
    }

    public static Map<Project, List<LoginObserver>> getRemoveMap() {
        return REMOVE_MAP;
    }
}

