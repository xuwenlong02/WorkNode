/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.debugger.ohos.util.DebuggerUtil
 *  com.huawei.deveco.hdclib.ohos.client.CallBackReceiver
 *  com.huawei.deveco.hdclib.ohos.client.CanCancelReceiver
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.progress.ProgressIndicator
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 *  lombok.Generated
 */
package com.huawei.deveco.screenmirroring.service.task;

import com.huawei.deveco.debugger.ohos.util.DebuggerUtil;
import com.huawei.deveco.hdclib.ohos.client.CallBackReceiver;
import com.huawei.deveco.hdclib.ohos.client.CanCancelReceiver;
import com.huawei.deveco.screenmirroring.common.configuration.Constants;
import com.huawei.deveco.screenmirroring.common.util.NotifyUtil;
import com.huawei.deveco.screenmirroring.common.util.ScreenMirroringBundle;
import com.huawei.deveco.screenmirroring.controller.DeviceController;
import com.huawei.deveco.screenmirroring.service.task.BackgroundTask;
import com.huawei.deveco.screenmirroring.service.task.BackgroundTaskManager;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.progress.ProgressIndicator;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import java.io.File;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Timer;
import java.util.TimerTask;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import lombok.Generated;

public class FileUploadTask
extends BackgroundTask {
    private static final Logger LOGGER = Logger.getInstance(FileUploadTask.class);
    private CanCancelReceiver receiver = null;
    private final DeviceController device;
    private final File uploadFile;
    private final String devicePath;
    private final Project project;
    private final Timer timer = new Timer();
    private final String title = String.format(Locale.ENGLISH, ScreenMirroringBundle.message("uploading"), ScreenMirroringBundle.message("files"));
    private final BackgroundTaskManager backgroundTaskManager;
    private boolean isInstall = false;
    private final boolean isCanceled;

    public FileUploadTask(DeviceController device, File uploadFile, String devicePath, Project project, BackgroundTaskManager backgroundTaskManager) {
        this.device = device;
        this.uploadFile = uploadFile;
        this.devicePath = devicePath;
        this.project = project;
        if (uploadFile != null && uploadFile.isFile() && (uploadFile.getName().toLowerCase(Locale.ENGLISH).endsWith(".hap") || uploadFile.getName().toLowerCase(Locale.ENGLISH).endsWith(".hsp"))) {
            AtomicInteger opt = new AtomicInteger(-1);
            ApplicationManager.getApplication().invokeAndWait(() -> opt.set(Messages.showYesNoCancelDialog((String)String.format(Locale.ENGLISH, ScreenMirroringBundle.message("file.install.notify"), uploadFile.getName()), (String)ScreenMirroringBundle.message("screen.mirroring"), (String)ScreenMirroringBundle.message("install"), (String)ScreenMirroringBundle.message("upload"), (String)ScreenMirroringBundle.message("cancel"), null)));
            this.isInstall = opt.get() == 0;
            this.isCanceled = opt.get() == 2;
        } else {
            this.isCanceled = false;
            this.isInstall = false;
        }
        this.backgroundTaskManager = backgroundTaskManager;
    }

    @Override
    public void run(ProgressIndicator indicator) {
        this.upload(this.device, this.uploadFile, indicator, this.project);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void upload(DeviceController device, final File file, final ProgressIndicator indicator, Project project) {
        CountDownLatch countDown = new CountDownLatch(1);
        ArrayList<String> result = new ArrayList<String>();
        if (file == null || !file.exists()) {
            return;
        }
        indicator.setIndeterminate(file.isDirectory());
        indicator.setFraction(0.0);
        if (!this.isInstall && file.length() > 0L) {
            this.timer.schedule(new TimerTask(){

                @Override
                public void run() {
                    FileUploadTask.this.updateUploadProgressBarValue(indicator, file);
                }
            }, 100L, 100L);
        }
        if (this.isInstall) {
            indicator.setIndeterminate(true);
            indicator.setText(String.format(Locale.ENGLISH, ScreenMirroringBundle.message("installing"), file.getName()));
            result.add(device.installHap(file));
            countDown.countDown();
        } else {
            device.uploadFile(file, this.devicePath, (CallBackReceiver)this.getCallbackReceiver(result, countDown, indicator));
        }
        try {
            countDown.await();
        }
        catch (InterruptedException exception) {
            LOGGER.warn("send file interrupted");
            return;
        }
        finally {
            this.receiver = null;
        }
        this.timer.cancel();
        if (!result.isEmpty()) {
            if (result.stream().anyMatch(this::hasErrorInfo)) {
                NotifyUtil.infoNotify(result, project, NotificationType.WARNING);
                this.backgroundTaskManager.cancel();
                return;
            }
            NotifyUtil.infoNotify(result, project, NotificationType.INFORMATION);
        }
    }

    private boolean hasErrorInfo(String errorInfo) {
        if (errorInfo.isEmpty()) {
            return false;
        }
        if (this.isInstall) {
            return errorInfo.contains("code:");
        }
        for (String errorType : Constants.ERROR_INFO_LIST) {
            if (!errorInfo.contains(errorType)) continue;
            return true;
        }
        return false;
    }

    private void updateUploadProgressBarValue(ProgressIndicator indicator, File file) {
        long fileSize = file.length();
        String name = file.getName();
        String filePath = String.format(Locale.ENGLISH, "'%s/%s'", this.devicePath, name);
        double progressValue = (double)this.device.getFileSize(filePath) / (double)fileSize;
        indicator.setFraction(progressValue);
        indicator.setText(String.format(Locale.ENGLISH, ScreenMirroringBundle.message("uploading"), name));
        indicator.setText2(String.format(Locale.ENGLISH, "%f%%", progressValue * 100.0));
    }

    private CanCancelReceiver getCallbackReceiver(final List<String> result, final CountDownLatch countDownLatch, final ProgressIndicator indicator) {
        this.receiver = new CanCancelReceiver(){

            public void cancel() {
                indicator.cancel();
                countDownLatch.countDown();
                FileUploadTask.this.backgroundTaskManager.cancel();
            }

            public boolean isCancelled() {
                return indicator.isCanceled();
            }

            public void processData(String tempResult) {
                result.addAll(FileUploadTask.this.standardizeResult(tempResult));
            }

            public void flush() {
                countDownLatch.countDown();
            }

            public void onThrowable(Exception exception) {
                if (exception instanceof TimeoutException) {
                    DebuggerUtil.notify((String)"File send/recv timeout", null, (NotificationType)NotificationType.WARNING);
                }
                countDownLatch.countDown();
                indicator.cancel();
                FileUploadTask.this.backgroundTaskManager.cancel();
            }
        };
        return this.receiver;
    }

    private List<String> standardizeResult(String result) {
        return List.of(result.split("\n"));
    }

    @Override
    public boolean isCancellable() {
        return !this.isInstall;
    }

    @Override
    public void onCancel() {
        if (this.receiver != null) {
            this.receiver.cancel();
        }
        if (this.backgroundTaskManager != null) {
            this.backgroundTaskManager.cancel();
        }
    }

    @Override
    @Generated
    public String getTitle() {
        return this.title;
    }

    @Generated
    public boolean isCanceled() {
        return this.isCanceled;
    }
}

