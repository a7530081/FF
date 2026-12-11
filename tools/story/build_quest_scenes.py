"""Quest scene scripts -> structured scenes (WP02).

Reads (read-only): D:/Download/nj4h96/index/assets.sqlite (game_script/*.luab -> raw/luac), tables/Quest.json
(per-quest script defines), tables/quest/<nnn>/<NativeId>.json (TC text sheets), ENpcResident, EObjName,
Cutscene, QuestSystemDefine, LogMessage. Decodes with tools/story/luab_decode.py (static, never executes).

Writes (under the project):
  data/story/scenes/<questId>.json          main-scenario quests (data/story/msq/quests ids)
  data/story/scenes/system/<name>.json      opening / warp / transport / system / story scripts
  data/story/scenes/vocabulary.json         method vocabulary with counts and readings
  data/story/scenes/index.json              manifest + coverage
  evidence/story/quest-scenes-build.json

Usage: python tools/story/build_quest_scenes.py [--only 66130,66104] [--first N] [--no-system]
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import luab_decode as L  # noqa: E402

PROJECT = Path(__file__).resolve().parents[2]
PACK = Path("D:/Download/nj4h96")
OUT = PROJECT / "data/story/scenes"
MSQ = PROJECT / "data/story/msq"

# ---------------------------------------------------------------------------------------------
# Vocabulary: method -> (kind, reading, basis). basis V = argument meaning proven by a data join
# in this tool (text key row, cutscene row, define value); I = inferred from the method/argument names and
# call position only (no client engine source exists locally).
# ---------------------------------------------------------------------------------------------
VOCAB = {
    # dialogue
    "Talk": ("talk", "NPC line (receiver speaks); args: listener, quest, text key, last-page flag, nil x3, SPEAK_* style", "V"),
    "SystemTalk": ("system_talk", "system narration line; args: text key, last-page flag", "V"),
    "ShortTalk": ("short_talk", "balloon line over a character; args: actor, text key, TALK_SHAPE_*, timeline, SHORTTALK_TIME_*", "V"),
    "ScenarioMessage": ("popup_message", "scenario pop message; arg: text key", "V"),
    "CloseTalk": ("talk_close", "close the dialogue window", "I"),
    "YesNo": ("yes_no", "yes/no prompt; args: text key, optional answer arguments; result is the choice", "V"),
    "Menu": ("menu", "multiple-choice menu; args: question key, answer keys; result is the index", "V"),
    "YesNoQuestBattle": ("yes_no_battle", "quest-battle entry prompt (QUESTBATTLEn define, flag)", "V"),
    "EventPicture": ("event_picture", "show/hide an event picture; arg: bool", "I"),
    "LoadEventPicture": ("event_picture", "load an event picture (EVENT_PICTRUE_* define, SE)", "I"),
    "WaitForLoadEventPicture": ("wait", "wait for the event picture load", "I"),
    "EventPictureOffset": ("event_picture", "offset of the event picture", "I"),
    "ScreenImage": ("screen_image", "full-screen notice image (SCREENIMAGE_* define)", "I"),
    "HowTo": ("howto", "open a tutorial/how-to window (HOWTO_*/HOW_TO_* define, join with Quest unlockParams)", "V"),
    "CloseHowTo": ("howto", "close the how-to window", "I"),
    "LogMessage": ("log_message", "chat-log message; args: LOG_MSG_* define (some in QuestSystemDefine), slot; no LogMessage text join done", "I"),
    "LogMessageContentOpen": ("log_message", "log message for an unlocked content (INSTANCEDUNGEONn)", "I"),
    "QuestEventTutorial": ("tutorial", "scripted tutorial hint (ET_* define)", "I"),
    # turning and gaze
    "LookAt": ("turn", "face a target (args: actor) or an angle/time pair; no args = release", "I"),
    "TurnTo": ("turn", "turn to face an actor; args: actor, wait flag", "I"),
    "Direction": ("turn", "set facing to an actor or a rotation value", "I"),
    "WaitForTurn": ("wait", "wait until the turn finishes", "I"),
    "WaitForLookAt": ("wait", "wait until look-at finishes", "I"),
    "NoLookAtTurnToObject": ("turn", "turn to an object without head tracking", "I"),
    "TurnToLayout": ("turn", "turn to a layout marker (LOC_*)", "I"),
    "EyeLookAt": ("gaze", "eye tracking toward an actor", "I"),
    "EyeLookAtYawPitch": ("gaze", "eye tracking by yaw/pitch", "I"),
    "LookAtTwoHead": ("gaze", "head tracking toward an actor (HEAD_NO_*, LOOKAT_*)", "I"),
    "LookAtCamera": ("gaze", "look at the camera", "I"),
    "FollowLookAt": ("gaze", "FOLLOW_LOOKAT_* switch", "I"),
    # timing
    "Wait": ("wait", "pause the scene; one numeric argument (unit not proven; values 10/30/60/120 read as 1/3 s ... in frames of 30 Hz)", "I"),
    "WaitForFade": ("wait", "wait until the fade ends", "I"),
    "WaitForMove": ("wait", "wait until the walk/move ends", "I"),
    "WaitForPathMove": ("wait", "wait for a path move of a result actor", "I"),
    "WaitForActionTimeline": ("wait", "wait for an action timeline to end", "I"),
    "WaitForTransparency": ("wait", "wait for the transparency fade", "I"),
    "WaitForPan": ("wait", "wait for camera pan", "I"),
    "WaitForZoom": ("wait", "wait for camera zoom", "I"),
    "WaitForDolly": ("wait", "wait for camera dolly", "I"),
    "WaitForOrbit": ("wait", "wait for camera orbit", "I"),
    "WaitForWhiteFade": ("wait", "wait for the white fade", "I"),
    "WaitForSharedGroupTimeline": ("wait", "wait for a layout shared-group timeline (SG_*)", "I"),
    "SyncWorkOperation": ("sync", "synchronise pending work operations", "I"),
    # animation
    "PlayActionTimeline": ("animation", "play an action timeline (ACTION_TIMELINE_* define) on the receiver", "I"),
    "CancelActionTimeline": ("animation", "stop one action timeline", "I"),
    "CancelActionTimelineAll": ("animation", "stop all action timelines", "I"),
    "Idle": ("animation", "set the idle timeline", "I"),
    "FootStep": ("animation", "FOOTSTEP_ON/OFF switch", "I"),
    # position and movement
    "Position": ("position", "place the receiver relative to an actor (ARRANGE_TYPE_*, distance) or to a marker", "I"),
    "LoadMovePosition": ("position", "load a movement position (LOC_POS_*)", "I"),
    "Move": ("move", "move to a LOC_* marker (MOVE_WALK/RUN, speed)", "I"),
    "CancelMove": ("move", "cancel a move", "I"),
    "WalkIn": ("walk_in", "NPC walks into the scene; args: angle, distance, MOVE_*", "I"),
    "WalkOut": ("walk_out", "NPC walks out of the scene; args: angle, distance, MOVE_*", "I"),
    "PathWalkIn": ("walk_in", "path-following walk in (angle, distance, MOVE_*, GROUND_CALC_*)", "I"),
    "PathWalkOut": ("walk_out", "path-following walk out", "I"),
    "PathCurveWalkOut": ("walk_out", "curved path walk out", "I"),
    "Visible": ("visibility", "show/hide the receiver (VISIBLE_SHOW / VISIBLE_HIDE)", "I"),
    "Transparency": ("visibility", "fade the receiver in/out (TRANS_TYPE_*, time)", "I"),
    "InvisibleStandCharacter": ("visibility", "hide a stand-in character (INVIS_ACTORn)", "I"),
    "InvisibleStandObject": ("visibility", "hide a stand-in object", "I"),
    "Dismount": ("move", "dismount the player", "I"),
    # spawn and binding
    "CreateCharacter": ("spawn", "create a scene-only character (LOC_ACTOR_*), result is the actor handle used later as receiver", "I"),
    "CreateObject": ("spawn", "create a scene-only object (LOC_EOBJ_*, LOC_POS_*)", "I"),
    "BindCharacter": ("bind", "bind a scene actor slot (BIND_ACTOR_n)", "I"),
    "BindObject": ("bind", "bind a layout object (LEVEL_EOBJ_*)", "I"),
    "EquipQuestModel": ("equip", "dress with a quest equip model (LOC_EQUIPn)", "I"),
    "Equip": ("equip", "equip an item slot (EQUIP_TYPE_*, WEAPON_SLOT_*)", "I"),
    "CleanupLCutActors": ("spawn", "remove scene-only cut actors", "I"),
    "PrepareMovableEvent": ("sync", "prepare a movable event actor", "I"),
    # camera
    "PlayCamera": ("camera", "run a numbered camera preset (id, target)", "I"),
    "PlayTwoShotCamera": ("camera", "two-shot camera (TWOSHOT_TYPE_*, actor A, actor B, flag)", "I"),
    "PlayTargetRelationCamera": ("camera", "camera relative to a target; 8 numeric parameters", "I"),
    "PlayWorldPositionCamera": ("camera", "camera at world coordinates (eye xyz, target xyz, parameter)", "I"),
    "Zoom": ("camera", "camera zoom", "I"),
    "SidePan": ("camera", "horizontal pan", "I"),
    "UpdownPan": ("camera", "vertical pan", "I"),
    "SideDolly": ("camera", "side dolly", "I"),
    "UpdownDolly": ("camera", "vertical dolly", "I"),
    "Orbit": ("camera", "orbit around the target", "I"),
    "Gyro": ("camera", "camera roll", "I"),
    "AutoShake": ("camera", "automatic camera shake on/off", "I"),
    "StopScreenShake": ("camera", "stop screen shake", "I"),
    # fades and audio
    "FadeIn": ("fade", "fade the screen in (FADE_*)", "I"),
    "FadeOut": ("fade", "fade the screen out (FADE_*, FADE_LAYER_*)", "I"),
    "WhiteFadeIn": ("fade", "white fade in", "I"),
    "WhiteFadeOut": ("fade", "white fade out", "I"),
    "PlayBGM": ("bgm", "start event BGM (BGM_MUSIC_* define)", "I"),
    "PlayBGMWithVolume": ("bgm", "start event BGM with volume type (BGMVOLUME_TYPE_*)", "I"),
    "ChangeBGMVolume": ("bgm", "change BGM volume (0..1, optional time)", "I"),
    "ContinueEventBGM": ("bgm", "keep the event BGM after the scene", "I"),
    "ContinueEventBGMUntilWarp": ("bgm", "keep the event BGM until the next warp", "I"),
    "StopEventBGM": ("bgm", "stop event BGM", "I"),
    "PlaySE": ("sound", "play a sound effect (SE_* define)", "I"),
    "PlayVfx": ("vfx", "play a layout VFX (LOC_VFX_*)", "I"),
    "PlaySharedGroupTimeline": ("vfx", "play a layout shared-group timeline", "I"),
    "PlaySharedGroupTimelineSkippable": ("vfx", "skippable shared-group timeline", "I"),
    "PlayQuestGimmickReaction": ("gimmick", "run the quest gimmick reaction of the current sequence", "I"),
    # cutscene
    "BeginCutScene": ("cutscene_begin", "begin a cutscene block", "I"),
    "PlayCutScene": ("cutscene", "play a CUTB cutscene; arg: CUT_* define joined to the Cutscene sheet row", "V"),
    "EndCutScene": ("cutscene_end", "end the cutscene block", "I"),
    # skip control
    "EnableSceneSkip": ("skip_control", "allow skipping the scene", "I"),
    "DisableSceneSkip": ("skip_control", "forbid skipping the scene", "I"),
    "Skip": ("skip_control", "skip checkpoint (SKIP_*)", "I"),
    "ResetSkip": ("skip_control", "reset skip state", "I"),
    "SetSceneEndRollback": ("skip_control", "rollback direction when the scene ends early", "I"),
    "CancelEventScene": ("scene_end", "end the event scene", "I"),
    # quest flow
    "QuestOffer": ("quest_offer", "show the accept prompt; result true = accepted", "I"),
    "QuestAccepted": ("quest_accepted", "mark the quest accepted", "I"),
    "QuestReward": ("quest_reward", "show the reward prompt; result true = taken", "I"),
    "QuestCompleted": ("quest_completed", "mark the quest completed", "I"),
    "ProgressTodo": ("quest_progress", "advance the ToDo", "I"),
    "CheckExclusiveQuestEffect": ("quest_effect", "check an exclusive quest effect (EFFECTn)", "I"),
    "ReserveSequentialEvent": ("sequential", "reserve a sequential (escort) event", "I"),
    "CancelSequentialEvent": ("sequential", "cancel a sequential event", "I"),
    "SetFreeWorkU2": ("work", "set a free work slot", "I"),
    "SetFreeWorkBitFlag": ("work", "set a free work bit flag", "I"),
    "SaveFestivalQuestWorkFlag": ("work", "save a festival quest work flag", "I"),
    "BattleMode": ("battle_mode", "draw/sheathe weapon (bool)", "I"),
    "LearningAction": ("learn", "teach an action (ACTION_KIND_*)", "I"),
    "OpenDawnUI": ("ui", "open the Dawn (trust) UI", "I"),
    "Inventory": ("ui", "open the inventory window", "I"),
    "NpcTrade": ("trade", "NPC item hand-in window (NPC_TRADE_INVENTORY_MODE_*)", "I"),
    "SetNpcTradeItem": ("trade", "set a hand-in item", "I"),
    "CancelNpcTrade": ("trade", "cancel the hand-in", "I"),
    "PathMove": ("move", "move along a path", "I"),
    "PlayLandscopeCamera": ("camera", "landscape camera preset", "I"),
    "PlayLandscapeCamera": ("camera", "landscape camera preset", "I"),
    "PlayScreenShake": ("camera", "screen shake", "I"),
    "SetMount": ("mount", "mount/dismount state", "I"),
    "SetFlying": ("mount", "flying state", "I"),
    "Snipe": ("minigame", "sniping minigame call", "I"),
    "LastingBGM": ("bgm", "persistent BGM", "I"),
    "ResetBGM": ("bgm", "restore the zone BGM", "I"),
    "ShortTalkWithLineVoice": ("short_talk", "balloon line with a voice line", "I"),
    "BalloonTalk": ("short_talk", "balloon line", "I"),
    "TalkAsync": ("talk", "line without waiting for confirmation", "I"),
    "PlayStaffRoll": ("staff_roll", "start the staff roll", "I"),
    "OpenLuaUI": ("ui", "open a scripted UI", "I"),
    "CreateCharacterWithSub": ("spawn", "create a scene character with a sub-model", "I"),
    "CreateCharacterPc": ("spawn", "create a scene player-model character", "I"),
    "CreateCharacterPcByLayoutId": ("spawn", "create a scene player-model character at a layout id", "I"),
    "StopAimingCamera": ("camera", "stop the aiming camera", "I"),
    "InstanceDungeonOpenDisplay": ("ui", "show the unlocked-duty notice", "I"),
    "NpcEquip": ("equip", "equip an NPC", "I"),
    "BattleModeEx": ("battle_mode", "draw weapon (extended)", "I"),
    "WorldTime": ("sync", "world time lookup/set", "I"),
    "FakeNotice": ("ui", "scripted notice banner", "I"),
}
PREFIX_KIND = [("PLANDEF_", "plandef"), ("WaitFor", "wait"), ("Play", "play"), ("Set", "set"), ("Create", "spawn"),
               ("Is", "query"), ("Get", "query")]


def vocab_entry(method):
    if method in VOCAB:
        return VOCAB[method]
    for p, k in PREFIX_KIND:
        if method.startswith(p):
            return (k, "unmapped (prefix %s)" % p, "I")
    return ("other", "unmapped", "I")


# ---------------------------------------------------------------------------------------------
# data sources
# ---------------------------------------------------------------------------------------------
def jload(p):
    with open(p, encoding="utf8") as f:
        return json.load(f)


class Data:
    def __init__(self):
        self.db = sqlite3.connect("file:%s?mode=ro" % (PACK / "index/assets.sqlite").as_posix(), uri=True)
        quest = jload(PACK / "tables/Quest.json")
        self.quest_by_native = {}
        rows = quest["rows"]
        # locate the 50 ScriptInstruction strings
        start = None
        for r in rows:
            if r[0] == 66130:
                for i in range(3, len(r) - 50):
                    if all(isinstance(x, str) for x in r[i:i + 50]) and r[i] == "ACTOR0":
                        start = i
                        break
        assert start, "ScriptInstruction block not found"
        self.param_start = start
        for r in rows:
            if not r[2]:
                continue
            ins = r[start:start + 50]
            val = r[start + 50:start + 100]
            self.quest_by_native[r[2].lower()] = {
                "id": r[0], "native": r[2], "name": r[1],
                "params": [(a, b) for a, b in zip(ins, val) if a]}
        self.sysdef = {r[1]: r[2] for r in jload(PACK / "tables/QuestSystemDefine.json")["rows"] if r[1]}
        self.enpc = {r[0]: r[1] for r in jload(PACK / "tables/ENpcResident.json")["rows"] if r[1]}
        self.eobj = {r[0]: r[1] for r in jload(PACK / "tables/EObjName.json")["rows"] if r[1]}
        self.cut = {r[0]: r[1] for r in jload(PACK / "tables/Cutscene.json")["rows"] if r[1]}
        self.logmsg = None
        # text sheets by lower-case native id
        self.sheet_path = {}
        for d in (PACK / "tables/quest").iterdir():
            for f in d.iterdir():
                self.sheet_path[f.stem.lower()] = f
        self._sheet_cache = {}
        self.sheet_sub = {}
        for d in (PACK / "tables").iterdir():
            if d.is_dir() and d.name != "quest":
                for f in d.rglob("*.json"):
                    self.sheet_sub[(d.name, f.stem.lower())] = f

    def sheet_in(self, sub, name):
        p = self.sheet_sub.get((sub, name.lower()))
        if not p:
            return None
        d = jload(p)
        return {r[1]: r[2] for r in d["rows"] if r[1]}

    def sheet(self, native):
        p = self.sheet_path.get(native.lower())
        if not p:
            return None
        if native.lower() not in self._sheet_cache:
            d = jload(p)
            self._sheet_cache[native.lower()] = {r[1]: r[2] for r in d["rows"] if r[1]}
            if len(self._sheet_cache) > 64:
                self._sheet_cache.pop(next(iter(self._sheet_cache)))
        return self._sheet_cache[native.lower()]

    def corpus(self, like):
        out = []
        for gp, raw in self.db.execute("select game_path, raw from assets where kind='luac' and game_path like ? order by 1", (like,)):
            out.append((gp, raw))
        return out


def native_of(gp):
    """Native quest id (lower case) from a possibly multi-candidate game path."""
    for cand in gp.split("|"):
        m = re.match(r"game_script/quest/\d+/([^/]+)\.luab$", cand)
        if m:
            return m.group(1)
    return None


def define_kind(name):
    for p, k in (("ACTOR", "ENpcResident"), ("EOBJECT", "EObj"), ("ENEMY", "enemy slot"), ("QUESTBATTLE", "QuestBattle"),
                 ("CUT_", "Cutscene"), ("LOC_", "layout reference"), ("TEXT_", "text key"), ("HOWTO", "how-to"),
                 ("HOW_TO", "how-to"), ("SEQ_", "sequence"), ("TODO_", "todo"), ("LOG_MSG", "log message"),
                 ("EFFECT", "quest effect"), ("INSTANCEDUNGEON", "InstanceContent")):
        if name.startswith(p):
            return k
    return None


class QuestCtx:
    """Per-quest define resolution."""

    def __init__(self, data, native, sub=None):
        self.data = data
        self.native = native
        q = data.quest_by_native.get(native.lower()) if native else None
        self.quest = q
        self.defines = {}
        if q:
            for a, b in q["params"]:
                self.defines[a] = b
        self.sheet = (data.sheet_in(sub, native) if sub else data.sheet(native)) if native else None
        self.prefix = ("TEXT_%s_" % native.upper()) if native else None
        self.used = set()
        self.handles = {}
        self.token_actor = {}  # speaker token -> actor name seen with a define receiver

    def define_info(self, name):
        info = {"define": name}
        k = define_kind(name)
        if name in self.defines:
            v = self.defines[name]
            info["value"] = v
            if k == "ENpcResident" and v in self.data.enpc:
                info["name"] = self.data.enpc[v]
            elif k == "EObj" and v in self.data.eobj:
                info["name"] = self.data.eobj[v]
            elif k == "Cutscene" and v in self.data.cut:
                info["cutscene"] = self.data.cut[v]
        elif name in self.data.sysdef:
            info["value"] = self.data.sysdef[name]
            info["source"] = "QuestSystemDefine"
        elif name.startswith("TEXT_") and self.sheet is not None:
            if name in self.sheet:
                info["text"] = self.sheet[name]
        if k and "kind" not in info:
            info["kind"] = k
        return info

    def text_for(self, key):
        if self.sheet is None:
            return None
        return self.sheet.get(key)


SPEAKER_RE = re.compile(r"^(?P<tok>.+?)_(?P<scene>\d{3})_(?P<n>\d+)$")


def speaker_token(native, key):
    if not key.startswith("TEXT_"):
        return None
    rest = key[len("TEXT_%s_" % native.upper()):] if native and key.startswith("TEXT_%s_" % native.upper()) else key[5:]
    m = SPEAKER_RE.match(rest)
    return m.group("tok") if m else rest


ROLE = {0: "quest", 1: "player", 2: "target"}


def actor_label(recv, fname, qc):
    """Receiver as a readable reference."""
    if recv is None:
        return None
    if "param" in recv:
        i = recv["param"]
        if fname and fname.startswith("OnScene") and i in ROLE:
            return ROLE[i]
        return "p%d" % i
    if "define" in recv:
        info = qc.define_info(recv["define"])
        return recv["define"] + (" (%s)" % info["name"] if "name" in info else "")
    if "result" in recv:
        h = qc.handles.get(recv["result"])
        if h:
            info = qc.define_info(h)
            return "$%d (%s%s)" % (recv["result"], h, " = " + info["name"] if "name" in info else "")
        return "$%d" % recv["result"]
    return recv.get("expr", "?")


def collect_defines(a, out):
    """All define names inside an argument, including both sides of a branch-selected value."""
    if isinstance(a, dict):
        if "define" in a:
            out.append(a["define"])
        if "select" in a:
            collect_defines(a["select"]["then"], out)
            collect_defines(a["select"]["else"], out)
    return out


def resolve_arg(a, fname, qc):
    if isinstance(a, dict) and "select" in a:
        qc.used.update(collect_defines(a, []))
        return a
    if isinstance(a, dict):
        if "define" in a:
            qc.used.add(a["define"])
            return {"define": a["define"]}
        if "param" in a:
            return {"param": a["param"]}
        return a
    return a


def scan_handles(steps, qc):
    for s in steps:
        if s["op"] == "call" and s["method"].startswith("CreateCharacter") and s.get("results") and s["args"]:
            a0 = s["args"][0]
            if isinstance(a0, dict) and "define" in a0:
                qc.handles[s["id"]] = a0["define"]
        for k in ("then", "else", "body"):
            if k in s:
                scan_handles(s[k], qc)


def flatten(steps, fname, qc, cond=None, out=None, depth=0):
    out = [] if out is None else out
    if depth == 0 and not cond:
        qc.handles = {}
        scan_handles(steps, qc)
    cond = cond or []
    for s in steps:
        op = s["op"]
        if op == "call":
            out.append(call_step(s, fname, qc, cond))
        elif op in ("if", "while"):
            c = s["cond"]
            lab = c if op == "if" else "while " + c
            flatten(s["then"], fname, qc, cond + [lab], out, 1)
            if s.get("else"):
                flatten(s["else"], fname, qc, cond + ["not (%s)" % c], out, 1)
        elif op in ("for", "foreach"):
            flatten(s["body"], fname, qc, cond + [op + " loop"], out, 1)
        elif op == "return":
            out.append({"kind": "return", "method": "return", "args": s["values"], "condition": " and ".join(cond) or None})
        else:
            out.append({"kind": op, "method": op, "raw": {k: v for k, v in s.items() if k != "op"},
                        "condition": " and ".join(cond) or None})
    return out


def call_step(s, fname, qc, cond):
    m = s["method"]
    kind, reading, basis = vocab_entry(m)
    st = {"kind": kind, "method": m}
    if kind in ("other", "plandef") or reading.startswith("unmapped"):
        st["raw"] = m
    if s.get("plain"):
        st["kind"] = "script_function"
        st["raw"] = m
    st["actor"] = actor_label(s["recv"], fname, qc)
    args = [resolve_arg(a, fname, qc) for a in s["args"]]
    st["args"] = args
    if "id" in s and s.get("results"):
        st["id"] = s["id"]
    keys = []
    for a in args:
        keys += [d for d in collect_defines(a, []) if d.startswith("TEXT_")]
    if keys:
        key = keys[0]
        st["textKey"] = key
        st["text"] = qc.text_for(key)
        if st["text"] is None:
            st["textMissing"] = True
        tok = speaker_token(qc.native, key)
        st["speakerKey"] = tok
        if kind in ("talk", "short_talk"):
            nm = None
            rdef = None
            if s["recv"] and "define" in s["recv"]:
                rdef = s["recv"]["define"]
            elif s["recv"] and "result" in s["recv"]:
                rdef = qc.handles.get(s["recv"]["result"])
            if rdef:
                info = qc.define_info(rdef)
                nm = info.get("name")
                if nm and tok:
                    qc.token_actor.setdefault(tok, nm)
            st["speaker"] = nm
        if len(keys) > 1:
            st["textKeys"] = keys
            st["texts"] = [qc.text_for(k) for k in keys]
    st["condition"] = " and ".join(cond) or None
    return st


def scene_num(name):
    m = re.match(r"OnScene(\d+)$", name or "")
    return int(m.group(1)) if m else None


def build_script(data, gp, raw, native, sub=None, ends=None, defines=None):
    code = (PACK / raw).read_bytes()
    root = L.parse(code)
    res = L.analyse(root)
    qc = QuestCtx(data, native, sub)
    if defines is not None:
        qc.defines = dict(defines)
    scenes, hooks, helpers = [], {}, 0
    for f in res["functions"]:
        name = f["name"]
        if name is None:
            helpers += 1
            continue
        n = scene_num(name)
        steps = flatten(f["steps"], name, qc)
        for i, st in enumerate(steps):
            st["i"] = i
            for k in [k for k, v in st.items() if v is None]:
                del st[k]
        if n is not None:
            scenes.append({"scene": n, "handler": name, "params": ["quest", "player", "target"][:f["params"]],
                           "lines": f["lines"], "steps": steps})
        elif name != "OnInitialize" or steps:
            if steps and not (len(steps) == 1 and steps[0]["kind"] == "return" and not steps[0]["args"]):
                hooks[name] = {"params": f["params"], "steps": steps}
    spk = resolve_speakers(scenes, qc, ends)
    scenes.sort(key=lambda s: s["scene"])
    return {"scenes": scenes, "hooks": hooks, "helperFunctions": helpers, "stats": res["stats"], "opcodes": res["opcodes"],
            "defines": {k: qc.define_info(k) for k in sorted(set(qc.defines) | {u for u in qc.used if not u.startswith("TEXT_")})}, "sheet": qc.sheet is not None,
            "bytes": len(code), "speakerStats": spk}


def norm_token(t):
    """Speaker identity: drop scene numbering such as 000010_LILILA or MERILDA_023."""
    if not t:
        return t
    t = re.sub(r"^\d+_", "", t)
    while re.search(r"_\d+$", t):
        t = re.sub(r"_\d+$", "", t)
    return t


def resolve_speakers(scenes, qc, ends):
    """Assign TC display names to dialogue steps. Rules, strongest first (a name is never guessed):
    R1 receiver is an ACTORn define or a CreateCharacter(ACTORn) handle -> ENpcResident name of that define.
    R2 a scene containing QuestOffer whose target-receiver lines carry exactly one speaker token -> the quest issuer.
    R3 same for QuestReward -> the quest's final target NPC.
    A token mapped to two different names in one quest is ambiguous and stays unresolved."""
    tokmap, why, amb = {}, {}, set()

    def put(tok, name, basis):
        if tok in amb:
            return
        if tok in tokmap and tokmap[tok] != name:
            amb.add(tok)
            tokmap.pop(tok, None)
            return
        tokmap[tok] = name
        why.setdefault(tok, basis)
    for sc in scenes:
        for st in sc["steps"]:
            if st["kind"] in ("talk", "short_talk") and st.get("speaker") and st.get("speakerKey"):
                put(norm_token(st["speakerKey"]), st["speaker"], "R1 define/handle receiver")
    if ends:
        for sc in scenes:
            kinds = {st["kind"] for st in sc["steps"]}
            toks = {norm_token(st["speakerKey"]) for st in sc["steps"]
                    if st["kind"] in ("talk", "short_talk") and st.get("actor") == "target" and st.get("speakerKey")}
            toks = {t for t in toks if t and t != "SYSTEM"}
            if len(toks) != 1 or ("quest_offer" in kinds) == ("quest_reward" in kinds):
                continue
            t = next(iter(toks))
            if "quest_offer" in kinds and ends.get("issuer"):
                put(t, ends["issuer"], "R2 QuestOffer scene -> quest issuer")
            if "quest_reward" in kinds and ends.get("target"):
                put(t, ends["target"], "R3 QuestReward scene -> quest target")
    tot = res = 0
    unres = collections.Counter()
    for sc in scenes:
        for st in sc["steps"]:
            if st["kind"] not in ("talk", "short_talk"):
                continue
            tot += 1
            t = norm_token(st.get("speakerKey"))
            if st.get("speaker") and st.get("speakerBasis") is None:
                st["speakerBasis"] = "R1 define/handle receiver"
            if t in tokmap and not st.get("speaker"):
                st["speaker"] = tokmap[t]
                st["speakerBasis"] = why[t]
            if st.get("speaker"):
                res += 1
            else:
                st["speakerUnresolved"] = "ambiguous" if t in amb else "no data join"
                unres[st["speakerUnresolved"]] += 1
    names = []
    for k in qc.defines:
        if re.fullmatch(r"ACTOR\d+", k):
            nm = qc.define_info(k).get("name")
            if nm and nm not in names:
                names.append(nm)
    taken = set(tokmap.values())
    cand = [n for n in names if n not in taken]
    lines = collections.Counter()
    for sc in scenes:
        for st in sc["steps"]:
            if st["kind"] in ("talk", "short_talk") and st.get("speakerKey"):
                lines[norm_token(st["speakerKey"])] += 1
    tokens = {}
    for t, n in lines.items():
        e = {"lines": n}
        if t in tokmap:
            e.update(name=tokmap[t], basis=why[t])
        else:
            e.update(name=None, status="ambiguous" if t in amb else "no data join", candidates=cand)
        tokens[t] = e
    return {"talk": tot, "resolved": res, "unresolved": dict(unres), "tokens": tokens}


HINT_KINDS = {"quest_offer": "offer", "quest_accepted": "accepted", "quest_reward": "reward", "quest_completed": "completed",
              "cutscene": "cutscene", "yes_no": "yesNo", "yes_no_battle": "battlePrompt", "menu": "menu",
              "quest_progress": "progressTodo", "scene_end": "cancelScene", "gimmick": "gimmick", "spawn": "spawn",
              "walk_in": "walkIn", "walk_out": "walkOut", "trade": "trade", "howto": "howTo", "tutorial": "tutorial"}
SEQ_RE = re.compile(r"GetQuestSequence\(p0:GetQuestId\(\)\)\s*(==|~=|<=|<|>=|>)\s*([A-Z_0-9]+)")
ACT_RE = re.compile(r"\bp\d+\s*==\s*((?:ACTOR|EOBJECT|ENEMY|QUESTBATTLE)\d*)")


def scene_hints(doc, qj):
    """Compact per-scene evidence tying a scene to a sequence/actor (see docs/quest-scenes.md)."""
    scenes = []
    for sc in doc["scenes"]:
        kinds, defs, seqrefs, tokens, rets = collections.Counter(), set(), set(), set(), set()
        for st in sc["steps"]:
            k = HINT_KINDS.get(st["kind"])
            if k:
                kinds[k] += 1
            for a in st.get("args", []):
                for d in collect_defines(a, []) if isinstance(a, dict) else []:
                    if d.startswith("TEXT_"):
                        continue
                    if re.match(r"(SEQ_|TODO_)", d):
                        seqrefs.add(d)
                    elif re.match(r"(ACTOR|EOBJECT|ENEMY|QUESTBATTLE|CUT_|EVENT_|HOWTO|HOW_TO|LOC_)", d):
                        defs.add(d)
            c = st.get("condition") or ""
            seqrefs.update(re.findall(r"\b(SEQ_[A-Z0-9]+|TODO_\d+)\b", c))
            defs.update(re.findall(r"\b((?:ACTOR|EOBJECT|ENEMY|QUESTBATTLE)\d+)\b", c))
            if st["kind"] in ("talk", "short_talk") and st.get("speakerKey"):
                tokens.add(norm_token(st["speakerKey"]))
            if st["kind"] == "return" and st.get("args"):
                rets.add(json.dumps(st["args"], ensure_ascii=False))
        empty = not any(st["kind"] not in ("return", "jmp") for st in sc["steps"])
        e = {"n": sc["scene"], "steps": len(sc["steps"])}
        if empty:
            e["empty"] = True
        else:
            if kinds:
                e["kinds"] = dict(kinds)
            if defs:
                e["defines"] = sorted(defs)
            if seqrefs:
                e["seqRefs"] = sorted(seqrefs)
            if tokens:
                e["speakerTokens"] = sorted(t for t in tokens if t)
            if rets:
                e["returns"] = sorted(rets)
        scenes.append(e)
    hooks = {}
    for hn in ("IsAcceptEvent", "IsAnnounce"):
        h = doc["hooks"].get(hn)
        if not h:
            continue
        acc = collections.defaultdict(set)
        other = 0
        for st in h["steps"]:
            if st["kind"] != "return" or st.get("args") != [True]:
                continue
            atoms = [x for x in (st.get("condition") or "").split(" and ") if not x.startswith("not (")]
            seq = [m[1] for x in atoms for m in SEQ_RE.findall(x) if m[0] == "=="]
            act = [m for x in atoms for m in ACT_RE.findall(x)]
            if seq and act:
                for sqv in seq:
                    acc[sqv].update(act)
            else:
                other += 1
        hooks[hn] = {"true": {k: sorted(v) for k, v in acc.items()}}
        if other:
            hooks[hn]["otherTrueRows"] = other
    seqs = []
    for sq in qj["objectives"]["sequences"]:
        seqs.append({"seq": sq["seq"], "listeners": [{"id": l["id"], "name": l.get("name"), "role": l["role"], "todo": l["todoIndex"]}
                                                     for l in sq["listeners"] if l["role"] in ("target", "area-target")]})
    return {"id": doc["questId"], "native": doc["nativeId"], "todoCount": qj["objectives"]["todoCount"],
            "sequences": seqs, "hooks": hooks, "scenes": scenes}


def hint_patterns(hints):
    c = collections.Counter()
    for h in hints:
        sc = {s["n"]: s for s in h["scenes"]}
        def where(k):
            return [n for n, s in sc.items() if k in s.get("kinds", {})]
        off, acc, rew, comp = where("offer"), where("accepted"), where("reward"), where("completed")
        c["quests"] += 1
        if off == [0]:
            c["offer only in OnScene00000"] += 1
        if acc == [1]:
            c["accepted only in OnScene00001"] += 1
        elif acc:
            c["accepted in another single scene" if len(acc) == 1 else "accepted in several scenes"] += 1
        else:
            c["no QuestAccepted call"] += 1
        if len(rew) == 1:
            c["exactly one QuestReward scene"] += 1
            if rew == comp:
                c["QuestReward and QuestCompleted in the same scene"] += 1
            nums = [n for n, s in sc.items() if not s.get("empty")]
            if rew[0] == max(nums):
                c["reward scene is the last non-empty scene"] += 1
            mid = [n for n in sc if 1 < n < rew[0]]
            if mid == list(range(2, rew[0])):
                c["scenes 2..R-1 contiguous (empties included)"] += 1
        if off == [0] and acc == [1] and len(rew) == 1:
            c["full frame: offer 0, accepted 1, one reward scene"] += 1
        cut = [n for n, s in sc.items() if "cutscene" in s.get("kinds", {})]
        if cut:
            c["has PlayCutScene scene"] += 1
        if any("yesNo" in s.get("kinds", {}) or "menu" in s.get("kinds", {}) for s in sc.values()):
            c["has yes/no or menu scene"] += 1
        if any("battlePrompt" in s.get("kinds", {}) for s in sc.values()):
            c["has quest-battle prompt scene"] += 1
        if h["hooks"].get("IsAcceptEvent", {}).get("true"):
            c["IsAcceptEvent hook gives (sequence, actor) pairs"] += 1
    return dict(c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma separated quest ids")
    ap.add_argument("--first", type=int, help="only the first N of the Ul'dah route")
    ap.add_argument("--no-system", action="store_true")
    ap.add_argument("--all-nonmsq", action="store_true",
                    help="decode every quest of data/story/quests (build_msq.py --all-quests) that is not a main-scenario quest; "
                         "the main-scenario files and aggregates are left alone, aggregates get a -nonmsq suffix")
    ap.add_argument("--quests-dir", help="quest record directory (default data/story/msq/quests, or data/story/quests/quests with --all-nonmsq)")
    ap.add_argument("--out", help="scene output directory (default data/story/scenes)")
    ap.add_argument("--evidence", help="evidence file (default evidence/story/quest-scenes-build[-nonmsq].json)")
    args = ap.parse_args()
    global OUT
    if args.out:
        OUT = Path(args.out)
    suffix = "-nonmsq" if args.all_nonmsq else ""
    quests_dir = Path(args.quests_dir) if args.quests_dir else (PROJECT / "data/story/quests/quests" if args.all_nonmsq else MSQ / "quests")
    t0 = time.time()
    data = Data()
    if args.all_nonmsq:
        args.no_system = True
        ids = sorted(int(p.stem) for p in quests_dir.glob("*.json") if not jload(p).get("inMsq"))
    else:
        chain = jload(MSQ / "chain.json")
        ids = sorted(int(p.stem) for p in quests_dir.glob("*.json"))
    if args.only:
        ids = [int(x) for x in args.only.split(",")]
    elif args.first:
        ids = chain["routes"]["uldah"][:args.first]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "system").mkdir(exist_ok=True)
    idx = {}
    for gp, raw in data.corpus("%game_script/quest/%"):
        n = native_of(gp)
        if n:
            idx[n.lower()] = (gp, raw)
    vocab = collections.Counter()
    ex = {}
    manifest = []
    missing = []
    failed = []
    agg = collections.Counter()
    text_tot = text_ok = 0
    spk_tot = spk_hit = 0
    scene_flags = collections.Counter()
    spk_un = collections.Counter()
    hint_list = []
    spk_basis = collections.Counter()
    for qid in ids:
        qj = jload(quests_dir / ("%d.json" % qid))
        native = qj["nativeId"]
        ent = idx.get(native.lower())
        if not ent:
            missing.append({"id": qid, "native": native})
            continue
        gp, raw = ent
        try:
            r = build_script(data, gp, raw, native, ends={"issuer": (qj.get("issuer") or {}).get("name"), "target": (qj.get("target") or {}).get("name")})
        except Exception as e:  # noqa: BLE001  one bad script never stops the export; it is listed in the evidence
            failed.append({"id": qid, "native": native, "error": "%s: %s" % (type(e).__name__, e)})
            continue
        flags = collections.Counter()
        for sc in r["scenes"]:
            sflag = set()
            for st in sc["steps"]:
                if st["kind"] == "jmp":
                    flags["jmp"] += 1
                    sflag.add("jmp")
                if st["kind"] == "until_jump_back":
                    flags["untilJumpBack"] += 1
                    sflag.add("untilJumpBack")
                if "while " in (st.get("condition") or ""):
                    sflag.add("whileLoop")
                    flags["whileLoopSteps"] += 1
                if st["kind"] in ("talk", "short_talk"):
                    spk_tot += 1
                    spk_hit += 1 if st.get("speaker") else 0
                    spk_basis[st.get("speakerBasis", "none")] += 1
            for f in sflag:
                scene_flags[f] += 1
            if sflag:
                sc["structureFlags"] = sorted(sflag)
        for sc in r["scenes"]:
            for st in sc["steps"]:
                if st["kind"] in ("return", "jmp", "until_jump_back", "setupval", "setglobal", "settable"):
                    continue
                vocab[st["method"]] += 1
                ex.setdefault(st["method"], (qid, sc["handler"], st.get("args")))
                if "textKey" in st:
                    text_tot += 1
                    text_ok += 0 if st.get("textMissing") else 1
        doc = {"schemaVersion": 1, "questId": qid, "nativeId": native, "name": qj["name"],
               "source": {"gamePath": gp, "raw": raw, "bytes": r["bytes"],
                          "textSheet": (data.sheet_path[native.lower()].relative_to(PACK).as_posix() if r["sheet"] else None)},
               "method": "tools/story/luab_decode.py static decode; tools/story/build_quest_scenes.py meaning layer",
               "defines": r["defines"], "scenes": r["scenes"], "hooks": r["hooks"],
               "helperFunctions": r["helperFunctions"], "speakers": r["speakerStats"]["tokens"], "decode": {"stats": r["stats"]}}
        hint_list.append(scene_hints(doc, qj))
        (OUT / ("%d.json" % qid)).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
        for k, v in r["stats"].items():
            agg[k] += v
        for k2, v2 in r["speakerStats"].items():
            if k2 == "unresolved":
                for k3, v3 in v2.items():
                    spk_un[k3] += v3
        manifest.append({"id": qid, "native": native, "scenes": len(r["scenes"]), "flags": dict(flags),
                         "steps": sum(len(s["steps"]) for s in r["scenes"])})
    system = []
    if not args.no_system:
        for sub in ("opening", "warp", "transport", "system", "story", "cut_scene", "quest"):
            for gp, raw in data.corpus("game_script/%s/%%" % sub if sub != "quest" else "game_script/quest/quest.luab"):
                if "|" in gp and sub == "cut_scene":
                    continue
                name = gp.split("/")[-1].replace(".luab", "")
                r = build_script(data, gp, raw, name, sub)
                doc = {"schemaVersion": 1, "script": gp, "raw": raw, "textSheet": ("tables/%s/%s" % (sub, name)) if r["sheet"] else None,
                       "defines": r["defines"], "scenes": r["scenes"], "hooks": r["hooks"],
                       "helperFunctions": r["helperFunctions"], "decode": {"stats": r["stats"]}}
                (OUT / "system" / ("%s_%s.json" % (sub, name))).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
                system.append({"script": gp, "scenes": len(r["scenes"]), "hooks": sorted(r["hooks"])})
    for k in list(ex):
        pass
    voc = {m: {"count": n, "kind": vocab_entry(m)[0], "reading": vocab_entry(m)[1], "basis": vocab_entry(m)[2],
               "example": {"quest": ex[m][0], "scene": ex[m][1], "args": ex[m][2]}} for m, n in vocab.most_common()}
    (OUT / ("vocabulary%s.json" % suffix)).write_text(json.dumps({"schemaVersion": 1, "basisKey": {
        "V": "argument meaning proven by a data join (text key row, Cutscene row, define value, Quest param)",
        "I": "reading inferred from method and argument names and call position; no engine source is local"},
        "scope": "calls inside OnScene handlers of the processed main-scenario scripts (hooks are not counted)", "methods": voc},
        ensure_ascii=False, indent=1), encoding="utf8")
    if args.only is None and args.first is None:
        pat = hint_patterns(hint_list)
        (OUT / ("scene-hints%s.json" % suffix)).write_text(json.dumps({"schemaVersion": 1, "note": "Evidence per scene, not a server table; see docs/quest-scenes.md", "patterns": pat, "quests": hint_list}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
        print(json.dumps(pat, indent=1))
        (OUT / ("index%s.json" % suffix)).write_text(json.dumps({"schemaVersion": 1, "quests": manifest, "missing": missing,
                                                    "system": system}, ensure_ascii=False, indent=1), encoding="utf8")
    ev = {"speakerBasis": dict(spk_basis), "speakerUnresolved": dict(spk_un), "talkSteps": spk_tot, "talkStepsWithSpeaker": spk_hit, "scenesWithStructureFlags": dict(scene_flags),
          "scenes": sum(m["scenes"] for m in manifest), "quests": len(manifest), "missing": missing, "failed": failed, "textKeys": text_tot, "textKeysResolved": text_ok,
          "seconds": round(time.time() - t0, 1), "stats": dict(agg)}
    ev_path = Path(args.evidence) if args.evidence else PROJECT / ("evidence/story/quest-scenes-build%s.json" % suffix)
    ev_path.parent.mkdir(parents=True, exist_ok=True)
    ev_path.write_text(json.dumps(ev, indent=1), encoding="utf8")
    print(json.dumps(ev))


if __name__ == "__main__":
    main()
