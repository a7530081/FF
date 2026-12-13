"""Shared readers for the e27 class-ACN lane (read-only on every project file)."""
import json
import os
import re
from pathlib import Path

# data root: this repo; E27_ACN_ROOT only lets the lane be tried from a scratch copy of the tool folder
ROOT = Path(os.environ.get('E27_ACN_ROOT') or Path(__file__).resolve().parents[2])
QUESTS = 'data/original-client/quests'
CLASS_FILE = QUESTS + '/class-ACN-SMN-SCH.json'
# ACN (巴術士) class quests Lv5-30 (class-ACN-SMN-SCH.json `order`, phase class); the Lv10 pair 65992/65993 are start-class / join variants
CHAIN = (65991, 65992, 65993, 66639, 65994, 65995, 65996, 65997)
TABLES = Path(os.environ.get('E27_TC') or ROOT.parent / 'FINAL FANTASY XIV TC') / '素材提取/named_tables/exd'
# step types that need a capability the front does not serve (the data gives wait-at-location quests `eobj-interact`)
UNSERVED_STEP = {'interact-eobj': 'eobj-interact', 'wait-at-location': 'eobj-interact', 'quest-battle': 'quest-battle',
                 'investigate': 'eobj-interact', 'use-emote': 'emote'}
# served, but only behind a switch (event_flow.py:374 comment): reported, never a blocker by itself
SWITCHED = {'hand-over': 'OF_QUEST_ALLOW_HANDOVER=1'}


def jload(root, rel):
    with open(Path(root) / rel, encoding='utf-8') as f:
        return json.load(f)


def served_capabilities(root):
    """(front set, rules set) parsed from the two source lines; the checker requires them equal."""
    ef = (Path(root) / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
    m = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', ef, re.M)
    front = set(re.findall(r"'([^']+)'", m.group(1))) if m else set()
    cs = (Path(root) / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=[^{]*\{([^}]*)\}', cs)
    rules = set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
    return front, rules


def sheets(root=ROOT, use_sheet=True):
    """{'BNpcName','ENpcResident','EObjName','Emote'} -> {id: text}, or None when the install tables are not readable."""
    if not use_sheet or not TABLES.is_dir():
        return None
    import sys
    sys.path.insert(0, str(Path(root) / 'tools' / 'job_audit'))
    from local_excel import read_sheet
    out = {}
    for n in ('BNpcName', 'ENpcResident', 'EObjName', 'Emote'):
        out[n] = {k: v.get('Column0') for k, v in read_sheet(TABLES, n, source_columns={0}).rows.items()}
    return out


def spawn_summary(root, territory, name_id):
    """Ambient spawn groups of BNpcName `name_id` in data/original-client/spawns/<territory>.json (tier legacy_layout_candidate)."""
    p = Path(root) / 'data/original-client/spawns' / ('%d.json' % territory)
    if not p.is_file():
        return {'territory': territory, 'file': False, 'groups': 0, 'points': 0, 'levels': None}
    doc = json.loads(p.read_text(encoding='utf-8'))
    groups = [g for g in doc.get('ambient', []) if (g.get('bnpcName', {}).get('id', {}) or {}).get('value') == name_id]
    lv = [x for g in groups for x in (g.get('levelRange', {}).get('value') or [])]
    return {'territory': territory, 'file': True, 'groups': len(groups), 'points': sum(g.get('count', 0) for g in groups),
            'levels': [min(lv), max(lv)] if lv else None, 'tier': sorted({g['bnpcName']['id'].get('tier') for g in groups})}


def eobj_placements(root, base_ids):
    """{base id: [(territory file, instanceId)]} over every data/original-client/npcs/<t>.json `eobjs` list."""
    want = set(base_ids)
    found = {b: [] for b in want}
    for p in sorted((Path(root) / 'data/original-client/npcs').glob('*.json')):
        doc = json.loads(p.read_text(encoding='utf-8'))
        for o in doc.get('eobjs', []):
            if o.get('eobjBaseId') in want:
                found[o['eobjBaseId']].append((p.stem, o.get('instanceId')))
    return found


def npc_placement(root, territory, base_id):
    p = Path(root) / 'data/original-client/npcs' / ('%d.json' % territory)
    if not p.is_file():
        return None
    for n in json.loads(p.read_text(encoding='utf-8')).get('npcs', []):
        if n.get('enpcBaseId') == base_id:
            return n
    return None


def playable_ids(root):
    return {q['questId'] for q in jload(root, QUESTS + '/playable.json')['quests']}
