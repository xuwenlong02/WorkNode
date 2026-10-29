/* ASCII-only HDC payloads, keeping a targeted whole-field edit in one operation. */
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Base64;

final class MirrorTextCommand {
    static String script(String text,String location,String marker) throws IOException {
        return script(text,location,marker,location!=null);
    }

    static String script(String text,String location,String marker,boolean replace) throws IOException {
        if (text==null || (text.isEmpty() && location==null && !replace) || text.indexOf('\0')>=0
                || text.getBytes(StandardCharsets.UTF_8).length>16384
                || (location!=null && !location.matches("[0-9]+ [0-9]+"))
                || !marker.matches("__WN_TEXT_[a-f0-9]+__"))
            throw new IOException("Invalid text command");
        String encoded=Base64.getEncoder().encodeToString(text.getBytes(StandardCharsets.UTF_8));
        String operation="";
        if (location!=null) {
            // CLI inputText only focuses and inserts; unlike Hypium's component
            // input_text default, it does not clear the previous field value.
            // See OpenHarmony testfwk_arkxtest/uitest/input/ui_input.cpp (TextActionInputWithPoint).
            operation="uitest uiInput inputText "+location+" ''";
        }
        if (replace) operation+=(operation.isEmpty()?"":" && ")
            +"uitest uiInput keyEvent 2072 2017 && uitest uiInput keyEvent 2055";
        if (!text.isEmpty()) operation+=(operation.isEmpty()?"":" && ")+"uitest uiInput text \"$_wn_text\"";
        return "_wn_text=$(printf %s '"+encoded+"' | base64 -d; printf .); "
            +"_wn_text=${_wn_text%.}; "+operation+"; _wn_status=$?; printf '\\n"
            +marker+"%s\\n' \"$_wn_status\"";
    }
}
