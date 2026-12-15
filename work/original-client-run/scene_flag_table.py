"""E26-cutflags part A: per-(quest, scene) EventPlay flags for the SceneRun path, behind OF_QUEST_SCENE_FLAGS (default off).

  unset / 0 / anything else   off: for_interaction() returns None without opening the data file, so EventFlow._scene_begin passes
                              scene_flags=None and every EventPlay is byte-identical to before (OF_QUEST_CUTSCENE_FLAGS as before).
  1                           rows of class `cutscene` (the TC scene plays a cutscene)
  2                           also rows of class `other` with source ref-sapphire-3.3 (plain scenes where the 3.3 script uses
                              CONDITION_CUTSCENE; several are reward scenes: whether the reward window shows under HIDE_UI is OPEN)
  4                           Mode 3 plus missing cutscene flags on the actual interaction (opt-in, inferred).
  3                           E27 talk stage (the safer subset): the mode-1 rows (class `other` rows are NOT applied: several are
                              reward scenes) plus the talk rule: every scene without an applied row whose role is offer / talk /
                              accepted and that is no cutscene, no fade, no empty handler, no reward window, no item hand-over (NpcTrade)
                              and no quest-battle prompt gets OF_QUEST_TALK_FLAGS (default 0x800 HIDE_UI; 0x2000 HIDE_HOTBAR is the
                              only other accepted value; anything else = 0x800 with a note). Shops, aetheryte menus, SwitchTalk and the
                              flat DefaultTalk / accept / report routes of event_flow.py are not SceneRun scenes and are never touched.
                              intro_tour.py asks talk_flag_intro() for its offer / talk scenes (never for scenes of lastFadeIsFadeOut,
                              which keep OF_QUEST_INTRO_FADE_FLAGS). Modes 0 / 1 / 2 are byte-identical to before.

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
TALK_SWITCH = 'OF_QUEST_TALK_FLAGS'      # value of the mode-3 talk rule (read per call; only HIDE_UI or HIDE_HOTBAR)
HIDE_UI, HIDE_HOTBAR = 0x800, 0x2000     # exe flag bits (scene-flags.json flagBits, MEASURED on the TC 7.3 exe copy)
TALK_DEFAULT = HIDE_UI
TALK_VALUES = (HIDE_UI, HIDE_HOTBAR)
TALK_ROLES = ('offer', 'talk', 'accepted')
TALK_EXCLUDE = ('isCutscene', 'hasFade', 'fadeOutWithoutFadeIn', 'empty', 'reward', 'handsOverItems', 'startsQuestBattle', 'promptEvidence')
INTRO_TALK_ROLES = ('offer', 'talk')     # intro_tour roles; its 'accept' / 'trade' / 'after' / 'cancel' / 'aetheryte' scenes are excluded
SCENES_DIR = os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'scenes')

_cache = {}      # path -> {(quest, scene): row}; data only, the switch itself is read on every call


def mode(env=None):
    """0 (off), 1 through 4. Any other text is off (never raises)."""
    v = (os.environ if env is None else env).get(SWITCH)
    return {'1': 1, '2': 2, '3': 3, '4': 4}.get((v or '').strip(), 0)


def talk_value(env=None):
    """(flags, note) of the mode-3 talk rule: OF_QUEST_TALK_FLAGS as int (0x800 / 0x2000), otherwise 0x800 and a note."""
    v = ((os.environ if env is None else env).get(TALK_SWITCH) or '').strip()
    if not v:
        return TALK_DEFAULT, None
    try:
        n = int(v, 0)
    except ValueError:
        n = None
    if n in TALK_VALUES:
        return n, None
    return TALK_DEFAULT, '%s=%r is not 0x800 or 0x2000: %#x used' % (TALK_SWITCH, v, TALK_DEFAULT)


def talk_scene(sd):
    """True when scene dict `sd` (a scenes/*.json scene) is an ordinary dialogue scene of the mode-3 talk rule."""
    if not isinstance(sd, dict) or sd.get('role') not in TALK_ROLES:
        return False
    return not any(sd.get(k) for k in TALK_EXCLUDE)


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


DEFAULT_SWITCH = 'OF_QUEST_CUTSCENE_DEFAULT'


def cutscene_default():
    raw = os.environ.get(DEFAULT_SWITCH, '').strip()
    try:
        n = int(raw or '0xc02', 0)
    except ValueError:
        n = None
    if n in (0, 0xc01, 0xc02, 0x2c02):
        return n, ''
    return 0xc02, ' (invalid %s, using 0xc02)' % DEFAULT_SWITCH


def applies(row, m, playing=False):
    """True when `row` is sent in switch mode `m`."""
    reachable = row.get('reachable') or (m == 4 and (playing or row.get('reachableVia')))
    if m <= 0 or not reachable or not isinstance(row.get('value'), int) or isinstance(row.get('value'), bool):
        return False
    if row.get('source') not in APPLIED_SOURCES:
        return False
    if row.get('class') == 'cutscene':
        return True
    return m == 2 and row.get('class') == 'other' and row.get('source') == 'ref-sapphire-3.3'


def for_interaction(quest_id, interaction, path=None, notes=None):
    """{scene: flags} for the scenes of `interaction` that have an applied row, or None (switch off, file missing / unreadable, no row)."""
    m = mode()
    if m == 0:
        return None
    try:
        table = _load(path)
        out = {}
        for sd in interaction.get('scenes', []):
            row = table.get((int(quest_id), int(sd['scene'])))
            if m == 4 and any(sd.get(k) for k in ('empty', 'reward', 'handsOverItems', 'startsQuestBattle', 'promptEvidence', 'fadeOutWithoutFadeIn')):
                continue
            if row is not None and applies(row, m, playing=True):
                out[int(sd['scene'])] = int(row['value'])
            elif m == 4 and sd.get('isCutscene') is True:
                value, note = cutscene_default()
                out[int(sd['scene'])] = value
                if notes is not None:
                    notes.append('sceneflags: quest %d scene %d runtime cutscene default %#x (%s)%s' % (
                        int(quest_id), int(sd['scene']), value, 'no table row' if row is None else 'unapplied row', note))
            elif m >= 3 and talk_scene(sd):
                out[int(sd['scene'])] = talk_value()[0]
        return out or None
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


_scene_docs = {}  # quest id -> {scene: scene dict} of scenes/<quest>.json (read only for mode-3 intro scenes)


def _scene_doc(quest_id):
    if quest_id not in _scene_docs:
        try:
            with open(os.path.join(SCENES_DIR, '%d.json' % quest_id), encoding='utf-8') as f:
                doc = json.load(f)
            _scene_docs[quest_id] = {int(sd['scene']): sd for it in doc['interactions'] for sd in it['scenes']}
        except (OSError, ValueError, KeyError, TypeError):
            _scene_docs[quest_id] = {}
    return _scene_docs[quest_id]


def talk_flag_intro(quest_id, scene, role, fade_scenes=()):
    """Mode-3 talk flags for an intro_tour scene, or None (mode is below 3, the intro role is not offer / talk, the scene is in
    lastFadeIsFadeOut (OF_QUEST_INTRO_FADE_FLAGS owns those), the TC scene doc lacks the scene, or the doc scene fails talk_scene())."""
    if mode() < 3 or role not in INTRO_TALK_ROLES:
        return None
    try:
        if int(scene) in [int(x) for x in fade_scenes]:
            return None
        sd = _scene_doc(int(quest_id)).get(int(scene))
    except (TypeError, ValueError):
        return None
    return talk_value()[0] if talk_scene(sd) else None


def describe():
    """One log line for the start of a session (only called while the switch is on)."""
    m = mode()
    table = _load()
    n = sum(1 for r in table.values() if applies(r, m))
    line = ('sceneflags: %s=%d applies %d of %d table rows on the SceneRun path (values INFERRED from 3.3 reference scripts; a row wins over '
            'OF_QUEST_CUTSCENE_FLAGS); check HUD and return in client' % (SWITCH, m, n, len(table)))
    if m == 4:
        line += '; runtime cutscene default %#x%s' % cutscene_default()
    if m >= 3:
        v, note = talk_value()
        line += ('; talk rule %s=%#x on roles %s without cutscene/fade/empty/reward/hand-over/battle prompt (INFERRED from the 3.3 '
                 'reference; reward windows, NpcTrade, prompts and shops excluded)%s' % (TALK_SWITCH, v, '/'.join(TALK_ROLES),
                                                                                        '; ' + note if note else ''))
    return line
