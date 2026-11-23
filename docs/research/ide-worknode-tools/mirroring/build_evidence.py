"""Read-only reproducible hashes and source anchors for this static investigation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import zipfile

HERE = Path(__file__).resolve().parent
DEVECO = Path("D:/ProgramData/DevEco Studio")
ANDROID = Path("D:/ProgramData/Android Studio")
ARTIFACTS = {
    "deveco-ui": DEVECO / "plugins/screen-mirroring/lib/screen-mirroring-26.0.0.851.jar",
    "hosScrcpy": DEVECO / "plugins/screen-mirroring/lib/hosScrcpy-1.0.20-beta.jar",
    "android-studio": ANDROID / "plugins/android/lib/android.jar",
    "android-base-common": ANDROID / "plugins/android/lib/android-base-common.jar",
}
REA = {
    "deveco-ui": "ev_b2ebea374d1cd1f6374e657294211948ebf4b4dae644a946e29c6ee0b899650e",
    "hosScrcpy": "ev_0c2c2872701296198c07f1a1ecf9823121c61867f6d116370bd7e72ed7885f33",
    "android-studio": "ev_d3281edde7f82b9d25f9b09b8ccd435b5e1db04bab517d9185d080690b9e2128",
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_record(path: Path) -> dict:
    data = path.read_bytes()
    return {"path": str(path), "size": len(data), "sha256": digest(data)}


def elf_record(data: bytes) -> dict:
    if not data.startswith(b"\x7fELF"):
        return {}
    order = "<" if data[5] == 1 else ">"
    return {"format": "ELF", "bits": 64 if data[4] == 2 else 32,
            "endian": "little" if data[5] == 1 else "big",
            "e_machine": struct.unpack_from(order + "H", data, 18)[0]}


def source(area: str, name: str, needle: str) -> dict:
    path = HERE / "decompiled" / area / name
    lines = path.read_text(encoding="utf-8").splitlines()
    matches = [i + 1 for i, line in enumerate(lines) if needle in line]
    if not matches:
        raise ValueError(f"Missing anchor: {path} {needle}")
    return {"source": path.relative_to(HERE).as_posix(), "line": matches[0],
            "anchor": needle, "evidence_type": "CFR 0.152 decompilation of shipped JVM bytecode",
            "artifact_key": area, "rea_parent_inventory_id": REA.get(area)}


def main() -> None:
    manifest = {"scope": "static-host-bytecode; no device execution", "artifacts": [],
                "classes": [], "device_members": [], "saved_files": []}
    for area, artifact in ARTIFACTS.items():
        manifest["artifacts"].append({"key": area, **file_record(artifact),
                                       "rea_parent_inventory_id": REA.get(area)})
        java = list((HERE / "decompiled" / area).rglob("*.java"))
        prefixes = {p.relative_to(HERE / "decompiled" / area).with_suffix("").as_posix()
                    for p in java}
        with zipfile.ZipFile(artifact) as archive:
            for member in archive.namelist():
                base = member[:-6] if member.endswith(".class") else None
                if base is not None and (base in prefixes or base.split("$", 1)[0] in prefixes):
                    data = archive.read(member)
                    manifest["classes"].append({"artifact_key": area, "member": member,
                                               "size": len(data), "sha256": digest(data)})
                if area == "hosScrcpy" and member.endswith(".so"):
                    data = archive.read(member)
                    manifest["device_members"].append({"artifact_key": area, "member": member,
                        "size": len(data), "sha256": digest(data), **elf_record(data)})
    agent_dir = ANDROID / "plugins/android/resources/screen-sharing-agent"
    for path in sorted(agent_dir.rglob("*")):
        if path.is_file():
            manifest["artifacts"].append({"key": "android-device-agent", **file_record(path),
                                           **elf_record(path.read_bytes())})
            if path.suffix == ".jar":
                with zipfile.ZipFile(path) as archive:
                    for member in archive.namelist():
                        data = archive.read(member)
                        manifest["device_members"].append({"artifact_key": "android-device-agent",
                            "member": member, "size": len(data), "sha256": digest(data),
                            "decompilation_status": "not_decompiled; REA APK route rejects JAR/ZIP"})
    for path in [DEVECO / "product-info.json", ANDROID / "product-info.json",
                 Path("E:/tools/rea-linux/downloads/cfr-0.152.jar")]:
        manifest["artifacts"].append(file_record(path))
    for directory in (HERE / "decompiled", HERE / "resources", HERE / "evidence", HERE / "recovered"):
        for path in sorted(directory.rglob("*")):
            if path.is_file():
                rec = file_record(path)
                rec["path"] = path.relative_to(HERE).as_posix()
                manifest["saved_files"].append(rec)

    d = "com/huawei/deveco/screenmirroring/"
    h = "com/huawei/hosscrcpy/"
    a = "com/android/tools/idea/streaming/"
    ledger = {
      "status_vocabulary": ["observed", "inferred", "unknown"],
      "observation_scope": "shipped bytecode/resources, never device runtime",
      "features": [
        {"id": "harmony.discovery", "status": "observed",
         "claim": "Every-second HDC connector discovery; UI filters emulator/wearable/non-Harmony devices",
         "sources": [source("deveco-ui", d + "service/device/DeviceMonitor.java", "private static void startDeviceListener"),
                     source("deveco-ui", d + "service/device/DeviceMonitor.java", "private void updateDeviceComboBox")]},
        {"id": "harmony.video_start", "status": "observed",
         "claim": "HDC push/version-resource selection, uitest extension daemon, TCP or localabstract fport, plaintext gRPC H264 stream",
         "sources": [source("hosScrcpy", h + "api/HosRemoteDevice.java", "public void startCaptureScreen"),
                     source("hosScrcpy", h + "api/HosRemoteDevice.java", "private void a(ScreenCapCallback"),
                     source("hosScrcpy", h + "api/HosRemoteDevice.java", "private void a(boolean bl)"),
                     source("deveco-ui", d + "common/util/DecodeUtil.java", "public void decLoop")]},
        {"id": "harmony.video_schema", "status": "observed",
         "claim": "Descriptor provides onStart/onEnd/onRequestIDRFrame and payload map bytes; reconstructed proto saved",
         "sources": [source("hosScrcpy", h + "protocol/Scrcpy.java", "String[] stringArray = new String[]"),
                     source("hosScrcpy", h + "protocol/ScrcpyServiceGrpc.java", "fullMethodName=\"ScrcpyService/onStart\"")]},
        {"id": "harmony.control", "status": "observed",
         "claim": "Separate uitest JSON gestures/rotation sockets and uinput keyboard; framed capture/layout messages have head+4+4+payload+tail",
         "sources": [source("hosScrcpy", h + "api/b.java", "private void m()"),
                     source("hosScrcpy", h + "api/b.java", "private void d(String string, int n2, int n3)"),
                     source("hosScrcpy", h + "api/b.java", "private String d(String string)"),
                     source("deveco-ui", d + "controller/DeviceController.java", "public void keyPressed")]},
        {"id": "harmony.cleanup", "status": "observed",
         "claim": "Stops matching daemon, removes forwarding and closes uitest sockets; other sessions can conflict",
         "sources": [source("hosScrcpy", h + "api/HosRemoteDevice.java", "public void stopCaptureScreen(boolean"),
                     source("hosScrcpy", h + "api/b.java", "public final void c()"),
                     source("deveco-ui", d + "service/video/VideoStreamConnectService.java", "private boolean isRunning")]},
        {"id": "android.discovery", "status": "observed",
         "claim": "DeviceProvisioner connected-state flow, API>=26/Wear>=30/ABI and emulator conditions",
         "sources": [source("android-studio", a + "core/StreamingToolWindowManagerKt.java", "private static final Object isMirrorable")]},
        {"id": "android.agent_start", "status": "observed",
         "claim": "Push DEX JAR + ABI-native library; bind loopback random port, ADB reverse abstract socket, app_process Main with flags",
         "sources": [source("android-studio", a + "device/DeviceClient.java", "private final Object pushAgent"),
                     source("android-studio", a + "device/DeviceClient.java", "private final void startAgent(Connection")],
         "bytecode_evidence": "evidence/Android-startAgentAndConnect.javap.txt",
         "limitation": "CFR failed to structure startAgentAndConnect; startup ordering/forwarding backed by javap"},
        {"id": "android.channels_video", "status": "observed",
         "claim": "One-byte V/A/C channel markers; video codec header20 bytes then LE packet header44 bytes; packet<=16MiB",
         "sources": [source("android-studio", a + "device/DeviceClient.java", "if (var13_19 == 86)"),
                     source("android-studio", a + "device/VideoDecoder.java", "header = ByteBuffer.allocate(20)"),
                     source("android-studio", a + "device/VideoDecoder.java", "public final VideoPacketHeader deserialize")]},
        {"id": "android.control", "status": "observed",
         "claim": "Type+fields Base128 varints, no ZigZag; String encoded as UTF16 unit count+1 and varint chars; floatsLE",
         "sources": [source("android-studio", a + "device/ControlMessage.java", "public void serialize"),
                     source("android-studio", a + "device/MotionEventMessage.java", "public void serialize"),
                     source("android-base-common", "com/android/utils/Base128OutputStream.java", "public final void writeString")]},
        {"id": "android.clipboard", "status": "observed",
         "claim": "Start/stop synchronization, max length and duplicate filtering, UTF8 byte payload, notification listener",
         "sources": [source("android-studio", a + "device/DeviceClipboardSynchronizer.java", "public void setDeviceClipboard"),
                     source("android-studio", a + "device/StartClipboardSyncMessage.java", "public void serialize")]},
        {"id": "android.cleanup", "status": "observed",
         "claim": "Reverse mapping close removes only mapping, DisposableCloser closes channels, shell agent job cancellation observed in host code",
         "sources": [source("android-studio", a + "device/DeviceClient.java", "reverseKillForward"),
                     source("android-studio", a + "device/DeviceController.java", "public void dispose()")]},
        {"id": "worknode.integration", "status": "inferred",
         "claim": "Native Qt Dock + global per-device session leases + platform backends + shared bounded decoder are feasible architecture",
         "source_repository_anchors": ["ui/main_window.py:_create_dock", "ui/project_workspace.py:ProjectWorkspace",
             "ui/components/developer_console.py:DeveloperConsole", "core/execution/tasks.py:TaskRun",
             "core/ai_module/mcp/hypium_tool/devices.py:list_devices", "core/ai_module/mcp/hypium_tool/server.py"],
         "implementation_status": "proposal_only"},
        {"id": "device.native_internals", "status": "unknown",
         "claim": "Exact device-side capture/encoder JNI implementations and system API dependencies not decompiled",
         "boundary": "Android DEX JAR and platform-native .so members identified/hashed only"},
        {"id": "runtime.compatibility", "status": "unknown",
         "claim": "Real-device frames, input, Chinese IME, reconnect, simultaneous Hypium ownership, performance and cleanup not tested",
         "boundary": "No devices operated in this investigation"},
        {"id": "harmony.clipboard", "status": "unknown",
         "claim": "No equivalent clipboard synchronization found in selected UI/HosRemoteDevice API sources",
         "boundary": "Bounded text/method search in decompiled/deveco-ui and hosScrcpy/api; not entire product"}
      ],
      "external_primary_references": [
        {"url": "https://github.com/Genymobile/scrcpy/blob/master/doc/develop.md",
         "role": "Alternative backend design only; not evidence of installed Studio protocol", "accessed": "2026-10-17"},
        {"url": "https://github.com/Genymobile/scrcpy/blob/master/LICENSE", "role": "Alternative upstream project license", "accessed": "2026-10-17"},
        {"url": "https://android.googlesource.com/platform/tools/adt/idea/+/refs/heads/mirror-goog-studio-main/streaming/screen-sharing-agent/app/src/main/",
         "role": "Available upstream source location; branch not asserted identical to installed binary", "accessed": "2026-10-17"}
      ]
    }
    for name, value in [("artifact-class-manifest.json", manifest), ("feature-evidence.json", ledger)]:
        (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"artifacts": len(manifest["artifacts"]), "original_classes": len(manifest["classes"]),
                      "device_members": len(manifest["device_members"]), "saved_files": len(manifest["saved_files"]),
                      "features": len(ledger["features"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
