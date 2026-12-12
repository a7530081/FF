from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"targets"))
from replay import BASE,blob,dump,save
def data(f):return json.loads(blob("data/original-client/quests/"+f+".json"))
notes={
66131:("第一場到 3 級，本件 4 級。","先記錄未達等級的拒絕，4 級再接。130→141 看載入、可移動、場景 1 與一次發獎。"),
66207:("未列。無三人逐筆交付保證。","依序找 1004599–601，各交 2000463 ×1。取消與重談不可算新人，三人齊再驗回報。"),
66086:("未列。A10 場景 2 的淡出有分支。","1003996 拒絕時應保留任務，同意才看淡出和 QB37 提示。2001853 不可選。"),
65839:("兩次交易的實際物品及取消未驗。","場景 1 交 2000199，4 交 2000238。分別記取消、交出、回傳和是否播放下一場。"),
69388:("上一件兩次交付尚未實測。","和 1001447 交談，看場景 2 後才到 255，再看場景 3 完成。"),
65843:("未列。A12 原始擊殺無計數，B5 只能隔離。","先看 2000268 放置成功，再看三個不同實體死亡與 AL。不能用載入成功代替。"),
65856:("未列。A11 一次 HandOver 可能提早完成。","1002948–51 每人收 2000239 ×1，AH 到 4。另記 1002955、1002952 與 QB18 提示順序。"),
66159:("依賴尚未接通的 65856。","等回報事件結束後再接，核對 130→140 可操作、場景 2 與手冊更新。"),
65864:("有隱含交付，能力清單未標。","1002061 在場景 1 交 2000368 ×1，取消不得進 2，重談後才確認領獎。"),
66039:("未列。A13 待辦 2 與回呼 3 衝突。","逐次記 3952090、3952281、3952286 與 AH，場景 10 要 2000369 ×3。兩次時不得預判。"),
65564:("入門與出城未在本城實測。","記錄繆恩受理、132→148 邊界、解除事件模式與加爾弗里德場景 1。"),
65737:("發起與交件同人，未驗前後次序。","同人第二次交談確認 255，場景 1 後僅發一次獎，重談看下一任務。"),
65981:("未列。A2 兩把劍和 QB11 之間未證派送。","記第一把 3802075 場景 3、拒絕與同意、第二把 4202446 的出現時點。9 交 2000229 ×1。"),
69390:("隱含交付與取得尚未驗證。","沙蚤 ×3 看 BH 逐次變化，場景 2 交 2003025 ×3，取消不進 3。"),
65711:("未列。A3 缺四物件實際互動。","依序及反序各試，2000141 記 AL、147 和 148 各記 BH、149 記 BL。重複調查同件不得再計。"),
69391:("未列。A4 雖無封閉能力，混合目標未接線。","蛋 1450121 記 AL，敵名列 120 三次記 BH。分開記順序，場景 5 交 2003026 ×1。"),
65665:("未列。A5 五人及 QB15 起點待確認。","分記 1000512–516 五人，重談不累加。1000740 的 18、19 後記當下階段有無轉 4。"),
65712:("前一場真實勝利未驗。","回到 132 交件後看新標記，148 找凱夏，場景 1 結束後應可行動。"),
65912:("野外歸屬與重複記分未實測。","先找 1000748，擊倒盧恩族搗亂者四次。記 AL 和第三、第四隻之間的階段變動。"),
65913:("試驗。A17 找不到交付指令。","四個調查點 2000748–51 每個一次，重複點擊不重算。看場景 5 是否另開交易，記原始結果。"),
65998:("升降梯與入門變體未全驗。","128→134 換區後確認可操作，場景 2 交件。記入門實際編號，不要求另一變體也完成。"),
65999:("接取人與回報人相同。","分辨接取與回報兩次對話，場景 1 結束後核對 66079 標記。"),
66079:("試驗僅提示。A1 QB35 無真實戰鬥，場景 4 尚缺。","2001582／4081044 點擊後記提示與返回，選是預期遭拒且不進 255。另驗時看 5 交匕首後是否到 6。"),
66001:("五人交談的扁平場景空，且需上一件完成。","1002635–39 分別記一次 AL，先重談一人，確認不重算，五人齊再看場景 6。"),
66002:("未列。A8 三人場景映射衝突。","表情 12 對 1002640，逐人記 1002641–43 和 AL。分開記敵人與調查成功，33 和 36 分兩次交易。"),
66003:("試驗。A16 三處只有圖層實例。","先和 1002629 交談，再查 3929266–68，AH 至 3。確認場景 5 的黑土 ×3 與 94 是否相連。"),
66004:("A15 目前合計 2 即前進，台服指向 3。","交替擊倒 421、418，記第二、三次的 AL 和 BH。轉段後看 AL 歸零，取消交易不得完成。"),
66005:("未列。A9 第三段數量衝突，QB29 起點未證。","1002646 第一次後記 AL、段號，分看 1002648 的 17／19 與 1002647 的 26，回報 128。"),
65933:("依賴 66005 的回城與報酬。","128→134 看是否落到可行動位置，維爾克里特場景 2 後檢查新標記。"),
65938:("試驗。B4 一進段即生成屬改編。","先記 3927183 出現是否早於五物件，識別同名野怪。另記場景 6 由誰觸發、是否進 90。")
}
def main():
    defs={q["questId"]:q for q in data("definitions-e25d")["quests"]}
    play={q["questId"]:q for q in data("playable")["quests"]}
    trials={q["questId"]:q for q in data("station-trial")["quests"]}
    routes=data("msq-arr")["routes"]
    doc=blob("docs/original-client-play.md").decode("utf8").split("## E26-live1")[-1]
    assert all(v in doc for v in ("66130","travel evtalk","66104","Lv2→3","0xC02","[]","[1]"))
    cmd=blob("Play-Trial.cmd")
    assert all(s.encode() in cmd for s in ("OF_OPENING=1","OF_SCENES_NEW=1","OF_QUEST_INTRO=1","OF_QUEST_CUTSCENE_FLAGS=0","OF_QUEST_SCENE_FLAGS=1"))
    assert "OF_QUEST_ALLOW_HANDOVER" in blob("work/original-client-run/event_flow.py").decode("utf8")
    caps={"eobj-interact":"物件","event-enemies":"敵人","emote":"表情","quest-battle":"提示","hand-over":"交付"}
    hidden={66079,65981,69390,69391,66002,65839,65864,66039,66003,65938}
    rows=[]
    lines=[(HERE/"intro.md.in").read_text(encoding="utf8").strip()]
    for city,title in [("uldah","烏爾達哈"),("gridania","格里達尼亞"),("limsa","利姆薩・羅敏薩")]:
        seq=routes[city]
        start=1
        while defs[seq[start]]["name"]=="冒險者入門":start+=1
        variants=seq[1:start]
        tasks=seq[start:start+10]
        assert defs[tasks[0]]["requirements"]["previous"]==variants and defs[tasks[0]]["requirements"]["previousJoin"]=="any"
        assert defs[tasks[0]]["level"]==4
        lines+=["","## "+title,"","入門前置擇一，"+"、".join(map(str,variants))+"。","","|站|任務與等級|地點與角色|開關|已知缺口|觀察點|","|---:|---|---|---|---|---|"]
        for i,n in enumerate(tasks):
            d=defs[n]
            if i:assert d["requirements"]["previous"]==[tasks[i-1]]
            flags=[v for k,v in caps.items() if k in d["capabilities"]]
            if n in hidden and "交付" not in flags:flags.append("交付")
            if n==69391:flags.append("物件")
            if n in trials:
                item=trials[n]
                assert item["listed"]==(n in play)
                assert set(item["switches"])=={data("station-trial")["capabilitySwitch"][k] for k in item["closed"]}
                if n not in play:
                    assert data("trial/"+str(n))["questId"]==n
                    flags.insert(0,"試驗 "+str(n))
            state="列入" if n in play else "試驗" if n in trials else "未列"
            when="＋".join(flags) or "常規"
            if state=="未列":when="未列（"+when+"）"
            if n in (66079,65981,66086,65665,65856,66005):
                qb=next(s["questBattleId"] for s in d["steps"] if s["type"]=="quest-battle")
                assert "QB"+str(qb) in "".join(notes[n])
            left,right=d["issuer"],d["receiver"]
            who=f'{left["territoryId"]} {left["name"]} → {right["territoryId"]} {right["name"]}'
            gap,watch=notes[n]
            lines.append(f'|{i+1}|{n} {d["name"]}（{d["level"]}）|{who}|{when}|{gap}|{watch}|')
            rows.append(dict(city=city,station=i+1,quest=n,state=state,flags=when,live=False))
    assert len(rows)==len(notes)==len({s["quest"] for s in rows})==30
    counts={s:sum(r["state"]==s for r in rows) for s in ["列入","試驗","未列"]}
    assert list(counts.values())==[16,3,11]
    lines+=["","資料基準 6f32a13。16 件已在 playable（含僅試驗提示的 66079）、3 件需另裝入試驗名單、11 件未列。見[逐項證據](../STATUS.md)、[名單條件](../../../e26/live/stations.md)及[機讀清單](verified.json)。"]
    save(HERE/"live-batch.md","\n".join(lines)+"\n")
    save(HERE/"verified.json",dump(dict(base=BASE,counts=counts,stations=rows)))
    print(counts)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
