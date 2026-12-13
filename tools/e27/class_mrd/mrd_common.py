"""E27 lane class-MRD: shared helpers (read-only data access). No writes, no network, no game or server.

Labels used in every output: MEASURED (file / sheet row), INFERRED, OPEN.
"""
import json
import math
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parents[2]          # tools/e27/class_mrd -> repo root
DEFAULT_DEFS = DEFAULT_ROOT / 'data' / 'original-client' / 'quests' / 'e27-class-MRD'
SHEET_ROOT = Path(os.environ.get('E27_TC_EXD') or (Path(os.environ.get('E27_TC') or DEFAULT_ROOT.parent / 'FINAL FANTASY XIV TC') / '素材提取/named_tables/exd'))
QUESTS = (65849, 65850, 65851, 65852, 65853, 65854, 65855)   # MRD class quests Lv5-30 (65846-65848 are Lv1)
LEVEL_TYPE_EOBJ, LEVEL_TYPE_BNPC, LEVEL_TYPE_MAPRANGE = 45, 9, 51   # Level sheet Column9 as read in data/original-client/quests/class-MRD-WAR.json


def jload(p):
    return json.loads(Path(p).read_text('utf-8'))


def served_capabilities(root):
    """Front-served quest capabilities, parsed from the literal in event_flow.py (never imported: that module has side effects)."""
    src = (Path(root) / 'work' / 'original-client-run' / 'event_flow.py').read_text('utf-8')
    m = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', src, re.M)
    if not m:
        raise RuntimeError('SUPPORTED_CAPABILITIES literal not found in event_flow.py')
    front = set(re.findall(r"'([^']+)'", m.group(1)))
    source = (Path(root) / 'src/Reimagined.Runs/ClientQuests.cs').read_text('utf-8')
    rules = re.search(r'FrontServedCapabilities\s*=[^{]*\{([^}]*)\}', source)
    if not front or not rules or front != set(re.findall(r'"([^"]+)"', rules.group(1))):
        raise ValueError('Front and rules capability lists missing or different')
    return sorted(front)


class Data:
    """Lazy loaders for the repo datasets this lane reads."""

    def __init__(self, root=DEFAULT_ROOT):
        self.root = Path(root)
        self.q = self.root / 'data' / 'original-client' / 'quests'
        self._c = {}

    def get(self, key, path):
        if key not in self._c:
            self._c[key] = jload(path)
        return self._c[key]

    @property
    def cls(self):
        return self.get('cls', self.q / 'class-MRD-WAR.json')

    def quest(self, qid):
        return next(x for x in self.cls['quests'] if x['questId'] == qid)

    @property
    def defs25(self):
        return self.get('d25', self.q / 'definitions-e25d.json')

    def def25(self, qid):
        return next(x for x in self.defs25['quests'] if x['questId'] == qid)

    @property
    def spawn_groups(self):
        return self.get('sg', self.q / 'spawn-groups-e25d.json')

    @property
    def ranges(self):
        return self.get('rt', self.q / 'range-triggers.json')

    def npcs(self, terr):
        return self.get(f'npcs{terr}', self.root / 'data' / 'original-client' / 'npcs' / f'{terr}.json')

    def spawns(self, terr):
        return self.get(f'sp{terr}', self.root / 'data' / 'original-client' / 'spawns' / f'{terr}.json')

    def scenes(self, qid):
        return self.get(f'sc{qid}', self.q / 'scenes' / f'{qid}.json')

    @property
    def kill25(self):
        return self.get('k25', self.q / 'kill-bindings-e25d.json')


def listener_rows(kill, seq):
    """Level rows (ConditionType 3) of a kill record that spawn at this step; all of them when none is tagged with this seq."""
    rr = [r for r in kill['rawListenerRows'] if r['conditionType'] == 3]
    mine = [r for r in rr if r['actorSpawnSeq'] == seq]
    return sorted({r['conditionValue'] for r in (mine or rr)})


def dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def eobj_placements(data, eobj_id, terr=None):
    """Client-layout instances of an EObj base id (data/original-client/npcs/<terr>.json eobjs, MEASURED client-layout)."""
    out = []
    terrs = [terr] if terr else (128, 134, 135, 138)
    for t in terrs:
        try:
            d = data.npcs(t)
        except FileNotFoundError:
            continue
        for e in d.get('eobjs', []):
            if e['eobjBaseId'] == eobj_id:
                out.append({'territoryId': t, 'instanceId': e['instanceId'], 'layer': e['layer'], 'position': e['position'], 'name': e['name']})
    return out


def sheets(root=DEFAULT_ROOT):
    """(read_sheet, available). The TC sheet reader is the repo's own tools/job_audit/local_excel.py (read-only)."""
    import sys
    sys.dont_write_bytecode = True
    ja = str(Path(root) / 'tools' / 'job_audit')
    if ja not in sys.path:
        sys.path.insert(0, ja)
    try:
        from local_excel import read_sheet
    except Exception:
        return None, False
    return read_sheet, SHEET_ROOT.exists()
