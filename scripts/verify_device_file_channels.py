"""Verify debug-app and media access without credentials; only optional owned fixtures write."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.devices import get_device_service
from core.devices.files import DeviceFiles, DeviceFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--bundle', required=True)
    parser.add_argument('--roundtrip', action='store_true')
    args = parser.parse_args()
    service = get_device_service()
    devices = [d for d in service.discover('harmony') if d.serial == args.serial and d.state == 'device']
    assert len(devices) == 1, 'Select one connected Harmony device'
    device, plain = devices[0], DeviceFiles(service)
    apps = plain.debug_apps(device)
    assert args.bundle in apps, 'Selected application must be a debug application'
    sandbox = DeviceFiles(service, args.bundle)
    result = dict(status='passed', accountOrTokenUsed=False, debugApplications=len(apps), bundle=args.bundle,
                  retainedData='Counts and public paths only; no application file contents or personal media names', paths=[])
    cases = [(plain, '/data/app/el2'), (plain, '/data/app/el2/100/base'),
             (plain, '/storage/media/100'), (plain, '/storage/media/100/local/files'),
             (plain, '/storage/media/100/local/files/Docs'), (plain, '/storage/media/100/local/files/Photo'),
             (sandbox, '/data/storage/el2/base'), (sandbox, '/data/storage/el2'), (sandbox, '/')]
    for files, path in cases:
        listing = files.list(device, path)
        result['paths'].append(dict(scope='sandbox' if files.bundle else 'device', path=path,
            count=len(listing['entries']), navigation=listing.get('navigation', False), readOnly=listing.get('read_only', False)))
    if args.roundtrip:
        remote = '/data/storage/el2/base/worknode-files-verify-' + uuid.uuid4().hex
        sandbox.mkdir(device, '/data/storage/el2/base', remote.rsplit('/', 1)[-1])
        try:
            with tempfile.TemporaryDirectory(prefix='worknode-sandbox-files-') as temporary:
                local = Path(temporary)
                source = local / "中文 ; ' fixture.txt"
                expected = 'WorkNode 沙箱验证\n第二行\n'.encode('utf-8')
                source.write_bytes(expected)
                sandbox.mkdir(device, remote, 'nested')
                target = sandbox.upload(device, source, remote + '/nested')
                source.write_bytes(expected + b'overwrite fixture\n')
                try:
                    sandbox.upload(device, source, remote + '/nested')
                    raise AssertionError('Sandbox upload overwrote an existing file without confirmation')
                except FileExistsError:
                    pass
                probe = local / 'before-overwrite.txt'
                sandbox.download(device, target, probe)
                assert probe.read_bytes() == expected
                expected = source.read_bytes()
                sandbox.upload(device, source, remote + '/nested', overwrite=True)
                sandbox.new_file(device, remote, 'empty.txt')
                listing = sandbox.list(device, remote + '/nested')
                assert listing['entries'][0].name == source.name
                destination = local / 'downloaded.txt'
                sandbox.download(device, target, destination)
                assert destination.read_bytes() == expected
                sandbox.download_directory(device, remote, local / 'tree')
                assert (local / 'tree/nested' / source.name).read_bytes() == expected
                assert (local / 'tree/empty.txt').read_bytes() == b''
                result['sandboxRoundtrip'] = dict(status='passed', unicodeNames=True, nestedDirectories=True,
                    bytesEqual=True, newEmptyFile=True, directoryDownload=True, uploadConflictPreservesBytes=True,
                    explicitUploadOverwrite=True, ownedRemoteRoot=remote)
        finally:
            assert remote.startswith('/data/storage/el2/base/worknode-files-verify-')
            sandbox.delete(device, DeviceFile(remote.rsplit('/', 1)[-1], remote, 'directory', None, None))
        result['sandboxRoundtrip']['ownedRemoteRootRemoved'] = True
    output = ROOT / 'docs/validation/device-assistants/device-file-channels.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
