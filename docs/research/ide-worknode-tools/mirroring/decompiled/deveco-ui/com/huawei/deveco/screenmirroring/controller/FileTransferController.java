/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 */
package com.huawei.deveco.screenmirroring.controller;

import com.huawei.deveco.screenmirroring.common.util.NotifyUtil;
import com.huawei.deveco.screenmirroring.common.util.ScreenMirroringBundle;
import com.huawei.deveco.screenmirroring.controller.DeviceController;
import com.huawei.deveco.screenmirroring.service.task.BackgroundTaskManager;
import com.huawei.deveco.screenmirroring.service.task.FileUploadTask;
import com.huawei.deveco.screenmirroring.ui.component.VideoPanel;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import java.awt.datatransfer.DataFlavor;
import java.awt.datatransfer.UnsupportedFlavorException;
import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import javax.swing.TransferHandler;

public class FileTransferController
implements Disposable {
    private static final Logger LOGGER = Logger.getInstance(FileTransferController.class);
    private VideoPanel videoPanel;
    private BackgroundTaskManager backgroundTaskManager;
    private Project project;

    public FileTransferController(VideoPanel videoPanel, Project project) {
        this.videoPanel = videoPanel;
        this.project = project;
        this.backgroundTaskManager = new BackgroundTaskManager(project);
        Disposer.register((Disposable)videoPanel, (Disposable)this);
        Disposer.register((Disposable)this, (Disposable)this.backgroundTaskManager);
        this.installDnD();
    }

    public void cancel() {
        if (this.backgroundTaskManager != null) {
            this.backgroundTaskManager.cancel();
        }
    }

    private void installDnD() {
        this.videoPanel.setTransferHandler(new TransferHandler(){

            @Override
            public boolean canImport(TransferHandler.TransferSupport support) {
                return support.isDataFlavorSupported(DataFlavor.javaFileListFlavor);
            }

            @Override
            public boolean importData(TransferHandler.TransferSupport support) {
                return FileTransferController.this.importData(support);
            }
        });
    }

    private boolean importData(TransferHandler.TransferSupport support) {
        if (this.backgroundTaskManager.isRunning() || !support.isDataFlavorSupported(DataFlavor.javaFileListFlavor)) {
            return false;
        }
        DeviceController currentDevice = this.videoPanel.getDevice();
        if (currentDevice == null) {
            return false;
        }
        List<File> fileList = this.extractFileList(support);
        if (fileList == null || fileList.isEmpty()) {
            return false;
        }
        if (!this.validateFileCount(fileList)) {
            return false;
        }
        this.processFiles(currentDevice, fileList);
        return true;
    }

    private List<File> extractFileList(TransferHandler.TransferSupport support) {
        try {
            Object transferData = support.getTransferable().getTransferData(DataFlavor.javaFileListFlavor);
            if (!(transferData instanceof List)) {
                return new ArrayList<File>();
            }
            List rawList = (List)transferData;
            return rawList.stream().filter(data -> data instanceof File).map(data -> (File)data).toList();
        }
        catch (UnsupportedFlavorException | IOException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "Error occurred while trying to import data: %s", exception.getMessage()));
            return new ArrayList<File>();
        }
    }

    private boolean validateFileCount(List<File> fileList) {
        if (fileList.size() > 20) {
            NotifyUtil.infoNotify(List.of(ScreenMirroringBundle.message("file.size.limit.notify")), this.project, NotificationType.WARNING);
            return false;
        }
        return true;
    }

    private void processFiles(DeviceController device, List<File> fileList) {
        for (File file : fileList) {
            if (!NotifyUtil.validateFile(file)) break;
            FileUploadTask uploadTask = new FileUploadTask(device, file, "/storage/media/100/local/files/Docs/Download", this.project, this.backgroundTaskManager);
            if (uploadTask.isCanceled()) continue;
            this.backgroundTaskManager.submit(uploadTask);
        }
    }

    public void dispose() {
        this.project = null;
        this.videoPanel = null;
        this.backgroundTaskManager = null;
    }
}

