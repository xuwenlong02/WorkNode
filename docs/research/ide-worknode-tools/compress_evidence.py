"""Stream-compress an exported archive session and retain both content hashes."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import sys

root = Path(__file__).resolve().parent / 'evidence'
source = Path(sys.argv[1]).resolve()
if not source.is_relative_to(root.resolve()) or source.suffix != '.json':
    raise SystemExit('Expected this investigation\'s evidence JSON')
target = source.with_suffix('.json.gz')
with source.open('rb') as incoming, gzip.open(target, 'wb', compresslevel=6) as outgoing:
    shutil.copyfileobj(incoming, outgoing)
def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()
record = dict(source=source.name, sourceBytes=source.stat().st_size, sourceSha256=digest(source),
              compressed=target.name, compressedBytes=target.stat().st_size, compressedSha256=digest(target))
source.with_suffix('.identity.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
source.unlink()
print(json.dumps(record))
