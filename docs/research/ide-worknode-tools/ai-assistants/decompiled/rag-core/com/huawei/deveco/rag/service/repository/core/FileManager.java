/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.util.Condition
 *  com.intellij.openapi.vfs.VirtualFile
 *  lombok.Generated
 */
package com.huawei.deveco.rag.service.repository.core;

import com.huawei.deveco.rag.common.RAGError;
import com.huawei.deveco.rag.common.RAGException;
import com.huawei.deveco.rag.common.constants.I18nBundle;
import com.huawei.deveco.rag.framework.annotations.Singleton;
import com.huawei.deveco.rag.model.repository.RepoFileInfo;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.util.Condition;
import com.intellij.openapi.vfs.VirtualFile;
import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import lombok.Generated;

@Singleton
public class FileManager {
    public FileChooserDescriptor createFileChooser(String title, Condition<? super VirtualFile> filter) {
        return new FileChooserDescriptor(true, true, false, false, false, true).withTitle(title).withFileFilter(filter);
    }

    public List<File> filterValidFilesFromFileList(File[] files, String[] validExtensions, long maxTotalFileCount) throws RAGException {
        ArrayList<File> validFiles = new ArrayList<File>();
        if (files == null || files.length == 0) {
            return validFiles;
        }
        for (File file : files) {
            this.processFileEntry(file, validExtensions, maxTotalFileCount, validFiles);
        }
        return validFiles;
    }

    private void processFileEntry(File file, String[] validExtensions, long maxTotalFileCount, List<File> validFiles) throws RAGException {
        if (file == null || !file.exists()) {
            return;
        }
        if ((long)validFiles.size() > maxTotalFileCount) {
            throw new RAGException(RAGError.UI_BANNER_ERROR, I18nBundle.message("Rag.error.doc.knowledge.base.max.file.limit", maxTotalFileCount));
        }
        if (file.isDirectory()) {
            this.collectFilesFromFolderRecursive(file, validExtensions, maxTotalFileCount, validFiles);
        } else if (file.isFile() && this.isValidFileExtension(file, validExtensions)) {
            validFiles.add(file);
        }
    }

    private void collectFilesFromFolderRecursive(File folderFile, String[] validExtensions, long maxTotalFileCount, List<File> collectedFiles) throws RAGException {
        if (!folderFile.exists() || !folderFile.isDirectory()) {
            return;
        }
        File[] files = folderFile.listFiles();
        if (files == null) {
            return;
        }
        for (File file : files) {
            if ((long)collectedFiles.size() > maxTotalFileCount) {
                throw new RAGException(RAGError.UI_BANNER_ERROR, I18nBundle.message("Rag.error.doc.knowledge.base.max.file.limit", maxTotalFileCount));
            }
            if (file.isDirectory()) {
                this.collectFilesFromFolderRecursive(file, validExtensions, maxTotalFileCount, collectedFiles);
                continue;
            }
            if (!file.isFile() || !this.isValidFileExtension(file, validExtensions)) continue;
            collectedFiles.add(file);
        }
    }

    private boolean isValidFileExtension(File file, String[] validExtensions) {
        if (file == null || !file.exists() || !file.isFile()) {
            return false;
        }
        String fileName = file.getName().toLowerCase();
        return Arrays.stream(validExtensions).anyMatch(fileName::endsWith);
    }

    public RepoFileInfo analyzeFile(File file) {
        String canonicalPath;
        if (file == null) {
            throw new RAGException(RAGError.IO_OPERATE_ERROR, "File cannot be null.");
        }
        if (!file.exists()) {
            throw new RAGException(RAGError.IO_OPERATE_ERROR, String.format(Locale.ROOT, "File does not exist: %s.", file.getPath()));
        }
        try {
            canonicalPath = file.getCanonicalPath();
        }
        catch (IOException ex) {
            throw new RAGException(RAGError.IO_OPERATE_ERROR, "Get file canonical path failed.");
        }
        return new RepoFileInfo(file.getName(), canonicalPath, file.length(), file.lastModified());
    }

    @Generated
    public FileManager() {
    }
}

