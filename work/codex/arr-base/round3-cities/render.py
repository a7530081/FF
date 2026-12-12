"""Render the three first-session checklists from the local TC intro and quest records."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
ARR=HERE.parent
ROOT=ARR.parents[2]
read=lambda p:json.loads(p.read_bytes())
def main():
    qdir=ROOT/'data/original-client/quests'
    intro={r['questId']:r for r in read(qdir/'intro-tour.json')['quests']}
    defs={r['questId']:r for r in read(qdir/'definitions-e25d.json')['quests']}
    routes=read(ARR/'roadmap.json')['route_stations']
    p=ARR/'live-batch.md'
    previous=p.read_text(encoding='utf-8-sig')
    body=previous[previous.index('## 第一場實機建議走的 20 項'):] if '## 第一場實機建議走的 20 項' in previous else previous[previous.index('## 利姆薩後續的 20 個場景觀察'):].replace('## 利姆薩後續的 20 個場景觀察','## 第一場實機建議走的 20 項',1)
    title=['# 台服實機批次','','## 三城第一場','','三份各自從合法起始職的新角色開始。一份清單只走一城。每項括號沿用下列開關組；記錄同一 build、兩端開關、任務階段及失敗步驟。若當前 build 缺該入口，記錄缺口並保留 OPEN。','',
        '- **開場**：OF_OPENING=1、OF_SCENES_NEW=1。','- **入門**：開場組及 OF_QUEST_INTRO=1。七個變體使用的實作讀此開關；規格原擬的 OF_QUEST_TRIAL_CAPS=attune 不能代替。','- **海都首任**：開場組及 OF_QUEST_TRIAL=65643。自然驗收不用 OF_SCENE_PROBE；另行試播只驗畫面。','- **離場對照**：入門組及 OF_OPENING_EXIT=1，用於專測 EventFinish 後到達點；正常基線和此變體分開記錄。首次交付維持 OF_QUEST_INTRO_TRADE_AID 關閉。','']
    for city,label,branch,job in [('limsa','利姆薩・羅敏薩',65644,'斧術士'),('gridania','格里達尼亞',65621,'槍術士'),('uldah','烏爾達哈',66104,'劍術士')]:
        route=routes[city]; first=route[0]['quests'][0]; third=route[2]['quests'][0]
        i=intro[branch]; f=defs[first]
        assert branch in route[1]['quests'] and i['city']==city and i['issuer']['territoryId']==f['issuer']['territoryId']
        en=i['issuer']; end=i['receiver']; a=i['aetheryte']; g=i['guild']; m=i['merchant']; item=i['item']; scenes=i['scenes']
        sw='海都首任' if city=='limsa' else '開場'
        title.extend(['### '+label+'・'+job,''])
        checks=[('開場',f"登入後核對起始區 {en['territoryId']} 與原始職業 {job}；看到角色可移動再接任務。"),
            (sw,f"向 {f['issuer']['name']}（{f['issuer']['enpcBaseId']}）接 {first}「{f['name']}」，記錄接受與手冊更新。")]
        if city=='limsa':
            checks.extend([(sw,'在階段 1 找古雷海法爾 1002732，先拒絕搭乘再重談。記錄場景、回傳值與原階段。'),(sw,'同意搭乘後觀察升降梯、場景 11 與巴德龍；記錄實際發動者。場景 5、13 的畫面相同，僅以畫面無法定序。')])
        checks.extend([(sw,f"向 {f['receiver']['name']}（{f['receiver']['enpcBaseId']}）回報。核對 {first} 完成與下一個任務標記。"),
            ('入門',f"向 {en['name']}（{en['enpcBaseId']}）接 {branch}。確認場景 {scenes['offer']} 接 {scenes['accept']}，完成前不應出現新城互動。"),
            ('入門',f"等接取事件結束，從 {en['territoryId']} 進 {end['territoryId']}，確認有畫面、角色可操作、手冊為階段 1。異常時另以離場對照組重測。"),
            ('入門',f"在區域 {a['territoryId']} 調和乙太之光 {a['aetheryteId']}（實例 {a['instanceId']}），記下 handler、{a['counter']} 與其他兩項。"),
            ('入門',"再次互動同一乙太之光，核對其他目標仍待完成。"),
            ('入門',f"到 {g['territoryId']} 找 {g['name']}（{g['enpcBaseId']}）。記下對話與 {g['counter']} 變動。"),
            ('入門',f"到 {m['territoryId']} 找 {m['name']}（{m['enpcBaseId']}）。交付視窗先取消，核對 {m['counter']} 與任務物品狀態。"),
            ('入門',f"再交物品 {item['eventItemId']}，記錄場景 {scenes['trade']} 的回傳、物品與 {m['counter']}。若要用輔助才能繼續，該項保留 OPEN。"),
            ('入門',"三項完成後核對階段是否剛好進到 255；記錄 UI 三個目標與獎勵前狀態。"),
            ('入門',f"在 {end['territoryId']} 找 {end['name']}（{end['enpcBaseId']}）回報，核對場景 {scenes['report']}、任務完成及獎勵。"),
            ('入門',f"核對第三站 {third} 的任務標記；重談前任務不得再次發獎，記下接下一站前的狀態。")])
        if city=='gridania':checks.append(('入門','回報者 1000100 若不可見，記錄區域與實例清單。另行測試伺服器生成時再區分原生放置與重複 NPC。'))
        for n,(switch,task) in enumerate(checks,1):
            title.append(f'{n}. 【{switch}】{task}')
        title.append('')
    title+=['任務及目標依據為本機 intro-tour.json、definitions-e25d.json 與 roadmap.json。海都首任與入門開關來自 Claude 工作副本的 quest_trial／intro_tour；正式驗收需確認使用同一版。','']
    p.write_text('\n'.join(title)+body.replace('## 第一場實機建議走的 20 項','## 利姆薩後續的 20 個場景觀察',1),encoding='utf-8')
    assert all('【'+n+'】' in p.read_text(encoding='utf8') for n in ('入門','開場','海都首任'))
if __name__=='__main__':main()
