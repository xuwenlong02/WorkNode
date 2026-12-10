/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer;

import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import java.util.List;

public class CommonConstants {
    public static final String PACKAGE_PATH = "/data";
    public static final String DATA_PATH = "/data/data";
    public static final String APP_PATH = "/data/app";
    public static final String LOCAL_PATH = "/data/local";
    public static final String TMP_PATH = "/data/local/tmp";
    public static final int MIN_INFO_FILE_SIZE = 0xA00000;
    public static final String PACKAGE_PREFIX = "package:";
    public static final String NAME_TREE_NAME = ExplorerMessageBundle.message("name.tree.name", new Object[0]);
    public static final String PERMISSION_TREE_NAME = ExplorerMessageBundle.message("permission.tree.name", new Object[0]);
    public static final String DATE_TREE_NAME = ExplorerMessageBundle.message("date.tree.name", new Object[0]);
    public static final String SIZE_TREE_NAME = ExplorerMessageBundle.message("size.tree.name", new Object[0]);
    public static final String LINK_PREFIX = "->";
    public static final String EMPTY_STRING = "";
    public static final String TABLE_STRING = "\t";
    public static final String LINE_FEED = "\n";
    public static final String SPACE_STRING = " ";
    public static final int FILE_OPTION_TIME_OUT = 600000;
    public static final int SHELL_COMMAND_TIME_OUT = 3000;
    public static final String TOOL_TIP_PREFIX = "Link target: ";
    public static final String SANDBOX_PATH_PREFIX = "/data/app/el2/100/base";
    public static final int DEFAULT_HEIGHT = 400;
    public static final String LINK_SYMBOL = "l";
    public static final String DIRECTORY_SYMBOL = "d";
    public static final String SLASH = "/";
    public static final String BACKSLASH_PATTERN = "\\\\";
    public static final int FILE_INFO_MIN_SIZE = 8;
    public static final int SANDBOX_FILE_INFO_MIN_SIZE = 9;
    public static final String IP_SEPARATOR = ":";
    public static final int SEARCH_TIME_INTERVAL = 100;
    public static final int DEFAULT_NAME_TREE_WIDTH = 600;
    public static final int DEFAULT_PERMISSION_TREE_WIDTH = 190;
    public static final int DEFAULT_DATE_TREE_WIDTH = 280;
    public static final int DEFAULT_SIZE_TREE_WIDTH = 130;
    public static final String PERMISSION_ERROR = "Permission denied";
    public static final String FAIL = "Fail";
    public static final String SANDBOX_START_ERR = "[Fail][E003001] Invalid bundle name:";
    public static final String RUN_AS_ERROR = "run-as: ";
    public static final String READ_ONLY_ERROR = "Read-only file system";
    public static final String DELETE_ERROR = "rm: ";
    public static final String NEW_FILE_ERROR = "touch: ";
    public static final String NEW_DIRECTORY_ERROR = "mkdir: ";
    public static final List<String> ERROR_INFO_LIST = List.of("Permission denied", "Fail", "run-as: ", "Read-only file system", "rm: ", "touch: ", "mkdir: ");
    public static final String SEARCH_FILE_PREFIX = "ls -l";
    public static final String DELETE_FILE_PREFIX = "rm -r";
    public static final int ERROR_PORT = -1;
    public static final String APPLICATION_INFO = "applicationInfo";
    public static final String HAP_MODULE_INFO = "hapModuleInfos";
    public static final String MAIN_ABILITY = "mainAbility";
    public static final String REQ_PERMISSIONS = "reqPermissions";
    public static final String OHOS_PERMISSION_INTERNET = "ohos.permission.INTERNET";
    public static final String MODULE_TYPE = "moduleType";
    public static final String DEBUG = "debug";
    public static final String APP_PROVISION_TYPE = "appProvisionType";
    public static final String PATH_FORMAT = "\"%s\"";
    public static final String DEFAULT_MONTH = "01";
    public static final String HELP_LINK_ID = "file.explorer.help.url";
    public static final String QUOTES = "'";
    public static final String SEARCH_FILE_COMMAND = "ls -l -A";
    public static final String HTML_LINE_SEPARATOR = "<br>";
}

