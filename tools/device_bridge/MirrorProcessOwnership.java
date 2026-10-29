/* Exact process classification shared by startup checks and cleanup. */
import java.util.*;

final class MirrorProcessOwnership {
    record Daemon(String pid, String command) {
        String[] args() { return command.split("\\s+"); }

        String description() {
            String[] args=args();
            String token=args.length>2?args[2]:"";
            if (token.contains("@"))
                return "应用 "+token.substring(0,token.indexOf('@'))+" 的自动化测试（UITest PID "+pid+"）";
            for (int i=3;i+1<args.length;i++) {
                if (args[i].equals("--extension-name"))
                    return "UITest 扩展 "+args[i+1]+"（PID "+pid+"）";
            }
            return "DevEco 投屏或 Hypium/uitest 会话（PID "+pid+"）";
        }

        boolean ownedBy(String extension) {
            String[] args=args();
            if (args.length<3 || !args[2].equals("singleness")) return false;
            for (int i=3;i<args.length;i++) {
                if (args[i].equals("--extension-name"))
                    return i+1<args.length && args[i+1].equals(extension);
            }
            return true; // Base daemon created after a clean startup check.
        }
    }

    static List<Daemon> parse(String output) {
        List<Daemon> result=new ArrayList<>();
        for (String line:output.split("\\R")) {
            String[] columns=line.strip().split("\\s+",8);
            if (columns.length!=8 || !columns[1].matches("[0-9]+")) continue;
            String command=columns[7];
            if (!command.matches("^(?:\\S*/)?uitest\\s+start-daemon(?:\\s.*)?$")) continue;
            result.add(new Daemon(columns[1],command.replaceFirst("^\\S+","uitest").strip()));
        }
        return result;
    }
}
