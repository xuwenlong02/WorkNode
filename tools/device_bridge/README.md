# WorkNode device mirroring bridge

`HarmonyMirrorBridge.java` is WorkNode host code. It loads `HosRemoteDevice` and
FFmpeg from the user's installed DevEco Studio; it does not launch IntelliJ or
copy the vendor JARs into this repository. A JBR/JDK with `javac` 21+ is needed.
The default is that DevEco installation's `jbr/bin/java`; an explicit Java tool
path overrides it.

Run the dependency check from the repository root:

```powershell
.venv/Scripts/python.exe -m core.devices.mirroring
```

This compiles into `%LOCALAPPDATA%/WorkNode/device-bridge/<source-and-install-hash>`
and loads the real FFmpeg H.264 JNI decoder and gRPC classes. It does not enumerate
devices, start an agent, or capture a screen. The cache is not an installed IDE
modification. The Python backend compiles automatically when a real session
starts and recompiles when source or installed dependencies change. The build
includes every `.java` file in this directory, including `MirrorInputQueue`;
the same source inventory determines the cache key and required class files.
A success marker with a missing companion class triggers a rebuild. Restart
WorkNode after changing its Python build code so the running process loads it.
A runtime copy of `hosScrcpy` is kept in that cache with its stale
`META-INF/services/io.grpc.*` descriptors removed. Those descriptors name
unshaded Netty classes, but DevEco ships the shaded gRPC backend. The runtime copy
retains all class/native/resource bytes and uses the actual providers from
`grpc-netty-shaded`; the installed JAR is never modified. The local probe builds
and closes an idle channel to catch transitive provider failures.

Python API:

```python
from core.devices import DeviceRef
from core.devices.mirroring import MirrorManager

manager = MirrorManager(on_event=handle_event)
session = manager.start(DeviceRef('harmony', selected_serial), workspace_path)
# handle_event executes in a worker: relay through a Qt signal.
# event: kind, session_id, device_key, state, message, frame
# frame: width, height, stride, rgb (RGB24 bytes, padded rows allowed)
session.send_input('touch_down', x=120, y=320)
session.send_input('touch_up', x=120, y=320)
session.send_input('key', key='home')
session.screenshot(destination_png)  # caller worker; actual most recent RGB frame
session.stop()                      # nonblocking; cleans only owned resources
manager.stop_owner(workspace_path)  # project close
manager.shutdown()                 # application close; nonblocking
```

Only send input after `state == 'streaming'`. Available Harmony input kinds:
`touch_down`, `touch_move`, `touch_up` with pixel `x,y`; `key` with supported
symbolic `key` (`home/back/power/volume_up/volume_down/enter/escape/backspace`) or
integer `key_code`; `rotate(horizontal=bool)`; `request_idr`; `text(text=...)`;
`select_all`. The virtual phone reads editable values with
`session.inspect_controls(include_text=True, include_static=True)` and commits
with `session.replace_control_text(control, text)` from a worker. Replacement
matches the device node identity and logical binding (never coordinates alone),
rejects changed values (and changed views for fields without runtime identity).
Android focuses without editing and confirms the sole focused editor in the
application window before clearing. Harmony uses `core/devices/hypium_text.py`
on an existing, owned UI forward: enumerate native component handles, compare
full accessibility IDs, call `Component.inputText`, and read back. It does not
require the accessibility focus flag. XComponent-backed fields reject automatic
center taps because Flutter can merge a whole card into an input's bounds.

The user can explicitly select **回填到手机当前输入框** and click the real
input in the mirrored screen before Enter. This sends `replace_focused_text`
without another tap or a focus-flag check. The bridge explicitly selects all,
deletes and inserts; empty replacement clears. UTF-8 crosses HDC as ASCII base64.
If Harmony readback remains empty, the transaction can commit a matching system
IME clipboard candidate. WindowManager must identify an INPUT_METHOD_FLOAT
(2105) window; the candidate must be unique, clickable, and contain the exact
text. No partial-label or app-window fallback is allowed. Keyboard layouts
without such a candidate may fail; drafts remain intact. This is an IME UI
fallback, not a custom IME service or Android UHID implementation.

Transactions are serialized per session and the paired live canvas is disabled
during replacement. Each path verifies readback; passwords are not imported.
Neither path starts a new Hypium driver/daemon or installs an input method.
The virtual phone reads only on an explicit manual refresh. Existing nonempty,
focused, dirty, composing or pending inputs retain their local values.
Input is validated and enqueued; no device shell
command executes in the Qt caller. Move events coalesce, with a bounded queue.

Harmony startup checks `ps -ef` twice in Python and immediately before starting
the vendor API in Java. An existing `uitest start-daemon` session blocks startup:
WorkNode does not stop DevEco or Hypium to take over. Each WorkNode session uses a
unique extension filename and records its forwards/PIDs. Graceful stop uses the
vendor stop routine, then checks recorded PID commands before stopping the base
daemon WorkNode started. Forced process cleanup removes exact recorded mappings,
never all HDC forwards. Startup and connection timeouts release the device lease.

stdout protocol, version 1:

```text
magic "WBMR" (4 bytes) | kind uint8 | payload length uint32 big-endian | payload
kind 1: UTF-8 JSON state / owned-resource record
kind 2: width u32be | height u32be | stride u32be | RGB24 bytes
kind 3: UTF-8 JSON {"message": "..."} fatal error
kind 4: request-scoped layout response or text-replacement acknowledgement/error
```

Vendor stdout is redirected to stderr before class initialization. Python checks
magic, kinds, lengths, dimensions, stride and RGB length before emitting a frame.
Its UI subscriber keeps only the latest frame; old frames are not queued for
later playback. The bridge preserves stderr for actionable startup failures.

The default frame rate is 15 FPS. `max_size` limits the longest decoded RGB edge
on both platforms (1080 by default). Harmony does this through `swscale` before
IPC and maps displayed touch coordinates back to the original video dimensions
inside the Java bridge. The local probe tests portrait/landscape geometry, edge
coordinates and the no-upscaling case. This avoids sending original 1260×2720
RGB frames (10.28 MB each) through the UI pipe.

Stopping still drains in-flight video packets without presenting them. Otherwise
a full pipe could deadlock the JVM's RGB writer and prevent graceful cleanup.
The startup barrier and periodic ownership snapshots also coordinate a stop
request arriving before the vendor startup routine returns.

Android uses the real **scrcpy external window**, explicitly reported as
`mode/state == 'external_window'`. This is not an embedded or screenshot-polled
preview. scrcpy owns the low-latency video/control session; WorkNode launches it
with the selected serial, the same ADB path as device discovery, bounded FPS/size,
and no audio. Home/back keys can additionally use the WorkNode input queue.
Screenshots use ADB `exec-out screencap -p`. Stopping posts WM_CLOSE only to windows
belonging to the spawned scrcpy PID, then terminates that PID if required; it does
not kill the global ADB server.

The implementation environment uses official scrcpy **5.0.1**, downloaded from
<https://github.com/Genymobile/scrcpy/releases/tag/v5.0.1> into
`E:/tools/worknode-scrcpy/scrcpy-win64-v5.0.1`. The archive SHA-256 matches the
official GitHub asset digest:
`b12a2c4ee8be317422451fc7dcf8ee20a71b5ea7ef9ad73ddd825a25316227a5`.
`--version` and `--help` were executed without an Android device. Runtime paths
are in the existing local WorkNode `device-tools.json` tool configuration. Other
computers can choose their installed scrcpy path in the device manager.

Real Harmony validation on the connected ALN-AL00: actual first frame decoded at
1260×2720 before the size limit was added; first frame after 8.8 seconds, graceful
stop in 1.45 seconds, zero remaining leases and zero uitest daemons. No screen
pixels were displayed to the agent or saved, and no app/input operation was
performed. Two real startup blockers were reproduced and fixed: `ps -ef` output
filling a Windows pipe when waiting before reading, and the stale gRPC provider
descriptors described above. Android has local executable/version/help and fake
transport coverage; no Android hardware was available for a first-frame test.

Regression check (fake devices/processes):

```powershell
.venv/Scripts/python.exe -m unittest tests.test_device_mirroring -v
```
