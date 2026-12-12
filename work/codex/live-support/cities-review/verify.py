"""Check the real trial definitions, including object interactions omitted by capability summaries."""
from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
source=HERE.parent/"cities"
sys.path.insert(0,str(source))
from verify import data,blob,dump,save,BASE


def objects(value):
    if isinstance(value,dict):
        if value.get("trigger")=="interact-eobj":
            yield [value["actorId"],value["headScene"],value["handsOverItems"]]
        for child in value.values():yield from objects(child)
    if isinstance(value,list):
        for child in value:yield from objects(child)


def main():
    raw=json.loads((source/"verified.json").read_text(encoding="utf8"))
    doc=(source/"live-batch.md").read_text(encoding="utf8")
    assert raw["base"]==BASE and len(raw["stations"])==30
    play={r["questId"]:r for r in data("playable")["quests"]}
    trials={r["questId"]:r for r in data("station-trial")["quests"]}
    accepted=[66104,66105,66106,65621,65659,65660,65644]
    intro=blob("work/original-client-run/intro_tour.py").decode("utf8").splitlines()[0]
    assert all(n in play and str(n) in intro for n in accepted)
    assert 65645 not in play and 65645 not in trials and "65645" not in intro
    assert "一定用存檔副本" in blob("work/e26/live/stations.md").decode("utf8")
    assert "試驗任務與冒險者入門兩個開關一起用，沒有做過工程檢查" in blob("work/e26/live/00-merged-checklist.md").decode("utf8")
    host=blob("work/original-client-run/station_flow.py").decode("utf8")
    assert "OF_QUEST_EOBJ" in host and "hand-over interaction needs OF_QUEST_ALLOW_HANDOVER=1" in host
    changes=[]
    for station in raw["stations"]:
        n=station["quest"]
        if station["state"]=="未列":
            assert n not in play and n not in trials
            continue
        entry=play[n] if n in play else data("trial/"+str(n))
        assert entry["questId"]==n
        refs=list(objects(entry))
        station["objectInteractions"]=refs
        if refs and "物件" not in station["flags"]:
            changes.append(n)
            old=station["flags"]
            station["flags"]=old.replace("敵人＋交付","敵人＋物件＋交付")
            assert doc.count(old)==1 and station["flags"]!=old
            doc=doc.replace(old,station["flags"])
        if any(need for _,_,need in refs):assert "交付" in station["flags"]
        if n==65938:
            assert [2001257,6,True] in refs and len({e[0] for e in refs})==5
    assert changes==[65938]
    raw.update(introListed=accepted,introUnlisted=[65645],trialWithIntro="OPEN",copyOnly=True)
    old="若從利姆薩首任開始，兩端另需"
    assert doc.count(old)==1
    doc=doc.replace(old,"利姆薩首任請獨立試驗，兩端需")
    doc=doc.replace("## 開關讀法","""## 試驗前先看

**試驗只用存檔副本。** 試驗任務的接取和完成都會寫入存檔。關閉試驗開關後，規則端不再識別這些任務。依據為 [stations.md](../../../e26/live/stations.md) 第 37、52 行。此次核對未接觸任何存檔。

利姆薩 65643 的試驗與入門開關同時啟用仍為 OPEN。單測首任時不沿用入門開關。不得假設同一次啟動可連到 65644。見[合併驗收清單](../../../e26/live/00-merged-checklist.md)第 88 行和[試驗紀錄](../../../../docs/original-client-play.md)第 3880 行。

## 開關讀法""")
    doc=doc.replace("入門前置擇一，65644、65645。","原生前置接受 65644 或 65645。目前只列入 65644。65645 不在正式與試驗名單，也沒有入門處理。下表從已確認完成 65644 的角色開始。")
    doc=doc.replace("另記場景 6 由誰觸發、是否進 90。","只看 K1 出現可不開物件。另驗 2001257 的場景 6 時，物件與交付均須開。記實際觸發者、是否進 90。")
    assert "入門前置擇一，65644" not in doc and "2001257 的場景 6" in doc
    assert all(doc.count("|"+str(r["quest"])+" ")==1 for r in raw["stations"])
    zone=json.loads(blob("data/original-client/travel/zone-lines.json"))["zoneLines"]
    def exits(src,dst):
        return [[v["exitInstanceId"],v["destPosition"] is not None] for v in zone
                 if v["territory"]==src and v["destTerritory"]==dst]
    checks=[(128,134,[]),(128,129,[[2210364,True],[2210368,True],[2210376,True]]),
            (129,134,[[3876614,True]]),(132,148,[[1317552,True],[4204868,False]]),
            (130,141,[[2377056,True]]),(130,140,[[2377075,True]])]
    for src,dst,expected in checks:
        assert exits(src,dst)==expected,(src,dst,exits(src,dst))
    raw["zoneLines"]=checks
    doc=doc.replace("130→141 看載入","130→141 記出口 2377056，看載入").replace("130→140 可操作","130→140 出口 2377075 後可操作")
    doc=doc.replace("132→148 邊界","132→148 的出口（1317552 有落點，4204868 缺落點）")
    assert doc.count("128→134")==2
    doc=doc.replace("128→134 ","走換區線時分記 128→129→134（後段出口 3876614），")
    assert "1003996 拒絕時應保留任務，同意才看淡出和 QB37 提示。" in doc
    doc=doc.replace("1003996 拒絕時應保留任務，同意才看淡出和 QB37 提示。",
                    "先確認 1003996 是否觸發場景 2 的 QB37 詢問。拒絕應返回，同意才觀察淡出。")
    doc=doc.replace("資料基準 6f32a13。","[換區線](../../../../data/original-client/travel/zone-lines.json)只代表資料候選，請記實際出口與是否恢復操作。參照 [QB37 場景分支](../battles/STATUS.md)。\n\n資料基準 6f32a13。")
    doc=doc.replace("## 第一場的起點","""[E26-enter](../../../e26/live/enter.md) 後續更新（dc3b8a6）另列開場與拒絕換區的工程試驗。若與該次診斷併測，另記 `OF_ZONELINE_RESCUE=1` 和實際生效的 `OF_OPENING_ENTER`（初始關閉）。兩者均非這 30 站的任務開關。診斷恢復與自然通過分開記。

## 第一場的起點""")
    save(HERE/"live-batch.md",doc)
    save(HERE/"verified.json",dump(raw))
    print(raw["counts"],"intro",len(accepted),"object switches corrected",changes)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
