/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.fileChooser.FileChooser
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.fileChooser.FileChooserDescriptorFactory
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VfsUtil
 *  com.intellij.openapi.vfs.VirtualFile
 */
package com.huawei.deveco.certificate.util;

import com.intellij.ide.util.PropertiesComponent;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.fileChooser.FileChooser;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.fileChooser.FileChooserDescriptorFactory;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VfsUtil;
import com.intellij.openapi.vfs.VirtualFile;
import java.awt.Component;
import java.io.File;
import java.util.Optional;
import javax.swing.JPanel;
import javax.swing.JTextField;

public class KeyCSRFileUtil {
    private static final Logger LOGGER = Logger.getInstance(KeyCSRFileUtil.class);

    public static Optional<String> getParentPath(String path) {
        if (StringUtil.isEmpty((String)path)) {
            return Optional.empty();
        }
        File file = new File(path);
        if (file.exists()) {
            return Optional.ofNullable(file.getParent());
        }
        return Optional.empty();
    }

    public static void excuteChooseExisting(JTextField keyStorePathInput, Project project, JPanel rootPanel) {
        File lastKeyStoreFile;
        String lastKeystorePath;
        String keyStorePath = keyStorePathInput.getText().trim();
        File keyStoreFile = new File(keyStorePath);
        VirtualFile keyStoreVirtualFile = keyStoreFile.exists() ? LocalFileSystem.getInstance().findFileByIoFile(keyStoreFile) : ((lastKeystorePath = PropertiesComponent.getInstance((Project)project).getValue("last_keystore_path")) == null ? VfsUtil.getUserHomeDir() : ((lastKeyStoreFile = new File(lastKeystorePath)).exists() ? LocalFileSystem.getInstance().findFileByIoFile(lastKeyStoreFile) : VfsUtil.getUserHomeDir()));
        FileChooserDescriptor descriptor = FileChooserDescriptorFactory.createSingleFileNoJarsDescriptor();
        VirtualFile file = FileChooser.chooseFile((FileChooserDescriptor)descriptor, (Component)rootPanel, null, (VirtualFile)keyStoreVirtualFile);
        if (file != null) {
            keyStorePathInput.setText(FileUtil.toSystemDependentName((String)file.getPath()));
        }
    }

    public static Integer convertStringToInteger(String input) {
        Integer result = 0;
        try {
            result = Integer.parseInt(input);
        }
        catch (NumberFormatException e) {
            LOGGER.info("Number format error");
        }
        return result;
    }
}

