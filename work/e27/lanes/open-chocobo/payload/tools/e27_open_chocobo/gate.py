"""E27 open-chocobo: INERT offer-gate evaluator for the chocobo unlock quests (nothing imports this; no switch exists yet).

Rules are the TC Quest sheet values stored in data/original-client/e27-open-chocobo/unlock-quests.json (MEASURED):
previous quests (join 1 = all, 2 = any), QuestLock (join 2 = any locked quest completed -> not offered), ClassJobLevel, GrandCompany, MountRequired.
Grand company membership is DERIVED: the last completed enlistment quest (66219/66220/66221). OPEN: whether the real client stores membership elsewhere.
"""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / 'data' / 'original-client' / 'e27-open-chocobo' / 'unlock-quests.json'
ENLIST_GC = {66219: 2, 66220: 1, 66221: 3}


def load(path=DATA):
    d = json.load(open(path, encoding='utf-8'))
    return {q['questId']: q for q in d['quests']}


def grand_company(completed_in_order):
    """Id of the grand company from the completion order of the enlistment quests (0 = none)."""
    gc = 0
    for q in completed_in_order:
        gc = ENLIST_GC.get(q, gc)
    return gc


def can_offer(quest, completed_in_order, level, mount_unlocked=False):
    """-> (bool, [reasons]). `quest` is a record of unlock-quests.json."""
    done = set(completed_in_order)
    why = []
    if quest['questId'] in done:
        why.append('already-completed')
    if level < quest['level']:
        why.append('level')
    prev = quest['previousQuests']
    if prev:
        ok = any(p in done for p in prev) if quest['previousQuestJoin'] == 2 else all(p in done for p in prev)
        if not ok:
            why.append('previous-quest')
    lock = quest['questLock']
    if lock and any(x in done for x in lock):       # QuestLockJoin 2 = any
        why.append('quest-lock')
    if quest['grandCompany'] and grand_company(completed_in_order) != quest['grandCompany']:
        why.append('grand-company')
    if quest['mountRequired'] and not mount_unlocked:
        why.append('mount-required')
    return (not why), why
