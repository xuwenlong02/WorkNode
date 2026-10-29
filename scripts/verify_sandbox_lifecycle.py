"""Verify production sandbox access, allowing a selected debug app to start if needed."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.devices import get_device_service
from core.devices.files import DeviceFiles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--bundle', required=True)
    args = parser.parse_args()
    service = get_device_service()
    devices = [d for d in service.discover('harmony') if d.serial == args.serial and d.state == 'device']
    assert len(devices) == 1
    device = devices[0]
    plain = DeviceFiles(service)
    assert args.bundle in plain.debug_apps(device)
    processes = service.shell(device, ['ps', '-ef'])
    result = dict(bundle=args.bundle, serial=device.serial, debugAppListed=True,
                  runningBefore=any(args.bundle in line for line in processes.splitlines()),
                  forcedStopUsed=False, privateContentsRead=False, filesWritten=False)
    try:
        service.shell(device, ['pwd'], bundle=args.bundle)
        result['directProbeBefore'] = 'available'
    except RuntimeError as exc:
        result['directProbeBefore'] = str(exc)
    listing = DeviceFiles(service, args.bundle).list(device, '/data/storage/el2/base')
    assert not listing.get('navigation')
    result.update(status='passed', privateDirectoryCount=len(listing['entries']),
                  productionBackendUsed=True, automaticLaunchNeeded=result['directProbeBefore'] != 'available')
    output = ROOT / 'docs/validation/device-assistants/sandbox-lifecycle-verification.json'
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
