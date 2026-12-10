/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.dfx;

import com.huawei.deveco.hdclib.ohos.dfx.NotifyListener;
import com.huawei.deveco.hdclib.ohos.utils.FormatUtil;
import com.huawei.deveco.hdclib.ohos.utils.TraceHelp;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class LogCollectUtil {
    private static final String SLASH = "/";
    private static final int LOG_MIN_LEN = 6;
    private static final int DOMAIN_PROCESS_TAG_INDEX = 5;
    private static final int DOMAIN_PROCESS_TAG_MIN_LEN = 2;
    private static final int PROCESS_INDEX = 1;
    private static final Pattern PREFIX_PATTERN = Pattern.compile("^\\d{2}-\\d{2}\\s+\\d{2}:\\d{2}:\\d{2}\\.\\d{3}.*");
    private static final List<NotifyListener> listeners = NotifyListener.EP.getExtensionList();
    private static final List<String> COMMAND_WHITELIST = List.of("aa start -a", "aa start -p", "aa start", "aa test -b", "aa attach -b", "aa force-stop", "aa process -a EntryAbility -b", "aa appdebug -g", "aa appdebug -b", "aa detach -b", "bm dump -a", "bm dump -g", "bm install -p", "bm uninstall", "bm quickfix -a -f", "fport rm", "fport ls", "fport tcp", "fport", "file send", "file recv", "hilog -v wrap", "hilog -v long", "hilog -r", "hilog", "ls -l -A", "ls -l -d", "ls -l", "ls -d", "ls", "mediatool query", "mediatool recv", "mkdir -p", "mkdir", "rm -rf", "rm -r", "rm", "snapshot_display -f", "tconn", "touch", "timestamps", "track-jpid -a", "track-jpid -p", "track-jpid", "tmode port", "uninstall", "\"uname -a\"", "version", "-b");

    public static String getAnonymousCommand(String command) {
        String realCommand = command.trim();
        return TraceHelp.getAnonymousCommand(realCommand, COMMAND_WHITELIST);
    }

    public static void notifyCollectLog(String eventId, String uniqueId) {
        listeners.forEach(notifyListener -> notifyListener.notifyHdcCommandException(eventId, uniqueId));
    }

    public static String anonymousProcessName(String line) {
        if (line == null) {
            return "";
        }
        Matcher matcher = PREFIX_PATTERN.matcher(line);
        if (!matcher.matches()) {
            return line;
        }
        String[] infos = line.split("\\s+");
        if (infos.length < 6) {
            return line;
        }
        String domainAndProcessAndTag = infos[5];
        String[] items = domainAndProcessAndTag.split(SLASH);
        if (items.length < 2) {
            return line;
        }
        String process = items[1];
        String anonymousProcess = FormatUtil.anonymousString(process);
        int index = line.indexOf(SLASH + process);
        return line.substring(0, index) + SLASH + anonymousProcess + line.substring(index + process.length() + SLASH.length());
    }
}

