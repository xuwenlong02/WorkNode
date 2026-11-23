/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.screenmirroring.common.configuration;

import com.huawei.deveco.screenmirroring.common.util.KeyCodeMapBundle;
import com.huawei.deveco.screenmirroring.common.util.ScreenMirroringBundle;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

public class Constants {
    public static final String SCREEN_MIRRORING_WINDOW_NAME = ScreenMirroringBundle.message("screen.mirroring");
    public static final String SCREEN_MIRRORING_WINDOW_ID = "ScreenMirroring";
    public static final String MOUSE_LEFT = "mouseLeft";
    public static final String MOUSE_RIGHT = "mouseRight";
    public static final String MOUSE_MIDDLE = "mouseMiddle";
    public static final int TIME_OUT = 500;
    public static final String SHIFT = KeyCodeMapBundle.message(String.valueOf(16));
    public static final String ALT = KeyCodeMapBundle.message(String.valueOf(18));
    public static final String CTRL = KeyCodeMapBundle.message(String.valueOf(17));
    public static final String SHIFT_COMMAND = String.format(Locale.ENGLISH, " -d %s %%s -u %s ", SHIFT, SHIFT);
    public static final String ALT_COMMAND = String.format(Locale.ENGLISH, " -d %s %%s -u %s ", ALT, ALT);
    public static final String CTRL_COMMAND = String.format(Locale.ENGLISH, " -d %s %%s -u %s ", CTRL, CTRL);
    public static final String INPUT_COMMAND = "uinput -K %s";
    public static final int FILE_UPLOAD_TIME_OUT = 600000;
    public static final String DEFAULT_UPLOAD_PATH = "/storage/media/100/local/files/Docs/Download";
    public static final String TWO_IN_ONE = "2in1";
    public static final int SEARCH_TIME_INTERVAL = 100;
    public static final String HAP_SUBFIX = ".hap";
    public static final String HSP_SUBFIX = ".hsp";
    public static final String SPACE_STRING = " ";
    public static final int SIZE_INDEX = 4;
    public static final int FILE_COUNT_LIMIT = 20;
    public static final String READ_ONLY_ERROR = "Read-only file system";
    public static final String PERMISSION_ERROR = "Permission denied";
    public static final String FAIL = "Fail";
    public static final String ERROR_CODE = "code:";
    public static final List<String> ERROR_INFO_LIST = List.of("Permission denied", "Fail", "Read-only file system");
    public static final String LINE_FEED = "\n";
    public static final Pattern FILE_NAME_PATTERN = Pattern.compile("^[\\w.@ +=\\-\\u4E00-\\u9FFF]+$");
    public static final Pattern FILE_PATH_PATTERN = Pattern.compile("^[\\w\\\\\\\\:/.@ +=()\\[\\]\\u4E00-\\u9FFF-]+$");
}

