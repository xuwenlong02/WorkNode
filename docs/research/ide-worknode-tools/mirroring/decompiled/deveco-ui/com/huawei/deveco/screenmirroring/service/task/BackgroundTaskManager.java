/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.progress.ProcessCanceledException
 *  com.intellij.openapi.progress.ProgressIndicator
 *  com.intellij.openapi.progress.ProgressManager
 *  com.intellij.openapi.progress.Task
 *  com.intellij.openapi.progress.Task$Backgroundable
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.screenmirroring.service.task;

import com.huawei.deveco.screenmirroring.service.task.BackgroundTask;
import com.huawei.deveco.screenmirroring.service.task.TaskHandle;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.progress.ProcessCanceledException;
import com.intellij.openapi.progress.ProgressIndicator;
import com.intellij.openapi.progress.ProgressManager;
import com.intellij.openapi.progress.Task;
import com.intellij.openapi.project.Project;
import java.util.ArrayDeque;
import java.util.Queue;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;

public class BackgroundTaskManager
implements Disposable {
    private Project project;
    private final Queue<QueuedTask> queue = new ArrayDeque<QueuedTask>();
    private boolean running = false;
    private QueuedTask currentTask;

    public BackgroundTaskManager(Project project) {
        this.project = project;
    }

    public synchronized TaskHandle submit(BackgroundTask task) {
        TaskHandle handle = new TaskHandle();
        this.queue.offer(new QueuedTask(task, handle));
        if (!this.running) {
            this.runNext();
        }
        return handle;
    }

    public synchronized void cancel() {
        this.queue.clear();
        if (this.currentTask != null) {
            this.currentTask.handle.cancel();
        }
        this.running = false;
    }

    private synchronized void runNext() {
        final QueuedTask next = this.queue.poll();
        if (next == null) {
            this.running = false;
            return;
        }
        this.running = true;
        ProgressManager.getInstance().run((Task)new Task.Backgroundable(this.project, next.task.getTitle(), next.task.isCancellable()){

            public void run(@NotNull ProgressIndicator indicator) {
                if (indicator == null) {
                    1.$$$reportNull$$$0(0);
                }
                next.handle.bind(indicator);
                BackgroundTaskManager.this.currentTask = next;
                indicator.setIndeterminate(false);
                try {
                    next.task.run(indicator);
                }
                catch (ProcessCanceledException ignore) {
                    this.onCancel();
                }
            }

            public void onSuccess() {
                next.task.onSuccess();
                this.finish();
            }

            public void onCancel() {
                next.task.onCancel();
                this.finish();
            }

            /*
             * WARNING - Removed try catching itself - possible behaviour change.
             */
            private void finish() {
                BackgroundTaskManager backgroundTaskManager = BackgroundTaskManager.this;
                synchronized (backgroundTaskManager) {
                    BackgroundTaskManager.this.running = false;
                    BackgroundTaskManager.this.runNext();
                }
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "indicator", "com/huawei/deveco/screenmirroring/service/task/BackgroundTaskManager$1", "run"));
            }
        });
    }

    public void dispose() {
        this.cancel();
        this.project = null;
    }

    @Generated
    public boolean isRunning() {
        return this.running;
    }

    private record QueuedTask(BackgroundTask task, TaskHandle handle) {
    }
}

