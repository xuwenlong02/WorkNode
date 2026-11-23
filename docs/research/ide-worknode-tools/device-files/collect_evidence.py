"""Fingerprint the inspected JAR, CFR and local decompilation; no IDE execution."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent
ARTIFACT = Path('D:/ProgramData/DevEco Studio/plugins/openharmony/lib/device-file-explorer-26.0.0.851.jar')
CFR = Path('E:/tools/rea-linux/downloads/cfr-0.152.jar')
JAVA = Path('D:/ProgramData/DevEco Studio/jbr/bin/java.exe')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    selected = ['META-INF/device-file-explorer.xml', 'messages/ExplorerMessageBundle_zh.properties']
    base = 'com/huawei/deveco/debugger/explorer/'
    selected += [base + name for name in ['ui/MouseOption.class', 'ui/ListenerBuilder.class',
        'ui/ListenerBuilder$LazyLoadTreeWillExpandListener.class', 'ui/FileNodeBuilder.class',
        'ui/FileRefreshOption.class', 'ui/SimpleFileOption.class', 'ui/FileDownloadOption.class',
        'ui/FileUploadOption.class', 'ui/history/HistoryFavoriteManager.class']]
    selected += [base + name for name in ['ui/VirtualFileNodeBuilder.class', 'ui/MediaToolFilesUtil.class',
        'hdcimpl/OhosDeviceEntry.class', 'hdcimpl/NewOhosDeviceEntry.class', 'hdcimpl/SandboxUtil.class']]
    with zipfile.ZipFile(ARTIFACT) as archive:
        members = {name: hashlib.sha256(archive.read(name)).hexdigest() for name in selected}
        member_count = len(archive.infolist())
        for name in selected[:2]:
            target = ROOT / 'resources' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))
    sources = sorted((ROOT / 'decompiled').rglob('*.java'))
    manifest = dict(artifact=dict(path=str(ARTIFACT), sha256=digest(ARTIFACT), bytes=ARTIFACT.stat().st_size,
                   archiveMembers=member_count, selectedMemberSha256=members),
        tools=dict(cfr=dict(path=str(CFR), version='0.152', sha256=digest(CFR)),
                   java=dict(path=str(JAVA), version=subprocess.run([str(JAVA), '-version'], capture_output=True, text=True).stderr.strip())),
        decompilation=dict(command=[str(JAVA), '-jar', str(CFR), str(ARTIFACT), '--outputdir', str(ROOT / 'decompiled'), '--silent', 'true'],
                           javaFiles=len(sources), sha256={str(p.relative_to(ROOT)).replace('\\', '/'): digest(p) for p in sources}),
        reaEvidence=dict(open='rea-open.json', inventory='rea-inventory-summary.json'),
        scope='Static shipped-artifact inventory and CFR output. DevEco UI was not executed; runtime behavior is not established by inventory alone.')
    hdclib = ARTIFACT.with_name('ohos-hdclib-26.0.0.851.jar')
    with zipfile.ZipFile(hdclib) as archive:
        members = ['com/huawei/deveco/hdclib/ohos/client/Client.class',
                   'com/huawei/deveco/hdclib/ohos/client/RemoteCommand.class']
        manifest['hdclib'] = dict(path=str(hdclib), sha256=digest(hdclib), bytes=hdclib.stat().st_size,
            selectedMemberSha256={name: hashlib.sha256(archive.read(name)).hexdigest() for name in members},
            decompiledSources={str(p.relative_to(ROOT)).replace('\\', '/'): digest(p) for p in sorted((ROOT / 'hdclib-decompiled').rglob('*.java'))},
            reaEvidence='rea-hdclib-open.json',
            cfrCommand=[str(JAVA), '-jar', str(CFR), str(hdclib), '--outputdir', str(ROOT / 'hdclib-decompiled'), '--silent', 'true'])
    (ROOT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(artifactSha256=manifest['artifact']['sha256'], members=member_count, decompiledJava=len(sources))))


if __name__ == '__main__':
    main()
