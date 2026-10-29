"""Upload one generated PNG through production photo ingestion, then remove that asset."""
import argparse
import binascii
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import traceback
import uuid
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.devices import get_device_service
from core.devices.files import DeviceFiles
from core.devices.media_import import PHOTO_IMPORT_ROOT


def fixture_png(red, green, blue):
    def chunk(kind, data):
        return struct.pack('!I', len(data)) + kind + data + struct.pack('!I', binascii.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('!2I5B', 1, 1, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes((0, red, green, blue, 255)))) + chunk(b'IEND', b''))


def owned_uris(service, device, name):
    try:
        output = service.shell(device, ['mediatool', 'query', name, '-u'])
    except RuntimeError as exc:
        if str(exc).startswith('设备端命令失败（') and str(exc).endswith('：find 0 result'):
            return []
        raise
    lines = output.splitlines()
    if lines == ['find 0 result']:
        return []
    assert len(lines) >= 3 and lines[0] == f'find {len(lines) - 2} result' and lines[1] == 'uri'
    uris = [line.strip('"') for line in lines[2:]]
    assert all(uri.startswith('file://media/Photo/') and uri.endswith('/' + name) for uri in uris)
    return uris


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    args = parser.parse_args()
    service = get_device_service()
    devices = [d for d in service.discover('harmony') if d.serial == args.serial and d.state == 'device']
    assert len(devices) == 1
    device, files = devices[0], DeviceFiles(service)
    name = 'worknode-import-verify-' + uuid.uuid4().hex + '.png'
    result = dict(status='failed', name=name, serial=device.serial, ownedAssetRemoved=False,
                  fixture='Generated 1x1 PNG, no personal media read', uploadRoot=PHOTO_IMPORT_ROOT)
    try:
        with tempfile.TemporaryDirectory(prefix='worknode-import-verify-') as temporary:
            source = Path(temporary) / name
            expected = fixture_png(30, 90, 180)
            source.write_bytes(expected)
            assigned = files.upload(device, source, PHOTO_IMPORT_ROOT)
            assert assigned.startswith(PHOTO_IMPORT_ROOT + '/')
            result['assignedPath'] = assigned
            destination = Path(temporary) / 'downloaded.png'
            files.download(device, assigned, destination)
            assert destination.read_bytes() == expected, 'Initial FUSE readback differs'
            asset = service.shell(device, ['mediatool', 'query', name, '-p']).splitlines()[-1]
            assert asset.startswith(('/storage/cloud/100/files/Photo/', '/storage/media/100/local/files/Photo/'))
            logical = '/storage/media/100/local/files/Photo/' + asset.split('/Photo/', 1)[1]
            files.download(device, logical, Path(temporary) / 'media-service.png')
            assert (Path(temporary) / 'media-service.png').read_bytes() == expected, 'Media service readback differs'
            source.write_bytes(fixture_png(180, 90, 30))
            try:
                files.upload(device, source, PHOTO_IMPORT_ROOT)
                raise AssertionError('Existing asset was overwritten without confirmation')
            except FileExistsError:
                pass
            files.download(device, assigned, destination)
            assert destination.read_bytes() == expected, 'Refused overwrite changed old bytes'
            files.upload(device, source, PHOTO_IMPORT_ROOT, overwrite=True)
            files.download(device, assigned, destination)
            assert destination.read_bytes() == source.read_bytes(), 'Explicit overwrite readback differs'
            result.update(status='passed', bytesEqual=True, bytes=len(expected), fuseAliasReadable=True,
                          mediaLibraryConfirmed=True, mediaServiceDownloadBytesEqual=True,
                          sameNameProtected=True, explicitOverwriteBytesEqual=True)
    except Exception as exc:
        result['error'] = type(exc).__name__ + ': ' + str(exc)
        result['traceback'] = traceback.format_exc()
    finally:
        try:
            # Only URIs containing this exact generated UUID filename may be removed.
            assert re.fullmatch(r'worknode-import-verify-[0-9a-f]{32}\.png', name)
            for uri in owned_uris(service, device, name):
                service.shell(device, ['mediatool', 'delete', uri], timeout=30)
            result['ownedAssetRemoved'] = not owned_uris(service, device, name)
            assert result['ownedAssetRemoved']
        except Exception as exc:
            result.update(status='failed', cleanupError=str(exc))
        output = ROOT / 'docs/validation/device-assistants/media-import-verification.json'
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result, ensure_ascii=False))
    if result['status'] != 'passed':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
