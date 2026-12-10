/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

public class ReSignTaskContext {
    private static final ThreadLocal<String> TASK_ID = new ThreadLocal();

    private ReSignTaskContext() {
    }

    public static void setTaskId(String taskId) {
        TASK_ID.set(taskId);
    }

    public static String getTaskId() {
        return TASK_ID.get();
    }

    public static void clearTaskId() {
        TASK_ID.remove();
    }
}

