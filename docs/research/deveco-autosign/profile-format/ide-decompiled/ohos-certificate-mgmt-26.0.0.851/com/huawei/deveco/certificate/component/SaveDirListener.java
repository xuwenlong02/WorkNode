/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.fileChooser.FileChooserDescriptorFactory
 *  com.intellij.openapi.fileChooser.FileChooserFactory
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.ui.TextFieldWithBrowseButton
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VfsUtil
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.util.SystemProperties
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.certificate.component;

import com.huawei.deveco.certificate.component.DirectoryChooserDialogSelfImpl;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.certificate.util.SecureFileUtil;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.fileChooser.FileChooserDescriptorFactory;
import com.intellij.openapi.fileChooser.FileChooserFactory;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.ui.TextFieldWithBrowseButton;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VfsUtil;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.util.SystemProperties;
import java.awt.Component;
import java.awt.event.ActionEvent;
import java.awt.event.ActionListener;
import java.io.File;
import javax.swing.JPanel;
import org.jetbrains.annotations.Nullable;

public abstract class SaveDirListener
implements ActionListener {
    private final JPanel myContentPanel;
    private final TextFieldWithBrowseButton myTextField;
    private final String myDialogTitle;

    public SaveDirListener(JPanel contentPanel, TextFieldWithBrowseButton textField, String dialogTitle) {
        this.myContentPanel = contentPanel;
        this.myTextField = textField;
        this.myDialogTitle = dialogTitle;
    }

    @Nullable
    protected abstract String getDefaultLocation() throws CertificateException;

    @Override
    public void actionPerformed(ActionEvent event) {
        try {
            String path = this.myTextField.getText().trim();
            String defaultLocation = this.getDefaultLocation();
            if (path.isEmpty() || !SecureFileUtil.fileExist(path)) {
                path = !StringUtil.isEmpty((String)defaultLocation) ? defaultLocation : SystemProperties.getUserHome();
            }
            File file = new File(path);
            if (!SecureFileUtil.fileExist(path)) {
                path = SystemProperties.getUserHome();
            }
            this.saveDir(file, path);
        }
        catch (CertificateException exception) {
            Messages.showErrorDialog((String)exception.getMessage(), (String)exception.getTitle());
        }
    }

    private void saveDir(File file, String path) {
        VirtualFile[] virtualFileArray;
        FileChooserDescriptor descriptor = FileChooserDescriptorFactory.createSingleFolderDescriptor();
        descriptor.setTitle(this.myDialogTitle);
        DirectoryChooserDialogSelfImpl saveDirectoryDialog = SystemInfo.isWindows ? new DirectoryChooserDialogSelfImpl(descriptor, this.myContentPanel) : FileChooserFactory.getInstance().createFileChooser(descriptor, null, (Component)this.myContentPanel);
        VirtualFile vf = LocalFileSystem.getInstance().findFileByIoFile(file.exists() ? file : new File(path));
        if (vf != null) {
            VirtualFile[] virtualFileArray2 = new VirtualFile[1];
            virtualFileArray = virtualFileArray2;
            virtualFileArray2[0] = vf;
        } else {
            virtualFileArray = new VirtualFile[]{};
        }
        VirtualFile[] initialSelection = virtualFileArray;
        VirtualFile[] chosenFiles = saveDirectoryDialog.choose(null, initialSelection);
        if (chosenFiles.length > 0) {
            VirtualFile selectedDir = chosenFiles[0];
            if (selectedDir == null) {
                selectedDir = VfsUtil.getUserHomeDir();
            }
            String directoryPath = selectedDir.getPath();
            if (SystemInfo.isWindows) {
                directoryPath = directoryPath.replace("/", File.separator);
            }
            this.myTextField.setText(directoryPath);
        }
    }
}

