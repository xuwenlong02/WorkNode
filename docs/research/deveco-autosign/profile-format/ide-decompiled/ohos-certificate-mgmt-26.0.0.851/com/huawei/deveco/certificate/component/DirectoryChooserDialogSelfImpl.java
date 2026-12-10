/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.fileChooser.ex.FileChooserDialogImpl
 *  com.intellij.openapi.ui.DialogWrapper$OkAction
 *  com.intellij.openapi.vfs.VirtualFile
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.certificate.component;

import com.huawei.deveco.certificate.util.SecureFileUtil;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.fileChooser.ex.FileChooserDialogImpl;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.vfs.VirtualFile;
import java.awt.Component;
import org.jetbrains.annotations.NotNull;

public class DirectoryChooserDialogSelfImpl
extends FileChooserDialogImpl {
    public DirectoryChooserDialogSelfImpl(@NotNull FileChooserDescriptor descriptor, @NotNull Component parent) {
        if (descriptor == null) {
            DirectoryChooserDialogSelfImpl.$$$reportNull$$$0(0);
        }
        if (parent == null) {
            DirectoryChooserDialogSelfImpl.$$$reportNull$$$0(1);
        }
        super(descriptor, parent);
        this.myOKAction = new DialogWrapper.OkAction(){

            public void setEnabled(boolean isEnable) {
                super.setEnabled(isEnable && DirectoryChooserDialogSelfImpl.this.isDirectoryNameExist());
            }
        };
    }

    protected void doOKAction() {
        VirtualFile selected = this.myFileSystemTree.getSelectedFile();
        if (selected != null) {
            this.myPathTextField.getField().setText(selected.getPath());
        }
        super.doOKAction();
    }

    private boolean isDirectoryNameExist() {
        if (this.myPathTextField == null) {
            return false;
        }
        return SecureFileUtil.fileExist(this.myPathTextField.getTextFieldText());
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "descriptor";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "parent";
                break;
            }
        }
        objectArray[1] = "com/huawei/deveco/certificate/component/DirectoryChooserDialogSelfImpl";
        objectArray[2] = "<init>";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

