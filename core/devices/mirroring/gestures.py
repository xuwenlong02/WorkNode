"""Native gestures over the existing owned scrcpy / Hypium connections."""
import math
import re
import time


def android_gesture(send, paths, duration_ms, cancelled, check):
    """scrcpy keeps both pointer IDs down; always release, including on cancel."""
    active = {}
    try:
        check()
        for finger, path in enumerate(paths):
            active[finger] = path[0]
            send('touch_down', finger, path[0])
        started = time.monotonic()
        while True:
            if cancelled.is_set():
                raise RuntimeError('脚本已停止')
            check()
            fraction = min(1, (time.monotonic()-started)/(duration_ms/1000))
            for finger, (start, end) in enumerate(paths):
                point = [round(a+(b-a)*fraction) for a, b in zip(start, end)]
                active[finger] = point
                send('touch_move', finger, point)
            if fraction == 1:
                break
            cancelled.wait(min(1/60, duration_ms/1000))
    finally:
        for finger, point in reversed(tuple(active.items())):
            try:
                send('touch_up', finger, point)
            except (OSError, RuntimeError):
                pass


def harmony_gesture(rpc, paths, duration_ms, size):
    """UiTest's PointerMatrix injects simultaneous fingers, without a new agent.

    API contract: openharmony/testfwk_arkxtest uitest/core/frontend_api_defines.h
    (Apache-2.0). Driver#0 belongs to the connected mirror.
    """
    display = rpc.call('Driver.getDisplaySize', [], 'Driver#0')
    if not isinstance(display, dict) or any(type(display.get(k)) is not int or display[k] <= 1 for k in ('x', 'y')):
        raise RuntimeError('设备未返回有效屏幕尺寸')
    w, h = display['x'], display['y']
    if abs((w/h)/(size[0]/size[1])-1) > .03:
        raise RuntimeError('设备方向与投屏不一致，请等待新画面')
    paths = [[[round(x*(w-1)/max(1, size[0]-1)), round(y*(h-1)/max(1, size[1]-1))]
              for x, y in path] for path in paths]
    if len(paths) == 1:
        start, end = paths[0]
        if start == end:
            rpc.call('Driver.click', start, 'Driver#0')
        else:
            speed = max(200, min(15000, round(math.dist(start, end)*1000/duration_ms)))
            rpc.call('Driver.swipe', [*start, *end, speed], 'Driver#0')
        return
    refs = []
    try:
        count = 20
        matrix = rpc.call('PointerMatrix.create', [len(paths), count], '')
        if not isinstance(matrix, str) or not re.fullmatch(r'PointerMatrix#\d+', matrix):
            raise RuntimeError('当前设备不支持双指手势，请更新系统 UiTest')
        refs.append(matrix)
        for finger, (start, end) in enumerate(paths):
            for step in range(count):
                point = [round(a+(b-a)*step/(count-1)) for a, b in zip(start, end)]
                rpc.call('PointerMatrix.setPoint', [finger, step, dict(x=point[0], y=point[1])], matrix)
        speed = max(200, min(15000, round(max(math.dist(*path) for path in paths)*1000/duration_ms)))
        if rpc.call('Driver.injectMultiPointerAction', [matrix, speed], 'Driver#0') is not True:
            raise RuntimeError('设备拒绝了双指手势')
    finally:
        rpc.release(refs)
