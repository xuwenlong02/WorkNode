/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.util.SystemInfo
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.certificate.util;

import com.intellij.openapi.util.SystemInfo;
import java.io.File;
import java.io.IOException;
import java.nio.file.FileSystems;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.attribute.AclEntry;
import java.nio.file.attribute.AclEntryPermission;
import java.nio.file.attribute.AclEntryType;
import java.nio.file.attribute.AclFileAttributeView;
import java.nio.file.attribute.GroupPrincipal;
import java.nio.file.attribute.PosixFilePermission;
import java.nio.file.attribute.PosixFilePermissions;
import java.nio.file.attribute.UserPrincipal;
import java.nio.file.attribute.UserPrincipalLookupService;
import java.util.ArrayList;
import java.util.Set;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class FilePermissionUtil {
    private static final Logger LOGGER = LoggerFactory.getLogger(FilePermissionUtil.class);

    private FilePermissionUtil() {
    }

    public static void changeFilePermission(String filePath) {
        try {
            File file = new File(filePath).getCanonicalFile();
            if (!file.exists()) {
                return;
            }
            Path path = Paths.get(file.getCanonicalPath(), new String[0]);
            if (SystemInfo.isWindows) {
                FilePermissionUtil.changeFilePermissionWindows(path);
                return;
            }
            boolean isPosix = FileSystems.getDefault().supportedFileAttributeViews().contains("posix");
            if (isPosix) {
                Set<PosixFilePermission> perms = PosixFilePermissions.fromString("rw-------");
                Files.setPosixFilePermissions(path, perms);
            }
        }
        catch (IOException e) {
            LOGGER.warn("change file permission failed.");
        }
    }

    private static void changeFilePermissionWindows(Path path) throws IOException {
        UserPrincipalLookupService service = path.getFileSystem().getUserPrincipalLookupService();
        UserPrincipal user = service.lookupPrincipalByName("Users");
        GroupPrincipal systemGroup = service.lookupPrincipalByGroupName("SYSTEM");
        AclEntry entry = AclEntry.newBuilder().setType(AclEntryType.ALLOW).setPrincipal(user).setPermissions(AclEntryPermission.READ_DATA, AclEntryPermission.READ_ATTRIBUTES, AclEntryPermission.READ_NAMED_ATTRS, AclEntryPermission.READ_ACL, AclEntryPermission.WRITE_DATA, AclEntryPermission.APPEND_DATA, AclEntryPermission.WRITE_ATTRIBUTES, AclEntryPermission.WRITE_NAMED_ATTRS, AclEntryPermission.WRITE_ACL, AclEntryPermission.SYNCHRONIZE).build();
        AclEntry entrySystem = AclEntry.newBuilder().setType(AclEntryType.ALLOW).setPrincipal(systemGroup).setPermissions(AclEntryPermission.READ_DATA, AclEntryPermission.READ_ATTRIBUTES, AclEntryPermission.READ_NAMED_ATTRS, AclEntryPermission.WRITE_DATA).build();
        ArrayList<AclEntry> aclEntries = new ArrayList<AclEntry>();
        aclEntries.add(entry);
        aclEntries.add(entrySystem);
        Files.getFileAttributeView(path, AclFileAttributeView.class, new LinkOption[0]).setAcl(aclEntries);
    }
}

