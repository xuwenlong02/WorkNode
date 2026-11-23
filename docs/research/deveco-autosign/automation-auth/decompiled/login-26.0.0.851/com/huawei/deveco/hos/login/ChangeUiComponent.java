/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 */
package com.huawei.deveco.hos.login;

import com.intellij.openapi.project.Project;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

public interface ChangeUiComponent {
    public static final Map<String, ChangeUiComponent> uiMap = new ConcurrentHashMap<String, ChangeUiComponent>();

    public static void addUI(Project project, ChangeUiComponent component) {
        if (project == null) {
            uiMap.put(String.valueOf(component.hashCode()), component);
        } else {
            uiMap.put(project.hashCode() + component.getClass().getName(), component);
        }
    }

    public static void delUI(Project project, ChangeUiComponent component) {
        if (project == null) {
            uiMap.remove(String.valueOf(component.hashCode()), component);
        } else {
            uiMap.remove(project.hashCode() + component.getClass().getName(), component);
        }
    }

    public static void changeUIList() {
        uiMap.forEach((name, component) -> component.changeUI());
    }

    public void changeUI();
}

