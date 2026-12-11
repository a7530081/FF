"""Render the checked table measurements and classify capabilities for solo play."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROWS=json.loads((HERE/'systems.json').read_bytes())
PACK={'shops','teleport','mounts','crafting','gathering','repair'}
DEPS={'shops':'物品、金錢、背包交易','teleport':'角色位置、金錢、已共鳴點','mounts':'任務解鎖、角色所在地',
      'crafting':'配方、物品、職業與交易','gathering':'點位、職業、物品入包','repair':'裝備實例、貨幣、材料',
      'market':'物品與金錢託管','mail':'物品託管、角色識別','housing':'土地目錄、地區、物品與獨占操作',
      'loot':'擊殺結果、場次與物品入包','fishing':'環境、魚餌及背包','loot':'遭遇結算、物品欄',
      'weather':'區域天氣率與遊戲時間','emotes':'角色目標、任務狀態','achievement':'角色事件與獎勵'}
CAVEATS={'mail':'DeliveryQuest 是配送任務資料，不能據此建立郵件格式。',
         'market':'ItemSearchCategory 支持分類，掛單與撮合尚缺證據。',
         'repair':'ItemRepairPrice 的欄位名稱未解析，不能僅從表值推出修理費率。',
         'lottery':'LotteryExchangeShop 是兌換資料；彩券獎金及分布另待證。',
         'mahjong':'GoldSaucerContent 可供查內容入口，沒有對局規則。',
         'housing':'土地表能描述地塊，本身未提供角色所有權或實例建立事件。',
         'emotes':'現有動作回送已有測試，帶 NPC 目標的任務計分仍 OPEN。',
         'shops':'一般 GilShop 與 SpecialShop 分別驗收，後者涉及多貨幣及物品條件。'}
summary=['# 單機系統與離線開發順序','','|系統|單人價值／離線程度|專案現況|最低驗收|','|---|---|---|---|']
details=[]
for r in ROWS:
    slug=r['slug']
    summary.append(f"|{r['system']}|{r['priority']}／{r['offline']}|{r['sourceStatus']}|{r['minimum']}|")
    gold='金蝶' in r['system']
    cost=('3–6','2–4') if slug in ('housing','crafting','market','fishing') or gold else ('1–3','1–3')
    reason='主線旅行、補給或裝備循環會反覆使用' if slug in PACK else ('單人可重複遊玩，需獨立場次狀態' if gold else '單人收藏、成長或生活需求')
    weight='已有可校核的目錄、規則或純狀態機' if r['offline']>=4 else ('能核對資料，但結算流程需觀察' if r['offline']==3 else '輸入時機、互動或對手行為缺少本機實錄')
    details+=['',f"## {r['system']}",'',f"價值 {r['priority']}/5，{reason}。離線 {r['offline']}/5，{weight}。最低驗收為{r['minimum']}。"]
    if r['sources']:
        details.append('本機程式線索：'+ '、'.join(dict.fromkeys(f"{s['file']}:{s['line']}" for s in r['sources']))+'。名稱或共用元件命中只提供調查位置。')
    else:
        details.append(f"在固定基準的規則、原版前端與測試中按 {r['search']} 查找，未找到專用實作。")
    for t in r['tables']:
        if 'open' in t:
            details.append(f"- {t['table']}：{t['open']}。");continue
        comp=t['comparisons']
        fields='、'.join(t['fields'][:6])
        sample='；'.join(f"#{s['id']} {s['field']} {s['ref']}→{s['local']}" for s in t.get('sample',[])[:3])
        details.append(f"- {t['table']}：本機 {t['keys']} 個主鍵、{t['rows']} 列（含子列）。參考列數 {comp['rows'][1]}；欄數 本機／參考 {comp['columns'][0]}/{comp['columns'][1]}；表頭 SHA-256 {'一致' if comp['headerHashMatches'] else '不同'}；{comp['fieldLayouts'][0]}/{comp['fieldLayouts'][1]} 個具索引欄位的型別與偏移吻合。欄位 {fields or '待定'}。{('樣本 參考→本機 '+sample+'。') if sample else ''}參考結構 {t['reference']}。")
    carriers='、'.join(f"{a} {b} {c}" for a,b,c in r.get('carriers',[]))
    details+=['',f"封包：請求需辨認角色、場次與操作對象，回覆須能核對該次結果。{('已量測共用載體 '+carriers+'；') if carriers else ''}本系統的專用請求、回覆時序與欄位仍 OPEN。{CAVEATS.get(slug,'')}",
              f"狀態與相依：{r['persistence']}。先備為{DEPS.get(slug,'金蝶幣、場次與獎勵帳' if gold else '角色資格、目錄與領取紀錄')}。若新增或擴充存檔欄位，舊角色須有缺省值；本次只設計。估計規則端 {cost[0]} 檔、前端 {cost[1]} 檔。",
              f"實機需觀察：{r['live']}。"]
intro=['','以主線工作完成後的單人使用頻率排序，分數同時考慮可在離線證實的部分。房屋與金蝶是指定包；另取商店、傳送、坐騎、製作、採集、修理六個高頻系統。多人專屬行為僅列出會阻礙原版流程的依賴。','','程式基準 3c5cfe3。逐表對照本機 TC 的 EXH、EXD 主鍵及子列，再比 R10 結構；能由既有讀表工具安全取得的簡單列，另附原生值。參考欄名屬社群解讀。每個系統的獨立判定、來源檔與實機觀察列在下方。']
(HERE/'map.md').write_text('\n'.join(summary+intro+details)+'\n',encoding='utf8')
