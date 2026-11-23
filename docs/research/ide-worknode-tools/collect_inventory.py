"""Read-only installed-artifact identity and bounded JVM member inventories."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
INSTALLS = {'deveco': Path('D:/ProgramData/DevEco Studio'),
            'android': Path('D:/ProgramData/Android Studio')}
TARGETS = {
    'deveco-mirroring': ('deveco', 'plugins/screen-mirroring/lib/screen-mirroring-26.0.0.851.jar'),
    'deveco-hosscrcpy': ('deveco', 'plugins/screen-mirroring/lib/hosScrcpy-1.0.20-beta.jar'),
    'deveco-profiler': ('deveco', 'plugins/ohos-profiler/lib/ohos-profiler-26.0.0.851.jar'),
    'deveco-profiler-common': ('deveco', 'plugins/ohos-profiler/lib/instrumented-profiler-foundation-common-26.0.0.851.jar'),
    'deveco-codechat': ('deveco', 'plugins/codegenie-plugin/lib/CodeChat.jar'),
    'deveco-codegenie-infrastructure': ('deveco', 'plugins/codegenie-plugin/lib/codegenie-infrastructure-26.0.0.851.jar'),
    'android-main': ('android', 'plugins/android/lib/android.jar'),
    'android-profiler': ('android', 'plugins/android/lib/android-profilers.jar'),
    'android-transport': ('android', 'plugins/android/lib/transport_java_proto.jar'),
    'android-gemini': ('android', 'plugins/gemini/lib/aiplugin.jar'),
}


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    inventory = ROOT / 'inventory'
    inventory.mkdir(parents=True, exist_ok=True)
    installations = {}
    for name, home in INSTALLS.items():
        path = home / 'product-info.json'
        info = json.loads(path.read_text(encoding='utf-8'))
        installations[name] = {'home': home.as_posix(), 'productInfoSha256': sha256(path),
                               **{k: info.get(k) for k in ('name', 'version', 'versionSuffix', 'buildNumber', 'productCode')}}
    artifacts = []
    for key, (installation, relative) in TARGETS.items():
        path = INSTALLS[installation] / relative
        with zipfile.ZipFile(path) as archive:
            members = [dict(name=item.filename, bytes=item.file_size, crc32=f'{item.CRC:08x}')
                       for item in archive.infolist() if not item.is_dir()]
        (inventory / f'{key}-members.json').write_text(json.dumps(members, indent=2) + '\n', encoding='utf-8')
        artifacts.append(dict(id=key, installation=installation, path=path.as_posix(),
                              bytes=path.stat().st_size, sha256=sha256(path), members=len(members),
                              classes=sum(m['name'].endswith('.class') for m in members)))
    result = {'installations': installations, 'artifacts': artifacts,
              'scope': 'Installed binaries and packaged public resources only; no user credentials or running IDE state.'}
    (ROOT / 'artifact-manifest.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'installations': installations,
                      'artifacts': [{k: a[k] for k in ('id', 'bytes', 'members', 'classes')} for a in artifacts]}))


if __name__ == '__main__':
    main()
