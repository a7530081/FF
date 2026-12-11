"""Join local Taiwanese class/job, guild, job-unlock and NPC rows for the character guide."""
import json

from build_job_trials import PROJECT, SCHEMA, TABLES, fields, save
from local_excel import read_sheet


BATTLE = "https://www.ffxiv.com.tw/web/intro/guide/battle/"
TRADE = "https://www.ffxiv.com.tw/web/intro/guide/crafting_gathering/"
BEGINNER = "https://www.ffxiv.com.tw/web/intro/beginner/page01.html"
ADVANCES = {"GLA":["PLD"], "PGL":["MNK"], "MRD":["WAR"], "LNC":["DRG"], "ARC":["BRD"],
            "CNJ":["WHM"], "THM":["BLM"], "ACN":["SMN","SCH"], "ROG":["NIN"]}
ROLES = {"防護":"GLA MRD PLD WAR DRK GNB", "治療":"CNJ WHM SCH AST SGE",
         "近戰進攻":"PGL LNC ROG MNK DRG NIN SAM RPR VPR", "遠程物理進攻":"ARC BRD MCH DNC",
         "遠程魔法進攻":"THM ACN BLM SMN RDM PCT", "遠程魔法進攻（限定職業）":"BLU",
         "製作（能工巧匠）":"CRP BSM ARM GSM LTW WVR ALC CUL", "採集（大地使者）":"MIN BTN FSH"}
DESCRIPTIONS = {
    "GLA":"單手劍搭配盾牌，在敵人正面承受攻擊並吸引仇恨。成為騎士後，可用盾技保護隊友，再穿插神聖魔法。",
    "PGL":"用拳法近身交手，依身形調整下一招。轉為武僧後能積蓄鬥氣，以連續戰技打出必殺技。",
    "MRD":"用雙手斧同時牽制多名敵人。轉為戰士後可累積獸魂，消耗獸魂使出重擊，並用自我恢復撐住攻勢。",
    "LNC":"以長槍連擊攻擊近身敵人。成為龍騎士後可把跳躍攻擊與龍之力穿插到槍術之間。",
    "ARC":"拉弓遠射，在移動中維持攻勢。成為吟遊詩人後，可用戰歌支援全隊並強化自己的射擊。",
    "CNJ":"以幻術治癒隊友，空檔用土與風屬性魔法攻擊。轉為白魔道士後，擴充瞬發治療與全隊恢復手段。",
    "THM":"用火系魔法輸出，轉入冰系階段恢復魔力。成為黑魔道士後，火冰轉換延伸到更多強力詠唱。",
    "ACN":"以魔導書和寶石獸作戰。30 級後可分別取得召喚士與學者的靈魂水晶，兩者共用巴術士等級，分別擔任進攻與治療。",
    "ROG":"用雙刃近身連擊，也可隱遁接近敵人。轉為忍者後，結印的順序會決定施放哪一種忍術。",
    "PLD":"沿用劍盾，在近戰連擊之間施放神聖魔法。可用盾牌減傷，也能替隊友承受攻擊。",
    "WAR":"以巨斧連擊累積獸魂，換取大威力攻擊。受重擊時可自行恢復生命，維持敵人仇恨。",
    "DRK":"用雙手劍守住前線，分配魔力給暗黑攻擊與護盾，並以血量譜施展重擊。",
    "GNB":"用槍刃連擊填充晶壤，再消耗晶壤發動連段。要在攻擊間隙安排減傷，兼顧隊伍防護。",
    "WHM":"在強力直接治療、範圍恢復與攻擊魔法間切換。日後可消耗治癒百合瞬發治療，並累積攻擊機會。",
    "SCH":"由進攻轉為治療，召喚小仙女協助回復，提前用護盾和減傷抵擋重擊。與召喚士共用巴術士等級。",
    "AST":"以天球儀施放治療，抽取卡牌並分配給合適隊友。可提前布置延遲生效的群體恢復。",
    "SGE":"以心關指定一名隊員，讓部分攻擊魔法同時為他恢復體力。遇上大傷害時，可預先配置護盾與減傷。",
    "MNK":"切換身形銜接拳法，開啟脈輪並使用必殺技。貼近敵人時要把握連擊與強化時機。",
    "DRG":"在長槍連擊中穿插跳躍、突進與龍之力。跳躍是職業攻擊技能，施放時需留意接下來的站位。",
    "NIN":"以雙刃連擊累積資源，用不同順序結印施展火遁、雷遁等忍術，對付群敵或單一目標。",
    "SAM":"以刀法連擊收集雪、月、花三種閃，再透過居合術選擇持續傷害、範圍攻擊或單體重擊。",
    "RPR":"用鐮刀連擊累積靈魂，消耗靈魂召喚化身。80級起，絞決等戰技還會累積魂衣，讓你進入夜遊魂狀態連續攻擊。",
    "VPR":"在雙刀與合體雙刃間切換。前一招決定接下來可強化的連擊，高等級時可進入更快的連擊階段。",
    "BRD":"在移動中射擊，交替唱出戰歌並維持持續傷害。戰歌能強化隊伍，也會改變可穿插的射擊技能。",
    "MCH":"以槍械與機工兵器遠攻。控制熱量以集中連射，累積電量後可部署支援機械。",
    "DNC":"投擲舞刃並依亮起的舞步完成舞蹈，以終結技攻擊敵人並強化舞伴或整支隊伍。",
    "BLM":"在火階段集中輸出，在冰階段恢復魔力。提前安排瞬發法術和位移，能在躲避機制時維持攻勢。",
    "SMN":"運用不同召喚獸的元素魔法，把火、土、風階段和大型召喚連成輸出循環。與學者共用巴術士等級。",
    "RDM":"用連續詠唱交替施放短、長詠唱魔法，平衡黑白魔力，再近身發動魔法劍連擊。",
    "PCT":"先在畫布描繪生物、武器或風景，再將畫作具現為攻擊或輔助效果。需要在繪畫與輸出間安排時間。",
    "BLU":"觀察敵人施放招式並擊敗對方，有機會習得對應青魔法。可自行編排法術組合，參加內容受限定職業規則約束。",
    "CRP":"加工原木製成木材，再製作木製武器、工具與家具。製作時須兼顧耐久、進度和品質。",
    "BSM":"冶煉金屬、鍛造刀劍與工具。可把採掘師取得的礦石加工成多種職業需要的部件。",
    "ARM":"將金屬打造成甲片，製作重甲、盾牌及相關金屬部件。",
    "GSM":"加工貴金屬與寶石，製作戒指、項鍊、耳環等飾品。",
    "LTW":"把獸皮鞣製成皮革，再加工為皮甲、手套與靴子等裝備。",
    "WVR":"把纖維紡成線、織成布，再裁製布甲、便服及各式衣物。",
    "ALC":"調製藥品與試劑，也能製作魔導書。採集所得的原料可進一步加工成耗材。",
    "CUL":"把食材烹調成料理，供冒險者在一定時間內取得能力加成。",
    "MIN":"用採礦鎬或碎石錘在礦點收集礦石、石材與砂礫，供金屬與飾品製作使用。",
    "BTN":"用手斧或鐮刀從樹木及植被採集原木、纖維、果實與香草。",
    "FSH":"依水域與想釣的魚挑選釣餌，把握咬鉤時機收竿。不同水域和天候會影響漁獲。"}


def main():
    class_sheet=read_sheet(TABLES,"ClassJob")
    classes={i:fields(class_sheet,i) for i,row in class_sheet.rows.items() if row["Column1"]}
    starter_items=read_sheet(TABLES,"Item",row_ids={j[31] for j in classes.values() if j[1] in ADVANCES and j[1]!="ROG"})
    quests=read_sheet(TABLES,"Quest")
    by_name={r["Column0"]:i for i,r in quests.rows.items() if r["Column0"].startswith("如何加入")}
    catalog=json.loads((PROJECT/"data/jobs/job-quests.json").read_text("utf-8"))
    jobs={r["jobId"]:r for r in catalog["jobQuestIndex"]}
    role={code:label for label,codes in ROLES.items() for code in codes.split()}
    npc=read_sheet(TABLES,"ENpcResident",SCHEMA)
    layouts=read_sheet(TABLES,"Level",SCHEMA)
    territories=read_sheet(TABLES,"TerritoryType").rows
    names=read_sheet(TABLES,"PlaceName").rows
    entries=[]
    for class_id,j in classes.items():
        name,code=j[0],j[1]
        job=jobs.get(code)
        group="job" if job else "guild" if code=="ROG" else "starter" if code in ADVANCES else "trade"
        quest_id=job["questId"] if job else by_name["如何加入"+name+"行會"]
        q=fields(quests,quest_id)
        territory=layouts.rows[q[40]]["Territory"]
        district=names[territories[territory]["Column9"]]["Column0"]
        city=next(n for n in ("利姆薩・羅敏薩","烏爾達哈","格里達尼亞","伊修加爾德") if district.startswith(n))
        previous=job["sourcePreviousQuestIds"] if job else []
        inherited=job is not None and any(code in options for options in ADVANCES.values())
        required_level=q[4] if group=="job" else 1 if group=="starter" else 10
        first_level=required_level if inherited else j[45]
        required_quests=[{"id":i,"name":quests.rows[i]["Column0"]} for i in previous]
        if group=="starter":
            requires="原作可在建立角色時直接選擇。日後想兼修，可在開放兵裝系統後向行會登記。"
        elif group in ("trade","guild"):
            requires="完成起始戰鬥職業的 10 級職業任務，開放兵裝系統，再到當地行會登記。"
        elif inherited:
            parent=classes[job["classJobParent"]][0]
            final_class=next(v["name"] for v in required_quests if v["id"]!=66049)
            requires=f"{parent}達 30 級，完成職業任務《{final_class}》及主線《{quests.rows[66049]['Column0']}》。"
        else:
            requires=f"任一戰鬥職業達 {required_level} 級。"
            if code in ("MCH","DRK","AST"):
                required_quests.insert(0,{"id":65964,"name":quests.rows[65964]["Column0"]})
                requires+=f"完成主線《{required_quests[0]['name']}》以進入伊修加爾德，再完成《{required_quests[1]['name']}》。"
            elif code=="BLU":
                requires+=f"完成主線《{required_quests[0]['name']}》。"
        if job:
            # Use the English internal class identifier; the TC physical layout stores it after the plural marker.
            slug=class_sheet.rows[class_id]["Column4"].replace(" ","").lower()
            source=BATTLE+slug+"/"
        else:
            source=TRADE if group=="trade" else BEGINNER
        issuer=npc.rows[q[39]]["Singular"]
        entries.append({"id":code,"name":name,"group":group,"role":role[code],"city":city,"level":first_level,
            "requiredLevel":required_level,"inheritsBaseLevel":inherited,"requires":requires,"changes":DESCRIPTIONS[code],
            "advancesTo":ADVANCES.get(code,[]),"iconId":62100+class_id,"questId":quest_id,"questName":q[0],
            "npc":issuer,"territoryName":district,"sourceUrl":source,"prerequisiteQuests":required_quests,
            "sourceClassJobId":class_id,"issuerId":q[39],"issuerLevelId":q[40],"territoryId":territory})
        if group=="starter":
            item=fields(starter_items,j[31])
            entries[-1].update(starterItemId=j[31],starterItemName=item[9],starterItemIcon=item[10])
    assert len(entries)==42 and [sum(r["group"]==g for r in entries) for g in ("starter","guild","job","trade")]==[8,1,22,11]
    assert len({r["id"] for r in entries})==42 and all(r["npc"] and r["level"]>0 for r in entries)
    save(PROJECT/"config/jobs/creation-guide.json",{"entries":entries,"sources":[BEGINNER,BATTLE,TRADE],
        "scope":"台服原作職業選擇、職能及任務資格。單機版已開放的操作由伺服器職業目錄決定。"})
    print("42 TC jobs: 8 starter, 1 guild, 22 jobs and 11 trades")


if __name__=="__main__":
    main()
