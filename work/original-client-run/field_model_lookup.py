"""Numeric models for the reviewed HW trials and opt-in expansion fields.

No model registry writes or quest activation. The three 401 name assignments
are encounter inferences, not locally observed name-to-base relationships.
"""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path

import expansion_quests


_ROOT = Path(__file__).resolve().parents[2]
_DATA = _ROOT / 'data'
# An isolated release uses a checked junction back to this project's data.
# Preserve the no-redirection rule below for every source file.
if (_ROOT.parent.parts[-3:] == ('work', 'codex', 'cache')
        and _DATA.resolve() == _ROOT.parents[3] / 'data'):
    _DATA = _ROOT.parents[3] / 'data'
_FIELDS = _DATA / 'original-client/ambient-expansion.json'
_TABLE = _DATA / 'story/msq/enemy-bindings.json'
_XDEF = _DATA / 'original-client/quests/e28-xdef-hw-1'
_AMBIENT = _DATA / 'original-client/e27-xter-hw/spawns/397.json'
_APPEARANCE = _DATA / 'original-client/npcs/401.json'
_DIGEST = {
    _FIELDS: 'dc0420ebd6e711662a68442d9ab25ac7d9ed50db93bf078805ad6cabe25c0437',
    _TABLE: '8c21be16247bdfb32f9ecf6e29fe48213ac6ac055b17d6ff1197db53b882d423',
    _XDEF / '67120.json': 'c1e919dab5e5a80ab0da69feefb929a247aef014463e0e52447ac62e9e63f2f9',
    _XDEF / '67121.json': '32a8986cde0d43d1216aa1a5fc972bc3b7aac9760ad5f89b286c423dec1fd64c',
    _XDEF / '67128.json': 'b88dd3227f8b2a3d5e3d7bc95495039c6ff78e6a83f4a611204609ec47ef8bde',
    _AMBIENT: 'aadbbaaf43107031575e8accdda16f5db50edccfa4fe84e65a6f44cf557b9a22',
    _APPEARANCE: 'dba67afa89537f766a29acbf1d50b7b4cc310b5cdde820e5599eb837e9c66169',
}
# (territory, base, name) -> quest, required switch, ModelChara, type, NpcEquip.
# Reserving 67120 here does not register it with expansion_quests.
_ROWS = {
    (397, 4376, 3893): (67120, 'OF_HW_PATROL_397', 382, 3, None),
    (397, 4803, 3471): (67121, 'OF_HW_SUPPLY_397', 841, 3, None),
    # Candidate names inferred from the two encounter pairs. See model-lookup/README.md.
    (401, 4380, 3896): (67128, 'OF_HW_PATROL_401', 1101, 2, 934),
    (401, 4381, 3895): (67128, 'OF_HW_PATROL_401', 1101, 2, 935),
    (401, 4382, 3897): (67128, 'OF_HW_PATROL_401', 1101, 2, 936),
}


def _equipment(doc, model, equip):
    """Only complete local appearances with one unanimous ten-slot layout qualify."""
    if doc['territory'] != 401:
        raise ValueError('appearance territory mismatch')
    matches = set()
    for npc in doc['npcs']:
        a = npc.get('appearance') or {}
        if a.get('equipmentSource') != f'NpcEquip/{equip}':
            continue
        if (a['complete'] is not True or a['modelKind'] != 'demihuman' or a['modelCharaId'] != model
                or len(a['gear10']) != 10 or not any(a['gear10']) or not a['main']):
            raise ValueError('incomplete appearance')
        matches.add((a['main'], a['off'], tuple(a['gear10'])))
    (main, off, gear), = matches
    return dict(main=main, off=off, gear=list(gear))


class FieldModelLookup:
    """Keep verified local input snapshots private. Every lookup rechecks selection."""

    def __init__(self):
        self._cache = {}

    def _read(self, path):
        if path.is_symlink() or path.resolve(strict=True) != path or not path.is_file():
            raise ValueError('unexpected model source')
        info = path.stat()
        if not 0 < info.st_size <= 2_000_000:
            raise ValueError('unexpected model source size')
        stamp = info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns
        old = self._cache.get(path)
        if old is not None and old[0] == stamp:
            return old[1]
        raw = path.read_bytes().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest() != _DIGEST[path]:
            raise ValueError('unreviewed model source')
        doc = json.loads(raw)
        self._cache[path] = stamp, doc
        return doc

    def lookup(self, known, territory, base, name):
        """Return a fresh bridge model row, or {} for any existing or unsupported entry."""
        if (any(type(n) is not int for n in (territory, base, name))
                or not isinstance(known, dict) or base in known or str(base) in known):
            return {}
        row = _ROWS.get((territory, base, name))
        if row is None:
            if os.environ.get('OF_MSQ_BATCH') == '1':
                try:
                    import msq_runtime
                    if not msq_runtime.enabled():
                        return {}
                    # Resolve an exact zone/base/name match only. Keep private
                    # quest actors and the gated 397 supply group independent.
                    quest_model = msq_runtime.hunt_model(territory, base, name)
                    if quest_model:
                        return quest_model
                    fields = self._read(_FIELDS)
                    if [base, name] in fields['zones'].get(str(territory), ()):
                        return deepcopy(fields['models'].get(str(base), {}))
                    return {}
                except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError):
                    pass
            return {}
        qid, switch, model, kind, equip = row
        flags = (switch, 'OF_SCENES_NEW', 'OF_E27_EXPANSION_NPCS', 'OF_QUEST_VARS')
        if any(os.environ.get(flag) != '1' for flag in flags) or qid not in expansion_quests.ids():
            return {}
        try:
            definition = self._read(_XDEF / f'{qid}.json')
            step, = [s for s in definition['steps'] if s['seq'] == 2]
            kill, = [k for k in step['kills'] if k['bnpcBaseId'] == base]
            if definition['questId'] != qid or [n['bnpcNameId'] for n in kill['names']] != (
                    [] if equip else [name]):
                return {}
            enemies = self._read(_TABLE)['quests'][str(qid)]['enemies']
            bindings = [v for v in enemies.values() if v['bnpcBaseId'] == base]
            if not bindings:
                return {}
            for v in bindings:
                identity = v['identityEvidence']
                if (v['bNpcBaseId'] != base or identity['bnpcBaseRow'] != base
                        or identity['modelCharaId'] != model or identity['modelType'] != kind
                        or identity['scale'] != 1 or v['bnpcNameId'] is not None):
                    return {}
            placement = kill['placement']
            if qid == 67121:
                # Ambient clusters prove a local name/zone pair, never a layout instance.
                if (kill['listenerConditionValues'] != [name] or placement['levelRows']
                        or placement['territoryCandidates'] != [territory]
                        or bindings[0]['territory']['candidates'] != [territory]):
                    return {}
                group, = [g for g in self._read(_AMBIENT)['ambient']
                          if g['groupKey'] == f'{territory}.ambient.{name}.{base}']
                if (group['bnpcBase']['value'] != base or group['bnpcName']['id']['value'] != name
                        or len(group['points']) != 14 or any(p['level'] != 50 for p in group['points'])):
                    return {}
            else:
                same = sorted((v['layoutInstanceId'], v['territory']['id'], base) for v in bindings)
                if same != sorted((r['levelRow'], r['territoryId'], r['levelObject'])
                                  for r in placement['levelRows']) or any(t != territory for _, t, _ in same):
                    return {}
            result = dict(modelChara=model, modelType=kind, scale=identity['scale'])
            if equip is not None:
                result.update(_equipment(self._read(_APPEARANCE), model, equip))
            return result
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError):
            return {}
