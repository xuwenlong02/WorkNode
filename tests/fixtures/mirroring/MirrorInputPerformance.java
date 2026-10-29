/* Exercise the real bridge coalescer and mailbox without a device or native UI. */
import com.alibaba.fastjson2.JSONObject;
import java.lang.reflect.Method;
import java.util.*;
import java.util.concurrent.*;

public final class MirrorInputPerformance {
    private static Method merger;

    private static MirrorInputQueue<JSONObject> queue(int capacity) {
        return new MirrorInputQueue<>(capacity, (left,right) -> {
            try { return (JSONObject)merger.invoke(null,left,right); }
            catch (ReflectiveOperationException e) { throw new RuntimeException(e); }
        });
    }

    private static JSONObject command(String type, String text) {
        return new JSONObject(Map.of("type",type,"text",text));
    }

    private static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    private static void verifyReplacement() throws Exception {
        String value="\u4e2d\u6587\ud83d\ude42 ' \" $() `\n\n";
        String marker="__WN_TEXT_123abc__";
        String script=MirrorTextCommand.script(value,"50 100",marker);
        String focus="uitest uiInput inputText 50 100 ''";
        String clear="uitest uiInput keyEvent 2072 2017 && uitest uiInput keyEvent 2055";
        String insert="uitest uiInput text \"$_wn_text\"";
        check(script.contains(focus+" && "+clear+" && "+insert),"replacement must focus, select all, clear, then insert");
        String encoded=Base64.getEncoder().encodeToString(value.getBytes(java.nio.charset.StandardCharsets.UTF_8));
        check(script.contains("'"+encoded+"'"),"replacement changed Unicode or trailing newlines");
        check(script.chars().allMatch(c -> c<128),"HDC command must contain only ASCII");
        String empty=MirrorTextCommand.script("","50 100",marker);
        check(empty.contains(clear) && !empty.contains(insert),"empty replacement must clear without inserting");
        String typing=MirrorTextCommand.script(value,null,marker);
        check(typing.contains(insert) && !typing.contains(clear),"direct typing must retain append behavior");
        String focusOnly=MirrorTextCommand.script("","50 100",marker,false);
        check(focusOnly.contains(focus) && !focusOnly.contains(clear) && !focusOnly.contains(insert),
            "focus verification must not clear or insert");
        String focusedFill=MirrorTextCommand.script(value,null,marker,true);
        check(focusedFill.contains(clear+" && "+insert) && !focusedFill.contains("uiInput inputText"),
            "verified focused fill must not tap coordinates again");
        String focusedEmpty=MirrorTextCommand.script("",null,marker,true);
        check(focusedEmpty.contains(clear) && !focusedEmpty.contains(insert),"focused empty replacement must clear");
        MirrorInputQueue<JSONObject> fields=queue(4);
        fields.offer(command("replace_text","first-field"));
        fields.offer(command("replace_text","second-field"));
        check("first-field".equals(fields.take().getString("text")),"field replacement was merged or reordered");
        check("second-field".equals(fields.take().getString("text")),"second field replacement lost");
        fields.close();
    }

    public static void main(String[] args) throws Exception {
        merger=HarmonyMirrorBridge.class.getDeclaredMethod("mergeInput",JSONObject.class,JSONObject.class);
        merger.setAccessible(true);
        verifyReplacement();
        MirrorInputQueue<JSONObject> backlog=queue(256);
        List<JSONObject> received=Collections.synchronizedList(new ArrayList<>());
        CountDownLatch busy=new CountDownLatch(1), release=new CountDownLatch(1);
        Thread worker=new Thread(() -> {
            try {
                received.add(backlog.take()); busy.countDown(); release.await();
                JSONObject cmd;
                while ((cmd=backlog.take())!=null) {
                    if ("done".equals(cmd.getString("type"))) break;
                    received.add(cmd);
                }
            } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        });
        worker.setDaemon(true);
        long started=System.nanoTime();
        worker.start();
        check(backlog.offer(command("text","first")),"first input lost");
        check(busy.await(2,TimeUnit.SECONDS),"worker never started");
        StringBuilder expected=new StringBuilder();
        for (int i=0;i<1000;i++) {
            String text=i%2==0?"a":"\u4f60\ud83d\ude42";
            expected.append(text);
            check(backlog.offer(command("text",text)),"burst input lost");
        }
        check(backlog.offer(command("key","backspace")),"edit barrier lost");
        check(backlog.offer(command("text","after-edit")),"post-edit input lost");
        check(backlog.offer(command("done","")),"sentinel lost");
        release.countDown(); worker.join(2000);
        check(!worker.isAlive(),"worker failed to drain");
        check(received.size()==4,"continuous input did not coalesce");
        check(expected.toString().equals(received.get(1).getString("text")),"Unicode text changed");
        check("key".equals(received.get(2).getString("type")),"edit reordered");
        check("after-edit".equals(received.get(3).getString("text")),"post-edit reordered");
        backlog.close();

        MirrorInputQueue<JSONObject> bounded=queue(2);
        String limit="\ud83d\ude42".repeat(4096);
        check(bounded.offer(command("text",limit)),"maximum-size paste rejected");
        check(bounded.offer(command("text","\ud83d\ude42")),"second text lost");
        check(!bounded.offer(command("key","enter")),"capacity silently exceeded");
        check(limit.equals(bounded.take().getString("text")),"UTF-8 boundary changed");
        check("\ud83d\ude42".equals(bounded.take().getString("text")),"overflow text changed");
        bounded.close();
        check(!bounded.offer(command("text","late")),"closed session accepted input");
        check(bounded.take()==null,"closed waiter not released");

        MirrorInputQueue<JSONObject> gestures=queue(4);
        gestures.offer(command("touch_down","start"));
        for (int i=0;i<1000;i++) gestures.offer(command("touch_move",Integer.toString(i)));
        gestures.offer(command("touch_up","end"));
        check("touch_down".equals(gestures.take().getString("type")),"gesture down lost");
        check("999".equals(gestures.take().getString("text")),"latest move lost");
        check("touch_up".equals(gestures.take().getString("type")),"gesture up lost");
        gestures.close();
        System.out.println("{\"status\":\"passed\",\"deviceOperations\":false,\"burstEvents\":1000,"
            +"\"burstTextCommands\":1,\"unicodeAndEditOrder\":true,\"utf8Limit\":16384,\"elapsedMs\":"
            +((System.nanoTime()-started)/1000000)+"}");
    }
}
