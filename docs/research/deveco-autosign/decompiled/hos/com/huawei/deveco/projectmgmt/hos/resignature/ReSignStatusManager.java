/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.huawei.deveco.projectmgmt.hos.resignature.ReSignStatus;
import com.intellij.openapi.diagnostic.Logger;
import java.util.Locale;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicReference;

public class ReSignStatusManager {
    private static final Logger LOGGER = Logger.getInstance(ReSignStatusManager.class);
    private static final ReSignStatusManager INSTANCE = new ReSignStatusManager();
    private static final long STATUS_EXPIRE_TIME_MS = 600000L;
    private final ConcurrentHashMap<String, ReSignStatusInfo> statusMap = new ConcurrentHashMap();

    private ReSignStatusManager() {
    }

    public static ReSignStatusManager getInstance() {
        return INSTANCE;
    }

    public void initializeStatus(String taskId) {
        ReSignStatusInfo info = new ReSignStatusInfo(taskId);
        this.statusMap.put(taskId, info);
        LOGGER.info(String.format(Locale.ENGLISH, "Initialized re-sign status for task: %s", taskId));
    }

    public void updateStatus(String taskId, ReSignStatus status) {
        ReSignStatusInfo info = this.statusMap.get(taskId);
        if (info != null) {
            info.updateStatus(status);
            LOGGER.info(String.format(Locale.ENGLISH, "Updated re-sign status for task %s: %s", taskId, status.getCode()));
        } else {
            LOGGER.warn("Task not found: " + taskId);
        }
    }

    public void updateStatus(String taskId, ReSignStatus status, String errorMessage) {
        ReSignStatusInfo info = this.statusMap.get(taskId);
        if (info != null) {
            info.updateStatus(status, errorMessage);
            LOGGER.info(String.format(Locale.ENGLISH, "Updated re-sign status for task %s: %s, error: %s", taskId, status.getCode(), errorMessage));
        } else {
            LOGGER.warn("Task not found: " + taskId);
        }
    }

    public void updateReSignedAppName(String taskId, String name) {
        ReSignStatusInfo info = this.statusMap.get(taskId);
        if (info != null) {
            info.updateReSignedAppName(name);
            LOGGER.info(String.format(Locale.ENGLISH, "Updated re-signed app name for task %s: %s", taskId, name));
        } else {
            LOGGER.warn("Task not found: " + taskId);
        }
    }

    public ReSignStatusInfo getStatus(String taskId) {
        return this.statusMap.get(taskId);
    }

    public void clearStatus(String taskId) {
        this.statusMap.remove(taskId);
        LOGGER.info(String.format(Locale.ENGLISH, "Cleared re-sign status for task: %s", taskId));
    }

    public boolean cancelTask(String taskId) {
        ReSignStatusInfo info = this.statusMap.get(taskId);
        if (info != null) {
            info.cancel();
            this.updateStatus(taskId, ReSignStatus.CANCELLED);
            LOGGER.info(String.format(Locale.ENGLISH, "Cancelled re-sign task: %s", taskId));
            return true;
        }
        LOGGER.warn("Task not found for cancellation: " + taskId);
        return false;
    }

    public boolean isTaskCancelled(String taskId) {
        ReSignStatusInfo info = this.statusMap.get(taskId);
        this.cleanExpiredStatus();
        return info != null && info.isCancelled();
    }

    private void cleanExpiredStatus() {
        long now = System.currentTimeMillis();
        this.statusMap.entrySet().removeIf(entry -> {
            boolean expired;
            ReSignStatusInfo info = (ReSignStatusInfo)entry.getValue();
            boolean bl = expired = now - info.getStartTime() > 600000L;
            if (expired) {
                LOGGER.info(String.format(Locale.ENGLISH, "Cleaned expired status for task: %s", entry.getKey()));
            }
            return expired;
        });
    }

    public static class ReSignStatusInfo {
        private final String taskId;
        private final AtomicReference<ReSignStatus> status;
        private final AtomicReference<String> errorMessage;
        private final AtomicReference<String> reSignedAppName;
        private final long startTime;
        private volatile boolean cancelled;

        public ReSignStatusInfo(String taskId) {
            this.taskId = taskId;
            this.status = new AtomicReference<ReSignStatus>(ReSignStatus.VALIDATING_APP);
            this.errorMessage = new AtomicReference<Object>(null);
            this.reSignedAppName = new AtomicReference<Object>(null);
            this.startTime = System.currentTimeMillis();
            this.cancelled = false;
        }

        public void cancel() {
            this.cancelled = true;
        }

        public boolean isCancelled() {
            return this.cancelled;
        }

        public void updateStatus(ReSignStatus newStatus) {
            this.status.set(newStatus);
            if (newStatus != ReSignStatus.FAILED) {
                this.errorMessage.set(null);
            }
        }

        public void updateStatus(ReSignStatus newStatus, String errorMsg) {
            this.status.set(newStatus);
            this.errorMessage.set(errorMsg);
        }

        public void updateReSignedAppName(String name) {
            this.reSignedAppName.set(name);
        }

        public String getTaskId() {
            return this.taskId;
        }

        public ReSignStatus getStatus() {
            return this.status.get();
        }

        public String getErrorMessage() {
            return this.errorMessage.get();
        }

        public String getReSignedAppName() {
            return this.reSignedAppName.get();
        }

        public long getStartTime() {
            return this.startTime;
        }

        public long getElapsedTime() {
            return System.currentTimeMillis() - this.startTime;
        }
    }
}

