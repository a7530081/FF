"""Generate a separate offline trial using only proven actor IDs and inferred scene assignments."""
import json
from pathlib import Path
import sys
import importlib.util

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent/"optional-talk-route"
spec = importlib.util.spec_from_file_location("two_step",PRIOR/"verify.py")
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
core = prior.core
ROOT = core.ROOT
QUEST = 67747


def interaction(step, scenes):
    actor, = step["targetEnpc"]
    plans = []
    descriptors = []
    for scene in scenes:
        calls = {s["method"] for s in scene["steps"]}
        assert not calls & {"NpcTrade","PlayCutScene","YesNo","QuestBattle","Warp"}
        roles = [kind for method,kind in (("QuestOffer","offer"),("QuestAccepted","accepted"),
                                           ("QuestReward","reward")) if method in calls]
        role, = roles
        number = scene["scene"]
        condition = dict(returnIndex=0,op="==",value=1) if plans else None
        plans.append(dict(scene=number,playAfter=plans[-1]["scene"] if plans else None,when=condition))
        descriptors.append(dict(scene=number,role=role,isCutscene=False,cutscenes=[],hasFade="FadeOut" in calls,
            fadeOutWithoutFadeIn="FadeOut" in calls and "FadeIn" not in calls,
            handsOverItems=False,startsQuestBattle=None,offer=role=="offer",accepted=role=="accepted",
            reward=role=="reward",completed="QuestCompleted" in calls))
    return dict(sequence=step["seq"],actor={"id":actor["enpcBaseId"],"name":actor["name"]},
                confidence="inferred",trigger="talk",stepType=step["type"],headScene=plans[0]["scene"],
                scenes=descriptors,playPlan=plans,handsOverItems=False,completesStep=True,
                evidence="INFERRED: unique endpoint and scene role; dispatch not observed")


def build():
    raw = core.read(ROOT/f"data/story/quests/quests/{QUEST}.json")
    native = core.rows("Quest",core.fields(),{QUEST})[QUEST]
    quest = core.check_and_project(QUEST,raw,native)
    proofs = core.read(PRIOR/"sources.json")[str(QUEST)]
    scene = core.read(ROOT/f"data/story/scenes/{QUEST}.json")
    digest = prior.sha256((ROOT.parent/"nj4h96"/scene["source"]["raw"]).read_bytes()).hexdigest()
    assert digest==proofs["rawSHA256"]
    assert [s["type"] for s in quest["steps"]]==["accept","report"]
    assert quest["requirements"]["categoryId"]==107 and quest["requirements"]["previous"]==[67205]
    assert quest["level"]==60 and quest["rewards"]["gil"]==1071
    for method,expected in (("QuestOffer",[0]),("QuestAccepted",[1]),("QuestReward",[2]),("QuestCompleted",[2])):
        matches=[s["scene"] for s in scene["scenes"] if any(t["method"]==method for t in s["steps"])]
        assert matches==expected
    roles = [[0,1],[2]]
    individual = {s["scene"]:s for s in scene["scenes"]}
    interactions=[interaction(st,[individual[n] for n in nums]) for st,nums in zip(quest["steps"],roles)]
    todo, = raw["objectives"]["todos"]
    assert todo["completesSeq"]==255 and todo["levels"]==[6084431]
    assert [r[0] for r in quest["steps"][1]["listeners"] if r[1]==todo["index"]]==[1016135]
    jobs = core.rows("ClassJob",["Abbreviation"],set(range(1,43)))
    category = core.rows("ClassJobCategory",[v["Abbreviation"] for v in jobs.values()],{107})[107]
    allowed = sorted(i for i,j in jobs.items() if category[j["Abbreviation"]])
    assert len(allowed)==13 and 19 in allowed and 1 not in allowed
    positions = core.rows("Level",["Territory","Type","Object","X","Y","Z"],{5900430,6084431})
    placements = []
    for st,key in zip(quest["steps"],("issuer","target")):
        npc, = st["targetEnpc"]
        row = positions[npc["levelRow"]]
        assert (row["Territory"],row["Type"],row["Object"])==(npc["territoryId"],8,npc["enpcBaseId"])
        assert [round(row[k],3) for k in "XYZ"]==npc["position"]
        marker=raw[key]["placement"]["sceneMarker"]
        assert marker["kind"]=="eventNpcs" and marker["instanceId"]==npc["levelRow"] and marker["distanceToLevel"]==0
        placements.append(dict(npc,stage=st["seq"]))
    routes=prior.native.SCHEMA.parents[3]/"modules/quest_execution/data/quest_progress_execution.jsonl.gz"
    line, ref=next((i,r) for i,r in enumerate(prior.native.records(routes),1) if r["quest_id"]==QUEST)
    assert ref["callback_source_hashes"]==[digest] and ref["official_server_progression_verified"] is False
    route = [(s["sequence"],s["interaction"],c["actor_id"]) for s in ref["steps"] for c in s["remaining_consumers"]
             if c.get("consumer")=="accept_or_reward_scene_dispatch"]
    assert route==[(0,"AcceptQuest",1013713),(255,"CompleteQuest",1016135)],route
    quest["trial"]=dict(order="INFERRED",source="TC Quest, Level, scene roles and R10 endpoint correlation",
        unverified=["scene order","native scene replies","travel","in-game completion"])
    # Use the existing opt-in trial loader. This object is never merged into the published catalog.
    assert quest["capabilities"]==["unverified-optional-quest"]
    quest["capabilities"]=[]
    quest["sceneSchema"]=2
    for st in quest["steps"]:
        st["scenesBlocked"]="requires the matching trial SceneDocs"
    docs=dict(schema=2,questId=QUEST,nativeId=quest["nativeId"],name=quest["name"],interactions=interactions)
    evidence=dict(quest=QUEST,minimumLevel=quest["level"],jobs=allowed,previous=quest["requirements"]["previous"],
                  placements=placements,r10Line=line,rawHash=digest,roleOrder=roles,live=False)
    return quest,docs,evidence


def make_patch():
    q,d,e=build()
    documents={"trial/67747.json":q,"trial/scenes/67747.json":d,"evidence.json":e}
    text={k:json.dumps(v,ensure_ascii=False,indent=2) for k,v in documents.items()}
    text["route.py"]=(HERE/"route.py").read_text(encoding="utf8")
    text["RelicGate.cs"]="""
using Reimagined.Runs;
using System.Linq;

public static class RelicGate
{
    static bool Eligible(int job) => job is JOBLIST;

    // Territory and placement must come from a resolved, current host conversation.
    public static bool Allow(QuestSnapshot s, string action, int npc, int zone, int instance, bool enabled=false)
    {
        if (!enabled || s.Completed.Contains(67747) || !s.Completed.Contains(67205)) return false;
        var active=s.Active.Where(e=>e.Quest==67747).ToArray();
        return action switch {
            "accept" => active.Length==0 && zone==478 && instance==5900430 && npc==1013713
                        && s.Level>=60 && Eligible(s.JobId),
            "complete" => active.Length==1 && zone==402 && instance==6084431 && npc==1016135
                          && active[0].Seq==255 && Eligible(active[0].AcceptJob),
            _ => false
        };
    }
}
""".strip().replace("JOBLIST"," or ".join(map(str,e["jobs"])))
    patch=HERE/"relic-route.patch"
    parts=[]
    for name,contents in text.items():
        path="tools/relic-scene-route/"+name
        lines=contents.rstrip().splitlines()
        parts.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                      f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]])
    patch.write_text("\n".join(parts)+"\n",encoding="utf8",newline="\n")
    return patch


if __name__=="__main__":
    print(make_patch().name)
