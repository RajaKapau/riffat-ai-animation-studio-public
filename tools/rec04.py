"""Offline intake. Never run archive contents. Pass binary chunks in original order."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import tempfile
import wave
import zipfile

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / 'revisions/bentham'
CAT = ROOT / 'knowledge/registries/catalog'
STORE = ROOT / 'output/storage'
NAMES = {'r53': 'R53-Scene.zip', 'r4': 'R4.zip', 'model': 'direct.7z',
         'motion': '动作.vmd', 'bars': 'Bars.zip'}


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checksums(data):
    records = {}
    for line in data.splitlines():
        sha, path = line.split(maxsplit=1)
        key = path.removeprefix('*').removeprefix('./')
        check(key not in records, 'duplicate manifest entry')
        records[key] = sha
    return records


def expected(kind):
    base = json.loads((B / 'r5/baseline.json').read_text())
    if kind == 'model':
        return base['model_archive']['sha256']
    if kind == 'bars':
        return base['bars_archive']['sha256']
    if kind == 'motion':
        return checksums((B / 'r5/evidence/inputs.sha256').read_text())[NAMES[kind]]
    rows = json.loads((CAT / 'deliveries.json').read_text())
    sha, = {r[3] for r in rows if r[1] == NAMES[kind]}
    if kind == 'r53':
        check(sha == json.loads((B / 'r53/evidence/delivery.json').read_text())['Scene']['sha256'],
              'R53 delivery mismatch')
    return sha


def files(z):
    result = {}
    for entry in z.infolist():
        name = entry.filename.rstrip('/')
        check(name and not name.startswith('/') and '\\' not in name and
              not set(name.split('/')) & {'', '.', '..'}, 'unsafe path')
        if not entry.is_dir():
            check(name not in result, 'duplicate member')
            result[name] = z.read(entry)  # reads through CRC
    return result


def verify_zip(kind, data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members = files(z)
    if kind == 'bars':
        with zipfile.ZipFile(io.BytesIO(members['Barras colores.zip'])) as nested:
            more = files(nested)
        check(members.keys().isdisjoint(more), 'nested duplicate')
        members.update(more)
        sums = checksums((B / 'r5/evidence/inputs.sha256').read_text())
        sums = {k: v for k, v in sums.items() if not k.startswith('Bentham_MMD/') and k != NAMES['motion']}
    else:
        sums = checksums(members['SHA256SUMS'].decode())
        check(set(sums) == set(members) - {'SHA256SUMS'}, 'incomplete manifest')
        if kind == 'r4':
            check(sums == checksums((B / 'r5/evidence/SHA256SUMS').read_text()), 'R4 manifest')
        else:
            prefix = 'physics53/final-Scene/'
            recorded = {r[1][len(prefix):]: r[3] for r in json.loads((CAT / 'physics53.json').read_text())
                        if r[1].startswith(prefix)}
            check(len(sums) == 75 and digest(members['SHA256SUMS']) == recorded['SHA256SUMS'] and all(recorded.get(k) == v for k, v in sums.items()), 'R53 history')
    check(set(sums) == set(members) - {'SHA256SUMS'}, 'unexpected members')
    for name, sha in sums.items():
        check(digest(members[name]) == sha, name)
    with wave.open(io.BytesIO(members['waw 2.wav'])) as wav:
        check((wav.getframerate(), wav.getnchannels(), wav.getnframes()) == (48000, 2, 919488), 'audio')
    return members, len(sums)


def intake(kind, parts, store=STORE):
    name = NAMES[kind]
    check(store.resolve() == store, 'redirected storage')
    base = store / ('recovery' if kind in ('r4', 'r53') else 'sources')
    check(base.resolve() == base, 'redirected base')
    base.mkdir(parents=True, exist_ok=True)
    target = base / kind
    check(not target.is_symlink(), 'redirected destination')
    sizes = [p.stat().st_size for p in parts]
    check(0 < sum(sizes) < 150_000_000, 'unexpected input size')
    check(shutil.disk_usage(base).free >= 4_000_000_000, 'disk preflight')
    data = b''.join(p.read_bytes() for p in parts)
    sha = expected(kind)
    check(digest(data) == sha, 'historical SHA-256 mismatch or parts out of order')
    records = {name: data}
    report = dict(kind=kind, bytes=len(data), sha256=sha)
    if name.endswith('.zip'):
        members, count = verify_zip(kind, data)
        records.update({'extracted/' + n: v for n, v in members.items()})
        report.update(crc=True, checked=count, wav_sha256=digest(members['waw 2.wav']))
        if 'Scene.blend' in members:
            report['scene_sha256'] = digest(members['Scene.blend'])
    if kind == 'motion':
        check(data.startswith(b'Vocaloid Motion Data'), 'VMD header')
        offset = 50
        for label, stride in [('bone', 111), ('face', 23)]:
            count, = struct.unpack_from('<I', data, offset)
            offset += 4
            frames = [struct.unpack_from('<I', data, offset + i * stride + 15)[0] for i in range(count)]
            offset += count * stride
            check((min(frames), max(frames)) == (0, 574), label)
            report[label] = dict(keys=count, first=min(frames), last=max(frames))
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            folder = Path(tmp) / 'new'
            for key, value in records.items():
                dest = folder / key
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open('xb') as out:
                    out.write(value)
            folder.rename(target)
    for key, value in records.items():
        file = target / key
        check(file.resolve() == file and file.read_bytes() == value, 'stored copy ' + key)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=NAMES)
    parser.add_argument('parts', type=Path, nargs='+')
    args = parser.parse_args()
    print(json.dumps(intake(args.kind, args.parts), indent=2))
