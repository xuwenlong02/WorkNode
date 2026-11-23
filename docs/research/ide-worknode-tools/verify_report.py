"""Verify portable evidence, source anchors and the read-only application baseline."""
from contextlib import ExitStack
import gzip
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]


def main():
    errors = []
    counts = dict(archives=0, artifacts=0, applicationFiles=0, sourceAnchors=0,
                  originalClasses=0, recoveredFiles=0, markdownLinks=0)

    def check(ok, label):
        if not ok:
            errors.append(label)

    def digest(path, expected):
        if not path.is_file():
            errors.append('missing: ' + str(path))
            return
        with path.open('rb') as stream:
            actual = hashlib.file_digest(stream, 'sha256').hexdigest()
        check(actual == expected, 'SHA-256 mismatch: ' + str(path))

    def read(path):
        return json.loads(path.read_text(encoding='utf-8'))

    manifests = list((ROOT / 'evidence').glob('*.identity.json'))
    for path in manifests:
        meta = read(path)
        archive = path.parent / meta['compressed']
        digest(archive, meta['compressedSha256'])
        check(archive.stat().st_size == meta['compressedBytes'], str(archive) + ': size')
        with gzip.open(archive, 'rb') as stream:
            actual = hashlib.file_digest(stream, 'sha256').hexdigest()
        check(actual == meta['sourceSha256'], str(archive) + ': decompressed SHA-256')
        counts['archives'] += 1
    path = ROOT / 'ai-assistants/evidence/rea-codegenie-frontend-bundle.json.gz.manifest.json'
    meta = read(path)
    archive = path.parent / meta['path']
    digest(archive, meta['compressed_sha256'])
    with gzip.open(archive, 'rb') as stream:
        actual = hashlib.file_digest(stream, 'sha256').hexdigest()
    check(actual == meta['uncompressed_sha256'], str(archive) + ': decompressed SHA-256')
    counts['archives'] += 1

    for artifact in read(ROOT / 'artifact-manifest.json')['artifacts']:
        digest(Path(artifact['path']), artifact['sha256'])
        counts['artifacts'] += 1
    for source in read(ROOT / 'worknode-baseline.json')['files']:
        digest(REPO / source['path'], source['sha256'])
        counts['applicationFiles'] += 1

    for folder in ('mirroring', 'profiler', 'ai-assistants'):
        base = ROOT / folder
        ledger = read(base / 'feature-evidence.json')
        for claim in ledger.get('features', ledger.get('claims', [])):
            for source in claim.get('sources', claim.get('references', [])):
                path = base / source.get('source', source.get('path'))
                lines = path.read_text(encoding='utf-8').splitlines()
                line = source['line']
                needle = source.get('anchor', source.get('needle', source.get('method', '')))
                check(0 < line <= len(lines), str(path) + ': invalid line ' + str(line))
                if 0 < line <= len(lines):
                    check(needle in lines[line - 1], f'{path}:{line}: anchor {needle!r}')
                counts['sourceAnchors'] += 1

    with ExitStack() as stack:
        zips = {}

        def class_digest(artifact, member, expected):
            key = str(Path(artifact).resolve())
            if key not in zips:
                zips[key] = stack.enter_context(zipfile.ZipFile(artifact))
            actual = hashlib.sha256(zips[key].read(member)).hexdigest()
            check(actual == expected, key + '!' + member + ': class SHA-256')
            counts['originalClasses'] += 1

        mirror = read(ROOT / 'mirroring/artifact-class-manifest.json')
        artifacts = {a['key']: a['path'] for a in mirror['artifacts'] if 'key' in a}
        for artifact in mirror['artifacts']:
            digest(Path(artifact['path']), artifact['sha256'])
        for item in mirror['classes']:
            class_digest(artifacts[item['artifact_key']], item['member'], item['sha256'])
        for item in mirror['saved_files']:
            digest(ROOT / 'mirroring' / item['path'], item['sha256'])
            counts['recoveredFiles'] += 1
        profiler = read(ROOT / 'profiler/selected-class-manifest.json')
        check(not profiler['unmatched'], 'profiler: unmatched recovered classes')
        for item in profiler['classes']:
            class_digest(item['artifact'], item['member'], item['class_sha256'])
            digest(ROOT / 'profiler' / item['output'], item['output_sha256'])
            counts['recoveredFiles'] += 1
        ai = read(ROOT / 'ai-assistants/analysis-manifest.json')
        artifacts = {a['group']: a['path'] for a in ai['artifacts']}
        for item in ai['sources']:
            digest(ROOT / 'ai-assistants' / item['path'], item['sha256'])
            counts['recoveredFiles'] += 1
            for bytecode in item['bytecode']:
                class_digest(artifacts[item['artifact_group']], bytecode['member'], bytecode['sha256'])
        for item in ai['javap']:
            digest(ROOT / 'ai-assistants' / item['path'], item['sha256'])
            counts['recoveredFiles'] += 1

    for path in [ROOT / 'README.md', *(ROOT / f / 'findings.md' for f in
                                     ('mirroring', 'profiler', 'ai-assistants'))]:
        for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
            if target.startswith(('http:', 'https:', '#')):
                continue
            target = unquote(target.strip('<>').split('#')[0])
            target = re.sub(r':\d+(?::\d+)?$', '', target)
            check((path.parent / target).exists(), str(path) + ': link ' + target)
            counts['markdownLinks'] += 1

    report = dict(status='passed' if not errors else 'failed', counts=counts, errors=errors,
                  scope='Static evidence integrity and report links; no device/runtime verification.')
    (ROOT / 'qa').mkdir(exist_ok=True)
    (ROOT / 'qa/verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(bool(errors))


if __name__ == '__main__':
    main()
