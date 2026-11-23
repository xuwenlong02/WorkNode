/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.OhosDeviceEntry;
import com.huawei.deveco.debugger.explorer.ui.MediaToolFilesUtil;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArraySet;

public class VirtualFileNodeBuilder {
    public static final String MNT_PHOTO = "/mnt/data/100/media_fuse/Photo";
    private static final String EL1_BASE = "/data/app/el1/100/base";
    private static final String EL1_DATABASE = "/data/app/el1/100/database";
    private static final String EL2_BASE = "/data/app/el2/100/base";
    private static final String EL2_DATABASE = "/data/app/el2/100/database";
    private static final String TMP = "/data/local/tmp";
    private static final String HILOG = "/data/log/hilog";
    private static final String FONTS = "/system/fonts";
    private static final String DOCS = "/storage/media/100/local/files/Docs";
    private static final String EMPTY = "";
    private static final String SLASH = "/";
    private static final int MNT_PATH_LEN = 4;
    private static final Set<String> allVirtualPaths = new CopyOnWriteArraySet<String>();
    private static final Set<String> pathsShouldShow = new CopyOnWriteArraySet<String>();
    private static final Map<String, Map<String, String>> parentChildren = new ConcurrentHashMap<String, Map<String, String>>();

    public static boolean isBase(String path) {
        return EL1_BASE.equals(path) || EL1_DATABASE.equals(path) || EL2_BASE.equals(path) || EL2_DATABASE.equals(path);
    }

    public static List<FileEntry> getVirtualChildren(String parentNodePath, OhosDeviceEntry device) {
        List<FileEntry> result = MediaToolFilesUtil.build(parentNodePath, device);
        if (!allVirtualPaths.contains(parentNodePath)) {
            return result;
        }
        if (VirtualFileNodeBuilder.isBase(parentNodePath)) {
            return VirtualFileNodeBuilder.getAppNodeList(parentNodePath, device);
        }
        Map children = parentChildren.getOrDefault(parentNodePath, new HashMap());
        children.forEach((name, path) -> {
            if (path.length() >= 4 && MNT_PHOTO.startsWith((String)path) && !device.isUseMntPhoto()) {
                return;
            }
            FileEntry virtualEntry = Util.getVirtualEntry(name, path);
            result.add(virtualEntry);
            if (pathsShouldShow.contains(path)) {
                virtualEntry.setVirtualLeaf(true);
            }
        });
        result.sort(FileEntry::compareTo);
        return result;
    }

    private static void buildVirtualTree(String path) {
        pathsShouldShow.add(path);
        String[] nodes = path.split(SLASH);
        StringBuilder tempPath = new StringBuilder();
        for (String node : nodes) {
            if (node.isEmpty()) continue;
            String parentNodePath = tempPath.toString();
            tempPath.append(SLASH).append(node);
            if (allVirtualPaths.contains(tempPath.toString())) continue;
            Map children = parentChildren.getOrDefault(parentNodePath, new HashMap());
            children.put(node, tempPath.toString());
            parentChildren.put(parentNodePath, children);
            allVirtualPaths.add(tempPath.toString());
        }
    }

    private static List<FileEntry> getAppNodeList(String parentPath, DeviceEntry device) {
        List<String> clientList = device.getClientList();
        if (clientList.isEmpty()) {
            return new ArrayList<FileEntry>();
        }
        ArrayList<FileEntry> entryList = new ArrayList<FileEntry>();
        for (String name : clientList) {
            FileEntry entry = Util.getVirtualEntry(name, parentPath + SLASH + name);
            entry.setVirtualLeaf(true);
            entryList.add(entry);
        }
        return entryList;
    }

    public static Set<String> getAllVirtualPaths() {
        HashSet<String> virtualPaths = new HashSet<String>();
        virtualPaths.addAll(allVirtualPaths);
        virtualPaths.addAll(parentChildren.keySet());
        return virtualPaths;
    }

    static {
        allVirtualPaths.add(EMPTY);
        VirtualFileNodeBuilder.buildVirtualTree(EL1_BASE);
        VirtualFileNodeBuilder.buildVirtualTree(EL1_DATABASE);
        VirtualFileNodeBuilder.buildVirtualTree(EL2_BASE);
        VirtualFileNodeBuilder.buildVirtualTree(EL2_DATABASE);
        VirtualFileNodeBuilder.buildVirtualTree(TMP);
        VirtualFileNodeBuilder.buildVirtualTree(HILOG);
        VirtualFileNodeBuilder.buildVirtualTree(FONTS);
        VirtualFileNodeBuilder.buildVirtualTree(DOCS);
        VirtualFileNodeBuilder.buildVirtualTree(MNT_PHOTO);
    }
}

