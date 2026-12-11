"""Build the Central Shroud Gungnir drill from its TC monster, action and status."""
from pathlib import Path
import json

from prepare_job_trials import CACHE, PROJECT
from prepare_story_battles import build_actor
from native_vfx import tmb
from build_job_trials import TABLES, read_sheet

ROUTE = "field-hunt.148.gungnir"
ABILITY = "field-action.786"
NATIVE = "chara/monster/m0159/obj/body/b0001/model/m0159b0001.mdl"
COMBAT_RECORD = "https://ffxivguide.akurosia.org/arr/central-shroud.html"
PLAYER_RECORD = "https://jp.finalfantasyxiv.com/lodestone/character/45386716/blog/5668463/"
OFFICIAL = "https://jp.finalfantasyxiv.com/blog/002983.html"
SCHEMA = PROJECT/"tools/job_audit/schemas"


def sources():
    model = read_sheet(TABLES, "BNpcBase", row_ids={1631}).rows[1631]
    name = read_sheet(TABLES, "BNpcName", row_ids={1858}).rows[1858]["Column0"]
    chara = read_sheet(TABLES, "ModelChara", row_ids={model["Column3"]}).rows[model["Column3"]]
    action = read_sheet(TABLES, "Action", SCHEMA, row_ids={786}).rows[786]
    status = read_sheet(TABLES, "Status", row_ids={13}).rows[13]
    assert (name,model["Column3"],chara["Column3"],chara["Column6"],chara["Column7"]) == ("神槍昆古尼爾",538,159,1,1)
    assert action["Name"] == "鬥氣波動" and (action["CastType"],action["EffectRange"],action["Cast100ms"]) == (5,20,0)
    assert (status["Column0"],status["Column1"],status["Column2"]) == ("束縛","無法自由移動",215003)
    return {"name":name, "routeId":ROUTE, "nativeLevelRange":[50,50],
            "model":{"nativeModelPath":NATIVE,"nativeMaterialVariant":chara["Column7"],"modelScale":model["Column0"],
                     "bnpcBase":1631,"bnpcName":1858,"modelChara":538},"source":PLAYER_RECORD},action


def definition():
    resident,action = sources()
    enemy_id = "field-gungnir.148"
    drill = {"x":8,"z":-4,"enemy":resident}
    return drill,{"dungeon":{"id":ROUTE,"minimumPermanentLevel":1,"requiredBossIds":[enemy_id],"clearCareerExperience":80},
        "sceneKey":"field-hunt","recommendedLevel":1,"bounds":{"halfWidth":14,"halfDepth":14},
        "actorSpawns":[{"x":0,"z":1},{"x":-2,"z":3},{"x":2,"z":3},{"x":0,"z":4}],
        "sourceReference":PLAYER_RECORD,"balanceNote":"手動開啟的單槍演練。原典為50級危命任務「上古鬥神——奧汀」。本作將波動縮為半徑5公尺並加入3秒預警，命中束縛5秒。",
        "stages":[{"id":ROUTE,"name":"神槍束縛演練","enemies":[{"id":enemy_id,"name":resident["name"],"isBoss":True,
            "position":{"x":0,"z":-2},"maxHealth":3000,"experienceReward":35,**resident["model"],"sourceReference":COMBAT_RECORD,
            "attacks":[{"id":ABILITY,"name":action["Name"],"sourceActionId":786,"shape":"circle","radius":5,"targetsPlayerPosition":False,
                        "telegraphSeconds":3,"damage":32,"recoverySeconds":6,"bindSeconds":5,"sourceBindStatusId":13}]}]}]}


def build_visual(source):
    resident,action = sources()
    casts = read_sheet(TABLES,"ActionCastTimeline",SCHEMA,row_ids={action["AnimationStart"]}).rows
    timelines = read_sheet(TABLES,"ActionTimeline",SCHEMA,row_ids={action["AnimationEnd"],0}).rows
    entry = {"questId":ROUTE,"bnpcBaseId":1631,**resident["model"],
             "actions":[{"id":786,"bossVisualActionId":786,"bindingId":ABILITY}]}
    # A pole fixed in the ground has static idle and death poses. Its real release clip moves three bones.
    key,binding = build_actor(source,entry,{786:action},casts,timelines,CACHE.parent/"field-hunts",("cbbm_id0","cbbm_ded"))
    timeline = "chara/action/"+timelines[action["AnimationEnd"]]["Key"]+".tmb"
    timeline_data=tmb(source.read(timeline))
    evidence = {"officialEvent":OFFICIAL,"firsthandFateReport":PLAYER_RECORD,"recordedEffects":COMBAT_RECORD,
        "territory":148,"bnpcBase":1631,"bnpcName":1858,"modelChara":538,"nativeModel":NATIVE,
        "nativeAction":{"id":786,"name":action["Name"],"nativeRadius":20,"castSeconds":0,"endTimelineId":action["AnimationEnd"],
                        "path":timeline,"sha256":timeline_data["sha256"],"timelineResources":[r.get("path") for r in timeline_data["entries"] if r.get("path")]},
        "nativeStatus":{"id":13,"name":"束縛","description":"無法自由移動","icon":215003,"observedRemainingSeconds":[2,5,10]},
        "practice":{"id":ROUTE,"unlockLevel":1,"originalEventLevel":50,"telegraphSeconds":3,"radius":5,"bindSeconds":5,
                    "placement":"中央林區原生地形內獨立教學站位；原FATE位置與完整奧汀戰未重建。"},
        "appearanceEvidence":"Local model/action families both m0159. Community B:0001631 to N:0001858 correspondence gives native material variant 1. Variant 2 also exists on BNpcBase 3382; original FATE packet BNpcBase not independently confirmed."}
    (PROJECT/"evidence/field-gungnir-source.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n","utf-8")
    return key,binding
