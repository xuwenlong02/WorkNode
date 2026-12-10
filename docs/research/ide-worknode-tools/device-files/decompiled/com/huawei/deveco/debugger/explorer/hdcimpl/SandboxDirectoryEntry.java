/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import java.util.ArrayList;
import java.util.List;

public class SandboxDirectoryEntry {
    public static List<FileEntry> getSandboxEntryList(List<String> directoryNameList, String parentPath) {
        ArrayList<FileEntry> fileEntryList = new ArrayList<FileEntry>();
        for (String name : directoryNameList) {
            fileEntryList.add(SandboxDirectoryEntry.getSandboxDirectoryEntry(name, parentPath));
        }
        return fileEntryList;
    }

    private static FileEntry getSandboxDirectoryEntry(String directoryName, String parentPath) {
        FileEntry fileEntry = Util.getTmpEntry(directoryName);
        fileEntry.setIsFile(false);
        fileEntry.setIsQueriedSymbolicLink(true);
        if (!"".equals(parentPath)) {
            fileEntry.setPath(String.format("%s/%s", parentPath, directoryName));
        } else {
            fileEntry.setPath(directoryName);
        }
        return fileEntry;
    }
}

