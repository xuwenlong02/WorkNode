/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

import com.huawei.deveco.debugger.explorer.Util;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileInfo;
import com.huawei.deveco.debugger.explorer.hdcimpl.SandboxFileInfo;
import java.time.LocalDate;
import java.util.List;
import java.util.Locale;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class FileEntry
implements Comparable<FileEntry> {
    @NotNull
    private String path;
    @NotNull
    private String name;
    @NotNull
    private String type;
    @NotNull
    private String permissions;
    @NotNull
    private final String owner;
    @NotNull
    private final String group;
    @NotNull
    private String month;
    @NotNull
    private String date;
    @NotNull
    private String time;
    @NotNull
    private String size;
    @Nullable
    private String extraInfo;
    private boolean isFile;
    private boolean isLink;
    private boolean isVirtualLeaf;
    private boolean isUseHyperLink;
    private boolean isQueriedSymbolicLink;
    private boolean isUploadChild;
    private final int fileNum;
    private long fileSize;
    private boolean isVirtual;

    public FileEntry(@NotNull String hdcResult, @NotNull String path, boolean isFile, boolean isLink) {
        int tempNum;
        if (hdcResult == null) {
            FileEntry.$$$reportNull$$$0(0);
        }
        if (path == null) {
            FileEntry.$$$reportNull$$$0(1);
        }
        this.size = "0B";
        this.isUploadChild = false;
        this.isVirtual = false;
        this.month = "";
        this.isFile = isFile;
        this.isQueriedSymbolicLink = !isLink;
        this.isLink = isLink;
        String fileInfo = hdcResult;
        List<String> fileInfoList = Util.getSubstrings(fileInfo);
        if (fileInfoList.size() > FileInfo.SIZE.getIndex() && fileInfoList.get(FileInfo.SIZE.getIndex()).contains(",")) {
            fileInfo = fileInfo.replace(" " + fileInfoList.get(FileInfo.SIZE.getIndex()), "");
            fileInfoList = Util.getSubstrings(fileInfo);
        }
        if (fileInfoList.size() < 8) {
            fileInfo = "--------- 1 root root 0 1970-01-01 00:00 default";
            fileInfoList = Util.getSubstrings(fileInfo);
        }
        this.permissions = fileInfoList.get(FileInfo.PERMISSIONS.getIndex());
        this.type = FileEntry.getType(this.permissions);
        try {
            tempNum = Integer.parseInt(fileInfoList.get(FileInfo.FILE_NUM.getIndex()));
        }
        catch (NumberFormatException exception) {
            tempNum = 0;
        }
        this.fileNum = tempNum;
        this.owner = fileInfoList.get(FileInfo.OWNER.getIndex());
        this.group = fileInfoList.get(FileInfo.GROUP.getIndex());
        this.setFileSize(fileInfoList.get(FileInfo.SIZE.getIndex()));
        this.date = fileInfoList.get(FileInfo.DATE.getIndex());
        this.time = fileInfoList.get(FileInfo.TIME.getIndex());
        this.name = fileInfoList.get(FileInfo.NAME.getIndex());
        this.setExtraInfo(fileInfo);
        this.path = path;
    }

    public FileEntry(@NotNull String hdcResult, @NotNull String path, boolean isFile) {
        int tempNum;
        if (hdcResult == null) {
            FileEntry.$$$reportNull$$$0(2);
        }
        if (path == null) {
            FileEntry.$$$reportNull$$$0(3);
        }
        this.size = "0B";
        this.isUploadChild = false;
        this.isVirtual = false;
        this.isFile = isFile;
        this.isQueriedSymbolicLink = false;
        this.isLink = false;
        String fileInfo = hdcResult;
        List<String> fileInfoList = Util.getSubstrings(fileInfo);
        if (fileInfoList.get(SandboxFileInfo.SIZE.getIndex()).contains(",")) {
            fileInfo = fileInfo.replace(" " + fileInfoList.get(SandboxFileInfo.SIZE.getIndex()), "");
            fileInfoList = Util.getSubstrings(fileInfo);
        }
        if (fileInfoList.size() < 9) {
            fileInfo = "--------- 1 0 0 0 JANUARY 1 00:00 default";
            fileInfoList = Util.getSubstrings(fileInfo);
        }
        this.permissions = fileInfoList.get(SandboxFileInfo.PERMISSIONS.getIndex());
        this.type = FileEntry.getType(this.permissions);
        try {
            tempNum = Integer.parseInt(fileInfoList.get(SandboxFileInfo.FILE_NUM.getIndex()));
        }
        catch (NumberFormatException exception) {
            tempNum = 0;
        }
        this.fileNum = tempNum;
        this.owner = fileInfoList.get(SandboxFileInfo.OWNER.getIndex());
        this.group = fileInfoList.get(SandboxFileInfo.GROUP.getIndex());
        this.setFileSize(fileInfoList.get(SandboxFileInfo.SIZE.getIndex()));
        this.month = fileInfoList.get(SandboxFileInfo.MONTH.getIndex());
        this.date = fileInfoList.get(SandboxFileInfo.DATE.getIndex());
        if (this.date.length() == 1) {
            this.date = String.format(Locale.ENGLISH, "0%s", this.date);
        }
        this.time = fileInfoList.get(SandboxFileInfo.TIME.getIndex());
        int nameIndex = fileInfo.indexOf(this.time) + this.time.length();
        this.name = nameIndex < this.time.length() || nameIndex >= fileInfo.length() ? "default" : fileInfo.substring(nameIndex).trim();
        this.extraInfo = "";
        this.path = path;
    }

    private void setExtraInfo(String fileInfo) {
        if (!fileInfo.contains(this.name) || !fileInfo.contains(this.time)) {
            return;
        }
        int extraInfoIndex = fileInfo.indexOf(this.name) + this.name.length();
        if (extraInfoIndex >= fileInfo.length()) {
            return;
        }
        this.extraInfo = fileInfo.substring(extraInfoIndex).trim();
        int nameIndex = fileInfo.indexOf(this.time) + this.time.length();
        if (nameIndex >= fileInfo.length() || this.extraInfo.isEmpty()) {
            return;
        }
        if (!fileInfo.contains("->")) {
            this.name = fileInfo.substring(nameIndex).trim().replaceAll("\\\\", "");
        }
        if (fileInfo.contains("->")) {
            this.name = fileInfo.substring(nameIndex, fileInfo.indexOf("->")).trim();
        }
    }

    private static String getType(String permissions) {
        if (permissions == null || permissions.isEmpty()) {
            return "unknown";
        }
        return switch (permissions.charAt(0)) {
            case '-' -> "file";
            case 'b' -> "block";
            case 'c' -> "character";
            case 'd' -> "directory";
            case 'l' -> "link";
            case 's' -> "socket";
            case 'p' -> "fifo";
            default -> "unknown";
        };
    }

    @NotNull
    public String getName() {
        String string = this.name;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(4);
        }
        return string;
    }

    public void setName(@NotNull String name) {
        if (name == null) {
            FileEntry.$$$reportNull$$$0(5);
        }
        this.name = name;
    }

    @NotNull
    public String getType() {
        String string = this.type;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(6);
        }
        return string;
    }

    public void setType(@NotNull String type) {
        if (type == null) {
            FileEntry.$$$reportNull$$$0(7);
        }
        this.type = type;
    }

    @NotNull
    public String getPermissions() {
        String string = this.permissions;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(8);
        }
        return string;
    }

    public void setPermissions(@NotNull String permissions) {
        if (permissions == null) {
            FileEntry.$$$reportNull$$$0(9);
        }
        this.permissions = permissions;
    }

    @Nullable
    public String getExtraInfo() {
        return this.extraInfo;
    }

    @NotNull
    public String getSize() {
        String string = this.size;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(10);
        }
        return string;
    }

    public void setSize(@NotNull String size) {
        if (size == null) {
            FileEntry.$$$reportNull$$$0(11);
        }
        this.size = size;
    }

    @NotNull
    public String getTime() {
        String string = this.time;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(12);
        }
        return string;
    }

    public void setTime(@NotNull String time) {
        if (time == null) {
            FileEntry.$$$reportNull$$$0(13);
        }
        this.time = time;
    }

    @NotNull
    public String getDate() {
        if (!"".equals(this.month)) {
            String string = String.format(Locale.ENGLISH, "%d-%s-%s", LocalDate.now().getYear(), Month.getMonthNumber(this.month), this.date);
            if (string == null) {
                FileEntry.$$$reportNull$$$0(14);
            }
            return string;
        }
        String string = this.date;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(15);
        }
        return string;
    }

    public void setDate(@NotNull String date) {
        if (date == null) {
            FileEntry.$$$reportNull$$$0(16);
        }
        this.date = date;
    }

    @NotNull
    public String getMonth() {
        String string = this.month;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(17);
        }
        return string;
    }

    public void setMonth(@NotNull String month) {
        if (month == null) {
            FileEntry.$$$reportNull$$$0(18);
        }
        this.month = month;
    }

    @NotNull
    public String getGroup() {
        String string = this.group;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(19);
        }
        return string;
    }

    @NotNull
    public String getPath() {
        String string = this.path;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(20);
        }
        return string;
    }

    public int getFileNum() {
        return this.fileNum;
    }

    @NotNull
    public String getOwner() {
        String string = this.owner;
        if (string == null) {
            FileEntry.$$$reportNull$$$0(21);
        }
        return string;
    }

    public long getFileSize() {
        return this.fileSize;
    }

    public void setFileSize(long fileSize) {
        this.fileSize = fileSize;
    }

    public void setPath(@NotNull String path) {
        if (path == null) {
            FileEntry.$$$reportNull$$$0(22);
        }
        this.path = path;
    }

    public boolean isFile() {
        return this.isFile;
    }

    public void setIsFile(boolean isFile) {
        this.isFile = isFile;
    }

    public boolean isLink() {
        return this.isLink;
    }

    public boolean isQueriedSymbolicLink() {
        return this.isQueriedSymbolicLink;
    }

    public void setIsQueriedSymbolicLink(boolean isQueriedSymbolicLink) {
        this.isQueriedSymbolicLink = isQueriedSymbolicLink;
    }

    public boolean isSearchedChildren() {
        return this.isUploadChild;
    }

    public void setIsUploadChild(boolean isUploadChild) {
        this.isUploadChild = isUploadChild;
    }

    private void setFileSize(String info) {
        try {
            this.fileSize = Long.parseLong(info);
        }
        catch (NumberFormatException exception) {
            this.fileSize = 0L;
            return;
        }
        this.size = Util.getSize(this.fileSize);
    }

    public void updateFileInfo(FileEntry newFile) {
        this.setSize(newFile.getSize());
        this.setMonth("");
        this.setDate(newFile.getDate());
        this.setTime(newFile.getTime());
        this.setPermissions(newFile.getPermissions());
        this.setFileSize(newFile.getFileSize());
    }

    public String toString() {
        return String.join((CharSequence)" ", this.name, this.permissions, this.getDate(), this.time, this.size);
    }

    @Override
    public int compareTo(FileEntry fileEntry) {
        return this.name.compareToIgnoreCase(fileEntry.name);
    }

    public boolean isVirtual() {
        return this.isVirtual;
    }

    public void setVirtual(boolean virtual) {
        this.isVirtual = virtual;
    }

    public boolean isVirtualLeaf() {
        return this.isVirtualLeaf;
    }

    public void setVirtualLeaf(boolean virtualLeaf) {
        this.isVirtualLeaf = virtualLeaf;
    }

    public boolean isUseHyperLink() {
        return this.isUseHyperLink;
    }

    public void setUseHyperLink(boolean useHyperLink) {
        this.isUseHyperLink = useHyperLink;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 4, 6, 8, 10, 12, 14, 15, 17, 19, 20, 21 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "hdcResult";
                break;
            }
            case 1: 
            case 3: 
            case 22: {
                objectArray2 = objectArray3;
                objectArray3[0] = "path";
                break;
            }
            case 4: 
            case 6: 
            case 8: 
            case 10: 
            case 12: 
            case 14: 
            case 15: 
            case 17: 
            case 19: 
            case 20: 
            case 21: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/deveco/debugger/explorer/hdcimpl/FileEntry";
                break;
            }
            case 5: {
                objectArray2 = objectArray3;
                objectArray3[0] = "name";
                break;
            }
            case 7: {
                objectArray2 = objectArray3;
                objectArray3[0] = "type";
                break;
            }
            case 9: {
                objectArray2 = objectArray3;
                objectArray3[0] = "permissions";
                break;
            }
            case 11: {
                objectArray2 = objectArray3;
                objectArray3[0] = "size";
                break;
            }
            case 13: {
                objectArray2 = objectArray3;
                objectArray3[0] = "time";
                break;
            }
            case 16: {
                objectArray2 = objectArray3;
                objectArray3[0] = "date";
                break;
            }
            case 18: {
                objectArray2 = objectArray3;
                objectArray3[0] = "month";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/deveco/debugger/explorer/hdcimpl/FileEntry";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[1] = "getName";
                break;
            }
            case 6: {
                objectArray = objectArray2;
                objectArray2[1] = "getType";
                break;
            }
            case 8: {
                objectArray = objectArray2;
                objectArray2[1] = "getPermissions";
                break;
            }
            case 10: {
                objectArray = objectArray2;
                objectArray2[1] = "getSize";
                break;
            }
            case 12: {
                objectArray = objectArray2;
                objectArray2[1] = "getTime";
                break;
            }
            case 14: 
            case 15: {
                objectArray = objectArray2;
                objectArray2[1] = "getDate";
                break;
            }
            case 17: {
                objectArray = objectArray2;
                objectArray2[1] = "getMonth";
                break;
            }
            case 19: {
                objectArray = objectArray2;
                objectArray2[1] = "getGroup";
                break;
            }
            case 20: {
                objectArray = objectArray2;
                objectArray2[1] = "getPath";
                break;
            }
            case 21: {
                objectArray = objectArray2;
                objectArray2[1] = "getOwner";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "<init>";
                break;
            }
            case 4: 
            case 6: 
            case 8: 
            case 10: 
            case 12: 
            case 14: 
            case 15: 
            case 17: 
            case 19: 
            case 20: 
            case 21: {
                break;
            }
            case 5: {
                objectArray = objectArray;
                objectArray[2] = "setName";
                break;
            }
            case 7: {
                objectArray = objectArray;
                objectArray[2] = "setType";
                break;
            }
            case 9: {
                objectArray = objectArray;
                objectArray[2] = "setPermissions";
                break;
            }
            case 11: {
                objectArray = objectArray;
                objectArray[2] = "setSize";
                break;
            }
            case 13: {
                objectArray = objectArray;
                objectArray[2] = "setTime";
                break;
            }
            case 16: {
                objectArray = objectArray;
                objectArray[2] = "setDate";
                break;
            }
            case 18: {
                objectArray = objectArray;
                objectArray[2] = "setMonth";
                break;
            }
            case 22: {
                objectArray = objectArray;
                objectArray[2] = "setPath";
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 4, 6, 8, 10, 12, 14, 15, 17, 19, 20, 21 -> new IllegalStateException(string);
        };
    }

    private static enum Month {
        JANUARY("JANUARY", "01"),
        FEBRUARY("FEBRUARY", "02"),
        MARCH("MARCH", "03"),
        APRIL("APRIL", "04"),
        MAY("MAY", "05"),
        JUNE("JUNE", "06"),
        JULY("JULY", "07"),
        AUGUST("AUGUST", "08"),
        SEPTEMBER("SEPTEMBER", "09"),
        OCTOBER("OCTOBER", "10"),
        NOVEMBER("NOVEMBER", "11"),
        DECEMBER("DECEMBER", "12");

        private final String name;
        private final String number;

        private Month(String name, String number) {
            this.name = name;
            this.number = number;
        }

        public String getName() {
            return this.name;
        }

        public String getNumber() {
            return this.number;
        }

        private static String getMonthNumber(String monthName) {
            if (monthName == null || monthName.isEmpty()) {
                return "01";
            }
            String tmpMonth = monthName.toUpperCase(Locale.ENGLISH);
            for (Month month : Month.values()) {
                if (!month.name.startsWith(tmpMonth)) continue;
                return month.number;
            }
            return "01";
        }
    }
}

