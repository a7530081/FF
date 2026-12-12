"""Shared loaders for the quest-step generator (read-only inputs; run with python -I -B).

Nothing here writes into data/story, evidence/ or any existing file.
"""
# E27 lane side-north: vendored copy of work/quest-data/common.py (repo working tree); only the marked lines differ (see PIPELINE-DIFF.txt). Paths come from E27SN_REPO / E27SN_OUT.
from __future__ import annotations
import glob
import json
import os
import sys
from pathlib import Path

PROJECT = Path(os.environ["E27SN_REPO"])
sys.path.insert(0, str(PROJECT / "tools" / "story"))   # -I drops the script dir; add the readers explicitly
import _msq_schema as S  # noqa: E402  (sheet reader only; writes nothing)

EXD = Path(os.environ["E27SN_TC"]) / "素材提取/named_tables/exd"
SCHEMAS = {
    "Quest": PROJECT / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml",
    "Level": PROJECT / "tools/engine_route/town_schemas/Level.yml",
    "ENpcResident": PROJECT / "tools/engine_route/town_schemas/ENpcResident.yml",
    "InstanceContent": PROJECT / "state/test-work/story-schemas/InstanceContent.yml",
    "ContentFinderCondition": PROJECT / "state/test-work/story-schemas/ContentFinderCondition.yml",
    "QuestBattle": PROJECT / "state/test-work/story-schemas/QuestBattle.yml",
    "TerritoryType": PROJECT / "state/test-work/story-schemas/TerritoryType.yml",
    "Cutscene": PROJECT / "state/test-work/story-schemas/Cutscene.yml",
}
PACK = PROJECT / "work/world-evidence-pack"
OUT = PROJECT / "data/original-client/quests"
CACHE = PROJECT / "work/quest-data/cache"

# ---- evidence labels (allowed values) -------------------------------------------------
L_SHEET = "client-sheet"          # read from an installed TC EXD sheet by this generator
L_LUA = "client-lua-static"      # decoded from the client's quest Lua bytecode (data/story/scenes, static, nothing executed)
L_PACK = "pack-reference"        # evidence pack (community / emulator / reference data), not the TC client
L_VIDEO = "video-observation"    # frame-by-frame review of 2015 CN footage (pack v5), not TC 7.3
L_INFER = "INFERRED"             # derived by a rule written down in docs/original-client-quests.md
L_UNKNOWN = "unknown"
LABELS = {L_SHEET, L_LUA, L_PACK, L_VIDEO, L_INFER, L_UNKNOWN}


def rd(name, want=None, schema=True):
    return S.read(EXD, name, SCHEMAS.get(name) if schema else None, want=want)


def jload(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_quests():
    qs = {}
    for f in glob.glob(str(PROJECT / "data/story/quests/quests/*.json")):
        d = jload(f)
        qs[d["id"]] = d
    return qs


def load_scene(qid):
    p = PROJECT / "data/story/scenes" / f"{qid}.json"
    return jload(p) if p.exists() else None


def pos_dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5
