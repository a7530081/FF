"""Join the supplied TC resident battle records to one decoded main-story quest.

Location evidence is independent of server readiness, entry, or victory.
"""
from functools import lru_cache
import re

import msq_batch as batch


@lru_cache(maxsize=2)
def _sources(root):
    survey = batch.read(root, "data/story/msq/quest-battle-survey.json")
    content = batch.read(root, "work/codex/lookups/04-quest-battle.json")
    batch.require(survey["schemaVersion"] == 1 and content["evidence"] == "MEASURED-static",
                  "unexpected resident battle sources")
    return (batch.indexed(survey["battles"], "questBattleId"),
            batch.indexed(content["rows"], "questBattle"))


def _single(rows):
    items = list(rows)
    return items[0] if len(items) == 1 else None


def _prompt(raw, token):
    scene = _single(s.get("scene") for s in raw.get("scenes", [])
                    for step in s.get("steps", [])
                    if step.get("method") == "YesNoQuestBattle"
                    and step.get("kind") == "yes_no_battle"
                    and step.get("args") == [{"define": token}])
    return scene if batch.integer(scene, 0, 65535) else None


def _sequence(ctx):
    # The result constant is reused across quests. Only an unambiguous guard
    # for this quest's single battle can identify the sequence.
    hook = ctx["raw"].get("hooks", {}).get("IsAcceptDirectorResult") or {}
    condition = _single(s.get("condition") for s in hook.get("steps", [])
                        if s.get("method") == "return" and s.get("args") == [True])
    if not isinstance(condition, str):
        return None
    match = re.fullmatch(r"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_([1-9][0-9]{0,2})"
                         r" and p3 == DIRECTOR_RESULT_ID_QUEST_BATTLE_1", condition)
    if match:
        seq = int(match[1])
        if seq < 255 and sum(s["seq"] == seq for s in ctx["definition"]["steps"]) == 1:
            return seq
    return None


def _bound(ctx, token, value):
    define = ctx["raw"]["defines"].get(token, {})
    params = [p["value"] for p in ctx["story"]["questParams"] if p["instruction"] == token]
    return define.get("define") == token and define.get("value") == value and params == [value]


def locations(ctx) -> list[dict]:
    """Return resident locations only. Missing or ambiguous prompt/sequence stays None."""
    q, story, raw, definition = ctx["id"], ctx["story"], ctx["raw"], ctx["definition"]
    content = story["content"]
    battles = content["questBattles"]
    if not battles or not (q == story["id"] == raw["questId"] == definition["questId"]
                           and story["nativeId"] == raw["nativeId"] == definition["nativeId"]):
        return []
    result = []
    for link in battles:
        battle, token = link["questBattleId"], link["instruction"]
        if not (batch.integer(battle, 1, 4999) and link["linkedQuest"] == q
                and re.fullmatch(r"QUESTBATTLE[0-9]+", token)
                and sum(v["questBattleId"] == battle or v["instruction"] == token for v in battles) == 1
                and _bound(ctx, token, battle) and raw["defines"][token].get("kind") == "QuestBattle"):
            continue
        survey, contents = _sources(ctx["root"])
        row, cfc = survey.get(battle), contents.get(battle)
        if not (row and cfc and row["sheetRow"] is True and row["intendedUse"] == 9
                and row["territoryQuestBattleColumn"] == battle and row["header"]
                and row["questId"] == row["header"][0] == cfc["questField"] == q
                and cfc["validQuest"] is True and batch.integer(cfc["cfc"])):
            continue
        zone, bg, key = row["territoryTypeId"], row["bg"], row["bgKey"]
        terrain = _single(v for v in content["territoryParams"] if v["territoryId"] == zone)
        if not (batch.integer(zone) and link["territoryIds"] == [zone] and terrain
                and terrain["bg"] == bg and bg.endswith("/level/" + key)
                and _bound(ctx, terrain["instruction"], zone)):
            continue
        seq = _sequence(ctx) if len(battles) == 1 and token == "QUESTBATTLE0" else None
        result.append(dict(battle=battle, cfc=cfc["cfc"], territory=zone, bgKey=key, bg=bg,
                           scene=_prompt(raw, token), seq=seq))
    return result
