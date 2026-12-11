"""Audit Heavensward field-flight requirements directly against bounded local TC sheets."""
from pathlib import Path
import json
import sys
from collections import Counter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
NATIVE=ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd"
sys.path.insert(0,str(ROOT/"tools/job_audit"))
from local_excel import read_sheet

def read(name,ids):
    ans=read_sheet(NATIVE,name,row_ids=set(ids)).rows
    if set(ans)!=set(ids):
        raise ValueError((name,set(ids)-set(ans)))
    return ans

def main():
    cfg=json.loads((ROOT/"config/travel/flight.json").read_bytes())["groups"]
    configured={row["id"]:row for row in cfg}
    territories=read("TerritoryType",range(397,403))
    names=read("PlaceName",[r["Column9"] for r in territories.values()])
    groups=read("AetherCurrentCompFlgSet",[r["Column25"] for r in territories.values()])
    ids=[r[f"Column{i}"] for r in groups.values() for i in range(1,16) if r[f"Column{i}"]]
    assert len(ids)==len(set(ids))
    currents=read("AetherCurrent",ids)
    qids={r["Column0"] for r in currents.values() if r["Column0"]}
    quests=read("Quest",qids)
    msq={r["id"] for r in json.loads((HERE/"routes/main.json").read_bytes())}
    ground=[c for group in groups for c in configured[group]["currents"] if "eObjId" in c]
    objs=read("EObj",{c["eObjId"] for c in ground})
    levels=read("Level",{c["levelId"] for c in ground})
    totals=Counter()
    rows=[]
    for tid,t in sorted(territories.items()):
        group=t["Column25"]
        assert t["Column22"]==1 and groups[group]["Column0"]==tid
        catalog=configured[group]
        by_id={r["id"]:r for r in catalog["currents"]}
        name=names[t["Column9"]]["Column0"]
        assert any(x=={"id":tid,"name":name,"exVersion":1} for x in catalog["territories"])
        slots=[]
        for slot in range(1,16):
            current=groups[group][f"Column{slot}"]
            if not current:
                slots.append({"slot":slot,"id":0,"kind":"empty"})
                totals["empty"]+=1
                continue
            quest=currents[current]["Column0"]
            out={"slot":slot,"id":current,"questId":quest}
            c=by_id[current]
            if quest:
                assert c["questId"]==quest and c["questName"]==quests[quest]["Column0"]
                out.update(kind="quest",questName=c["questName"],scenario=quest in msq)
                totals["quest"]+=1
            else:
                obj=c["eObjId"]; level=c["levelId"]
                assert objs[obj]["Column0"]==current and levels[level]["Column5"]==obj and levels[level]["Column8"]==tid
                assert all(abs(levels[level][f"Column{i}"]-c["position"][i])<0.001 for i in range(3))
                out.update(kind="ground",eObjId=obj,levelId=level,position=c["position"])
                totals["ground"]+=1
            slots.append(out)
        assert set(by_id)=={s["id"] for s in slots if s["id"]}
        rows.append({"territory":tid,"name":name,"placeName":t["Column9"],"set":group,"slotKinds":dict(Counter(r["kind"] for r in slots)),"slots":slots})
    payload={"scope":"TC 六個蒼天原野；僅靜態核對","counts":dict(totals),"territories":rows,
        "fieldConvention":"tools/job_audit/local_excel.py 以實體欄序命名。TerritoryType.Column25 指集合；集合 Column0 指所屬區，Column1–15 是風脈列；AetherCurrent.Column0 指 Quest。",
        "sentinels":{"setSlotZero":"未使用槽，不計入總數，也不讀取 AetherCurrent/0。","currentQuestZero":"有效風脈的任務欄為 0，按野外調和點計；已另核 EObj.Data、Level.Object、當區 Level 及位置。"},
        "existing":[{"file":"tools/job_audit/build_flight_regions.py:28","fact":"離線生成器利用原生表號、任務與野外位置生成 config/travel/flight.json。"},
            {"file":"src/Reimagined.Server/FieldFlight.cs:39","fact":"自建世界依 AttunedAetherCurrentIds 或 MainScenario.CompletedQuestIds／JobQuests 完成狀態計數；全部達標才解鎖。一般支線是否寫入被讀取的完成集合需另驗。"},
            {"file":"src/Reimagined.Server/FieldTravel.cs:172","fact":"自建場景起飛路徑檢查該區 Progress.Unlocked。"},
            {"file":"src/Reimagined.Runs/RunService.cs:189","fact":"AttuneFieldCurrent 持久化已調和的風脈 ID。"},
            {"file":"src/Reimagined.Runs/RunService.Travel.cs:252","fact":"原版前端的 FlightSync 走 FlightUnlock.Apply 與 FlightZones；ClientTravel.cs:165 用既有 milestone 或顯式開放，未在此入口逐筆計算本表的任務／野外條件。"}],
        "open":"沒有實測原版端風脈介面、野外互動、各區任務結算或全部完成後的起飛。"}
    (HERE/"flight.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(dict(totals),[(r["territory"],r["slotKinds"]) for r in rows])
if __name__=="__main__":main()
