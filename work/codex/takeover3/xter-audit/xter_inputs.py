"""Locate local TC tables and validate the three immutable evidence exports."""
import gzip
import hashlib
import io
import json
import os

from pathlib import Path


# Pinned against file_manifest.json and checked row-for-row against the source
# database. Never recover missing observations from the candidate being audited.
DIGESTS = {
    'hunt_mark_catalog': '2dd590d2c6700a5f5e36b6333367439e834f58c46d09baf7f60ea4169483715d',
    'client_notorious_monster_groups_tw': 'd22086ef6f7c43efc7b9acad7ad56e363bf5915e51b913a438474362475010b7',
    'mappy_actor_observations': '15dec537fb59b70a1ccc71015e9648821e7c3f0539a5807306527c3f8d108400',
}


def tc_tables(repo):
    override = os.environ.get('FFXIV_TC_EXD')
    relative = Path('素材提取/named_tables/exd')
    if override:
        folder = Path(override)
    elif repo.parent.name.casefold() == 'final fantasy xiv tc' or (repo.parent / relative).is_dir():
        folder = repo.parent / relative
    else:
        folder = repo.parent / 'FINAL FANTASY XIV TC' / relative
    if not (folder / 'TerritoryType.exh').is_file():
        raise FileNotFoundError(f'FFXIV_TC_EXD: missing TerritoryType.exh in {folder}')
    return folder


def checked_rows(pack, name):
    path = pack / 'tables' / f'{name}.jsonl.gz'
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
        raise ValueError(f'World evidence SHA-256 mismatch: {path.name}')
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
        for line in stream:
            yield json.loads(line)


def weather_rows(sheets):
    """Read the eight (Weather, Rate) pairs by source column, as in check_shb."""
    sheet = sheets.read("WeatherRate", named=False)
    columns = {c['sourceColumn']: c for c in sheet.columns}
    if len(sheet.columns) != 16 or set(columns) != set(range(16)) or any(
            col['type'] != (6 if i % 2 == 0 else 3) for i, col in columns.items()):
        raise ValueError('WeatherRate: expected eight source pairs')
    names = {f'{"Rate" if i % 2 else "Weather"}{i // 2}': col['name'] for i, col in columns.items()}
    return {rid: {label: row[column] for label, column in names.items()} for rid, row in sheet.rows.items()}
