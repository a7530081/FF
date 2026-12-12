"""E26-cutflags part A: per-(quest, scene) EventPlay flags for the SceneRun path, behind OF_QUEST_SCENE_FLAGS (default off).

  unset / 0 / anything else   off: for_interaction() returns None without opening the data file, so EventFlow._scene_begin passes
                              scene_flags=None and every EventPlay is byte-identical to before (OF_QUEST_CUTSCENE_FLAGS as before).
  1                           rows of class `cutscene` (the TC scene plays a cutscene)
  2                           also rows of class `other` with source ref-sapphire-3.3 (plain scenes where the 3.3 script uses
                              CONDITION_CUTSCENE; several are reward scenes: whether the reward window shows under HIDE_UI is OPEN)

Never applied: rows with `reachable` false, a null value, or a source other than ref-sapphire-3.3 / ref-majority-default
(ref-literal-or-composite, ref-conflict). A row that is applied WINS over OF_QUEST_CUTSCENE_FLAGS for that scene
(scene_flow.SceneRun._play: scene_flags.get(scene, default)).

EVERY VALUE IS INFERRED (local Sapphire 3.3 scripts; only the flag name -> bit conversion is measured on the TC 7.3 exe copy).
ENGINEERING CHECK ONLY: nothing here was accepted by the client. Table: data/original-client/quests/scene-flags.json
(tools/original-client/quests/build_scene_flags.py). The table acts only on the SceneRun path (OF_SCENES_NEW=1); scenes played by
intro_tour.py (OF_QUEST_INTRO=1) use that module's own flags.

No import-time side effects: the switch is read on every call and the file is read on first use while the switch is on.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SWITCH = 'OF_QUEST_SCENE_FLAGS'
TABLE_PATH = os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'scene-flags.json')
APPLIED_SOURCES = ('ref-sapphire-3.3', 'ref-majority-default')

_cache = {}      # path -> {(quest, scene): row}; data only, the switch itself is read on every call


def mode(env=None):
    """0 (off), 1 or 2. Any other text is off (never raises)."""
    v = (os.environ if env is None else env).get(SWITCH)
    return {'1': 1, '2': 2}.get((v or '').strip(), 0)


def _load(path=None):
    path = path or TABLE_PATH
    if path not in _cache:
        try:
            with open(path, encoding='utf-8') as f:
                doc = json.load(f)
            _cache[path] = {(int(r['quest']), int(r['scene'])): r for r in doc['rows']}
        except (OSError, ValueError, KeyError, TypeError):
            _cache[path] = {}
    return _cache[path]


def applies(row, m):
    """True when `row` is sent in switch mode `m`."""
    if m <= 0 or not row.get('reachable') or not isinstance(row.get('value'), int) or isinstance(row.get('value'), bool):
        return False
    if row.get('source') not in APPLIED_SOURCES:
        return False
    if row.get('class') == 'cutscene':
        return True
    return m >= 2 and row.get('class') == 'other' and row.get('source') == 'ref-sapphire-3.3'


def for_interaction(quest_id, interaction, path=None):
    """{scene: flags} for the scenes of `interaction` that have an applied row, or None (switch off, file missing / unreadable, no row)."""
    m = mode()
    if m == 0:
        return None
    try:
        table = _load(path)
        out = {}
        for sd in interaction.get('scenes', []):
            row = table.get((int(quest_id), int(sd['scene'])))
            if row is not None and applies(row, m):
                out[int(sd['scene'])] = int(row['value'])
        return out or None
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def describe():
    """One log line for the start of a session (only called while the switch is on)."""
    m = mode()
    table = _load()
    n = sum(1 for r in table.values() if applies(r, m))
    return ('sceneflags: %s=%d applies %d of %d table rows on the SceneRun path (values INFERRED from 3.3 reference scripts; a row wins over '
            'OF_QUEST_CUTSCENE_FLAGS); code only, never run live' % (SWITCH, m, n, len(table)))
