"""Prepare the three TC starter fields, their resident wildlife and normal material drops."""
from pathlib import Path
import argparse
from copy import deepcopy
import json
import math
import sys

from prepare_job_trials import CACHE, DOTNET, ENGINE, PROJECT, Source, attach_rivers, enemy, field, run, write_json
from pack_job_landscape import pack
sys.path.insert(0,str(PROJECT/"tools/job_audit"))
from build_job_trials import TABLES, fields, read_sheet, SCHEMA
import field_gungnir

SQPACK = Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack")
SOURCE = "https://eu.finalfantasyxiv.com/lodestone/playguide/db/npc/enemy/2423dee6b52/"
ZONES = {134:("limsa","中央拉諾西亞",25.5,17),140:("uldah","西薩納蘭",26,24),148:("gridania","黑衣森林中央林區",24.7,18.6)}
RESIDENTS = {
    134:(347,417,"Rat","13d99d2fa59",{5291:"328ed8bc10d"}),
    140:(351,262,"Marmot","1adfb316681",{5291:"328ed8bc10d",4758:"c3da69b624c"}),
    148:(37,37,"Squirrel","3603e418085",{5291:"328ed8bc10d"}),
}
DATABASE = "https://eu.finalfantasyxiv.com/lodestone/playguide/db/"


def resident_model(base_id, name_id):
    creature = read_sheet(TABLES,"BNpcBase",row_ids={base_id}).rows[base_id]
    model = read_sheet(TABLES,"ModelChara",row_ids={creature["Column3"]}).rows[creature["Column3"]]
    name = read_sheet(TABLES,"BNpcName",row_ids={name_id}).rows[name_id]["Column0"]
    f,b = f"m{model['Column3']:04}",f"b{model['Column6']:04}"
    return name,{"nativeModelPath":f"chara/monster/{f}/obj/body/{b}/model/{f}{b}.mdl","nativeMaterialVariant":model["Column7"] or 1,
                 "modelScale":creature["Column0"],"bnpcBase":base_id,"bnpcName":name_id,"modelChara":creature["Column3"]}


def horde(zone):
    route = zone["hordeRouteId"]
    positions = [(0,-6.5),(-5.8,2.8),(6,3.5),(-4.4,-5.2),(4.8,-5),(0.6,7.2),(-6.2,-1)]
    stages = []
    for wave, count in enumerate((3,5,7),1):
        enemies = []
        for index,(x,z) in enumerate(positions[:count]):
            species = zone["encounters"][(index+wave)%2]
            leader = wave==3 and index==count-1
            enemies.append({**species["model"],"id":f"{route}.w{wave}.{index+1}","name":species["name"],
                "isBoss":False,"position":{"x":x,"z":z},"maxHealth":460 if leader else 220+20*wave,
                "pursuitSpeed":1.55+0.14*(index%4),"meleeReach":1.15,
                "experienceReward":35 if leader else 24,"sourceReference":species["source"],
                "attacks":[{"id":"field-nip","shape":"circle","radius":1.85,"targetsPlayerPosition":False,"telegraphSeconds":1.65+0.15*index,
                    "recoverySeconds":4.5+0.25*index,"damage":10 if leader else 3+wave}]})
        stages.append({"id":f"{route}.wave{wave}","name":f"{zone['name']} · 第{wave}波","recommendedRunLevel":wave,"enemies":enemies})
    return {"dungeon":{"id":route,"minimumPermanentLevel":1,"requiredBossIds":[s["id"] for s in stages],"clearCareerExperience":150},
        "sceneKey":"field-horde","recommendedLevel":1,"bounds":{"halfWidth":14,"halfDepth":14},
        "actorSpawns":[{"x":0,"z":1},{"x":-1,"z":1},{"x":1,"z":1},{"x":0,"z":2}],
        "balanceNote":"本作原創三波圍攻，使用此區的原生物種。殲滅整波才能推進，末波強化個體沿用原物種。","stages":stages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part",choices=["config","field","pack","actor"])
    parser.add_argument("--zone",type=int)
    args = parser.parse_args()
    root = CACHE.parent / "field-hunts"
    terr = read_sheet(TABLES,"TerritoryType",row_ids=set(ZONES))
    name,visual = resident_model(49,49)
    if args.zone and args.part not in ("field","pack"):
        parser.error("--zone applies only to field conversion")
    def pack_field(territory):
        cache=root/str(territory)
        attach_rivers(SQPACK,cache)
        pack(cache,SQPACK,PROJECT,DOTNET,ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe",run,
             output_name="field",texture_limit=None)
    if args.part=="pack":
        for territory in ZONES:
            if not args.zone or args.zone==territory:
                pack_field(territory)
        return
    if args.part=="actor":
        source = Source(SQPACK)
        models = [visual]+[resident_model(base,ename)[1] for base,ename,*_ in RESIDENTS.values()]
        bindings=dict(enemy(source,model,field_locomotion=True) for model in models)
        key,binding=field_gungnir.build_visual(source)
        bindings[key]=binding
        write_json(root/"enemies.json",bindings)
        return
    levels=read_sheet(TABLES,"Level",SCHEMA).rows
    zones, routes=[],[]
    for territory,(city,title,mx,mz) in ZONES.items():
        if args.zone and args.zone!=territory: continue
        x,z=((a-21.5)*2048/41 for a in (mx,mz))
        nearby=[(math.hypot(l["X"]-x,l["Z"]-z),rid,l) for rid,l in levels.items() if l["Territory"]==territory and l["Type"] in [8,9,43]]
        _,rid,anchor=min(nearby,key=lambda t:t[0])
        spec={"questId":territory,"territoryBg":"bg/"+fields(terr,territory)[1],"center":[x,anchor["Y"],z],"levelRow":rid,
              "halfWidth":16,"outdoors":True,"objectRadius":34}
        if args.part=="field":
            field(SQPACK,spec,root)
            pack_field(territory)
            continue
        route=f"field-hunt.{territory}"
        target=f"field-ladybug.{territory}"
        zones.append({"id":territory,"cityId":city,"name":title,"halfWidth":15,"routeId":route,"species":name,
                      "source":SOURCE,"model":visual,"sourceRegion":spec,"nativeLevelRange":[1,4]})
        native_enemy={"id":target,"name":name,"maxHealth":95,"experienceReward":32,"isBoss":True,
                      "position":{"x":0,"z":-2},**visual,
                      "attacks":[{"id":"field-nip","shape":"circle","telegraphSeconds":1.6,"radius":1.5,"damage":12,"recoverySeconds":3.0}]}
        routes.append({"dungeon":{"id":route,"minimumPermanentLevel":1,"requiredBossIds":[target],"clearCareerExperience":95},
                       "sceneKey":"field-hunt","recommendedLevel":1,"bounds":{"halfWidth":14,"halfDepth":14},
                       "actorSpawns":[{"x":0,"z":1}],"stages":[{"id":route,"name":title+" · "+name,"enemies":[native_enemy]}]})
        base,ename,family,ref,drops=RESIDENTS[territory]
        family_names=json.loads((root.parent/"field-sources/npc-name-links.json").read_text("utf-8"))
        assert family_names[f"B:{base:07}"]==family
        other,model=resident_model(base,ename)
        route2=f"{route}.{base}"
        source=DATABASE+"npc/enemy/"+ref+"/"
        items=read_sheet(TABLES,"Item",row_ids=set(drops))
        materials=[{"id":f"item.{i}","sourceItemId":i,"name":fields(items,i)[9],"iconId":fields(items,i)[10],
                    "source":DATABASE+"item/"+doc+"/"} for i,doc in drops.items()]
        zones[-1]["encounters"]=[{"name":name,"model":visual,"routeId":route,"source":SOURCE,"nativeLevelRange":[1,4]},
            {"name":other,"model":model,"routeId":route2,"source":source,"nativeLevelRange":[1,2],"family":family,"drops":materials}]
        hunt=deepcopy(routes[-1])
        eid=f"field-wildlife.{territory}.{base}"
        hunt["dungeon"].update(id=route2,requiredBossIds=[eid])
        hunt["stages"][0].update(id=route2,name=title+" · "+other)
        hunt["stages"][0]["enemies"][0].update(id=eid,name=other,**model)
        hunt["adventure"]={"routeName":other,"reference":{"name":other,"entryLevel":1,"syncLevel":2,"sourceUrl":source},
            "equipment":[],"materials":materials,"drops":[{"enemyId":eid,"loot":{"itemId":m["id"],"quantity":1,"equipment":False},
            "chancePerThousand":1000 if m["sourceItemId"]==5291 else 500} for m in materials],
            "description":"原始棲息地與掉落種類參照官方圖鑑。本作每次狩獵可取得一張皮，栗鼠肉另有一半機會獲得。"}
        routes.append(hunt)
        zones[-1]["hordeRouteId"]=f"field-horde.{territory}"
        routes.append(horde(zones[-1]))
        if territory==148:
            drill,drill_route=field_gungnir.definition()
            zones[-1]["practice"]=drill
            routes.append(drill_route)
    if args.part=="config":
        write_json(PROJECT/"config/travel/fields.json",zones)
        write_json(PROJECT/"config/travel/field-hunts.json",routes)


if __name__ == "__main__": main()
