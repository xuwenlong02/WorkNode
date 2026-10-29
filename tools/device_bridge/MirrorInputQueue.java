/* Ordered, bounded input mailbox. Adjacent commands may coalesce while the
 * transport is busy; edits and gestures remain ordering barriers. No device API.
 */
import java.util.ArrayDeque;
import java.util.function.BinaryOperator;

final class MirrorInputQueue<T> {
    private final ArrayDeque<T> commands = new ArrayDeque<>();
    private final int capacity;
    private final BinaryOperator<T> merge;
    private boolean closed;

    MirrorInputQueue(int capacity, BinaryOperator<T> merge) {
        this.capacity = capacity;
        this.merge = merge;
    }

    synchronized boolean offer(T command) {
        if (closed) return false;
        if (!commands.isEmpty()) {
            T combined = merge.apply(commands.peekLast(), command);
            if (combined != null) {
                commands.removeLast();
                commands.addLast(combined);
                notifyAll();
                return true;
            }
        }
        if (commands.size() >= capacity) return false;
        commands.addLast(command);
        notifyAll();
        return true;
    }

    synchronized T take() throws InterruptedException {
        while (commands.isEmpty() && !closed) wait();
        return closed ? null : commands.removeFirst();
    }

    synchronized void close() {
        closed = true;
        commands.clear();
        notifyAll();
    }
}
