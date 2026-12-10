/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

import java.util.Locale;

public class CommandBuilder {
    private static final String FTP_COMMAND_PREFIX = "ftpget -p %d -P guest -u anonymous localhost %s %s %s";
    private static final String FTP_SEARCH_COMMAND = "-l";
    private static final String FTP_DELETE_FILE_COMMAND = "-d";
    private static final String FTP_DELETE_DIRECTORY_COMMAND = "-D";
    private static final String FTP_NEW_DIRECTORY_COMMAND = "-M";
    private static final String FTP_SEND_FILE_COMMAND = "-s";
    private static final String FTP_RECV_FILE_COMMAND = "-g";
    private static final String SHELL_PATH_FORMAT = "'%s'";

    public String searchFile(String path, int ftpPort) {
        String filePath = "";
        if (!path.isEmpty()) {
            filePath = String.format(Locale.ENGLISH, SHELL_PATH_FORMAT, path);
        }
        if (ftpPort != -1) {
            return String.format(Locale.ENGLISH, FTP_COMMAND_PREFIX, ftpPort, FTP_SEARCH_COMMAND, filePath, "");
        }
        return String.format(Locale.ENGLISH, "%s %s", "ls -l -A", filePath);
    }

    public String queryLink(String path) {
        String filePath = String.format(Locale.ENGLISH, SHELL_PATH_FORMAT, path);
        return String.format(Locale.ENGLISH, "ls -l -d '%s'", filePath);
    }

    public String delete(String path, boolean isFile, int ftpPort) {
        String filePath = String.format(Locale.ENGLISH, SHELL_PATH_FORMAT, path);
        if (ftpPort != -1) {
            if (isFile) {
                return String.format(Locale.ENGLISH, FTP_COMMAND_PREFIX, ftpPort, FTP_DELETE_FILE_COMMAND, filePath, "");
            }
            return String.format(Locale.ENGLISH, FTP_COMMAND_PREFIX, ftpPort, FTP_DELETE_DIRECTORY_COMMAND, filePath, "");
        }
        return String.format(Locale.ENGLISH, "rm -r %s", filePath);
    }

    public String newDirectory(String path, String directoryName, int ftpPort) {
        String filePath = String.format(Locale.ENGLISH, "'%s/%s'", path, directoryName);
        if (ftpPort != -1) {
            return String.format(Locale.ENGLISH, FTP_COMMAND_PREFIX, ftpPort, FTP_NEW_DIRECTORY_COMMAND, filePath, "");
        }
        return String.format(Locale.ENGLISH, "mkdir -p %s", filePath);
    }

    public String newFile(String path, String fileName) {
        return String.format(Locale.ENGLISH, "touch '%s/%s'", path, fileName);
    }

    public String sendFile(String localPath, String remotePath, int ftpPort) {
        if (ftpPort != -1) {
            String local = String.format(Locale.ENGLISH, SHELL_PATH_FORMAT, localPath);
            String remote = String.format(Locale.ENGLISH, SHELL_PATH_FORMAT, remotePath);
            return String.format(Locale.ENGLISH, FTP_COMMAND_PREFIX, ftpPort, FTP_SEND_FILE_COMMAND, local, remote);
        }
        return String.format(Locale.ENGLISH, "file send \"%s\" \"%s\"", localPath, remotePath);
    }

    public String recvFile(String remotePath, String localPath, int ftpPort) {
        if (ftpPort != -1) {
            String local = String.format(Locale.ENGLISH, SHELL_PATH_FORMAT, localPath);
            String remote = String.format(Locale.ENGLISH, SHELL_PATH_FORMAT, remotePath);
            return String.format(Locale.ENGLISH, FTP_COMMAND_PREFIX, ftpPort, FTP_RECV_FILE_COMMAND, local, remote);
        }
        return String.format(Locale.ENGLISH, "file recv \"%s\" \"%s\"", remotePath, localPath);
    }

    public String copyFile(String sourcePath, String destinationPath) {
        return String.format(Locale.ENGLISH, "cp '%s' '%s'", sourcePath, destinationPath);
    }
}

