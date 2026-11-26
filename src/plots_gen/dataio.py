"""Read packaged study inputs and record the exact evidence used by a run."""
from pathlib import Path
import csv
import hashlib
import io
import json
import numpy as np

DATA = Path(__file__).resolve().parent / 'data'


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    rows = list(rows)
    if not rows:
        raise ValueError(f'No rows to write: {path}')
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


class StudyData:
    def __init__(self, root=DATA, phytmo_results=None):
        self.root = Path(root).resolve()
        self.phytmo_results = Path(phytmo_results).resolve() if phytmo_results else None
        self.used = {}
        self._tables = {}
        self._manifest = json.loads((self.root / 'source_manifest.json').read_text())
        self._hashes = {Path(r['packaged']).name: r['sha256'] for r in self._manifest['sources']
                        if '/recordings/' not in r['packaged']}

    def track(self, path, expected=None):
        path = Path(path)
        value = sha256(path)
        if expected is not None and value != expected:
            raise ValueError(f'Input checksum mismatch: {path}')
        self.used[str(path)] = value
        return path

    def path(self, name):
        return self.track(self.root / name, self._hashes.get(name))

    def read_table(self, name):
        if name not in self._tables:
            if self.phytmo_results and name.startswith('phytmo_participant_'):
                path = self.track(self.phytmo_results / name)
            else:
                path = self.path(name)
            self._tables[name] = read_csv(path)
        return self._tables[name]

    def coordinates(self, source):
        rows = self.read_table('coordinate_sources.csv')
        record = next((r for r in rows if r['source'] == source), None)
        if record is None:
            raise ValueError(f'Unknown coordinate source: {source}')
        path = self.track(self.root / record['packaged'], record['sha256'])
        raw = path.read_bytes()
        lines = list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))
        header = next(i for i,r in enumerate(lines) if r and r[0] == 'X')
        a = np.array([[float(x) for x in r[:4]] for r in lines[header+1:] if r])
        if a.ndim != 2 or a.shape[1] != 4 or not np.isfinite(a).all():
            raise ValueError(f'Invalid recorded coordinates: {path}')
        return a, raw
