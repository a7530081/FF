from pathlib import Path
import csv,json,re,difflib,subprocess
O=Path(__file__).resolve().parent;R=O.parents[2];P=O/'proposed';base=json.loads((O/'base.json').read_text())['base'];G=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)]
paths=json.loads((O/'patch-paths.json').read_text());patch=''
for rel in paths:
 old=subprocess.check_output(G+['show',base+':'+rel]);p=O/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(old)
 patch+=''.join(difflib.unified_diff(old.decode().splitlines(True),(P/rel).read_text(encoding='utf-8').splitlines(True),fromfile='a/'+rel,tofile='b/'+rel))
(O/'fifo-gauge.patch').write_text(patch,encoding='utf-8',newline='\n')
c=subprocess.run(G+['apply','--check','--directory=work/codex/pack11/before',str(O/'fifo-gauge.patch')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert c.returncode==0,c.stdout.decode(errors='replace')
notes={
'THM/BLM':'已實作元素層級、相反元素只清除、AF 阻擋自然 MP、相反屬性減傷、靈極魂戰鬥分支；見 Casting.cs / CombatWorld.cs / JobResources.cs。元素球及隊友 VFX 實機 OPEN，不加舊 PvP 狀態。',
'GLA/PLD':'GLA 不繼承 PLD 忠義；PLD AutoAttack.cs 命中 +5 已修。部分技能/狀態缺口仍依資料逐項列 OPEN，不用計時充能替代。',
'MRD/WAR':'beastGauge 與姿態已編碼；高等級原初混沌及部分圖示仍 OPEN。本輪不改戰鬥行為。',
'CNJ/WHM':'百合生成 20 秒/戰鬥限定既有；本輪補 snapshot elapsed→host lilyTimerMs→p4。Freecure/部分高等級狀態仍 OPEN。',
'PGL/MNK':'PGL 三身形 sourceStatusId 107/108/109 現已存在，EmitStatuses 已送 actor.Statuses。鬥氣、功力、震腳模型缺，不能只加 encoder 宣稱完成；OPEN。',
'LNC/DRG':'outline 模型，部分 sourceStatusId 已補；高等級龍血與完整技能仍 OPEN。',
'ARC/BRD':'現已送 HawksEye/猛者/歌狀態；箭矢共用 2→BRD84 3 次。補 song expiry→p2 及 REF enum→p9 低兩位；coda/讚美歌加速模型等仍 OPEN。',
'ROG/NIN':'結印序列/status496、ninki/kazematoi 未建立，量表仍 zeroed；需要模型與 TC 實機驗收，OPEN。',
'ACN/SMN':'aetherflow→p9 低兩位既有；寶石、屬性召喚、寵物未建模，OPEN。不能以 SCH MaxStacks 說明直接證明 SMN 上限。',
'SCH':'aetherflow→p2 既有，20% MP 回復已存在；脫戰限制/其餘消耗技/仙女模型尚缺，OPEN。本輪不改技能行為以保持黃金樣本基準。'}
items=[]
for f in ['work/lane-timing-audit/audit.md','work/lane-gauge-audit/audit.md']:
 section='';seen=set()
 for ln,line in enumerate((R/f).read_text(encoding='utf-8').splitlines(),1):
  if line.startswith('#'):section=line.lstrip('# ')
  if not line.startswith('|') or re.fullmatch(r'[| :\-]+',line):continue
  cells=[x.strip() for x in line.strip('|').split('|')]
  if cells[0] in ['元素','項目','類型','量測','階段','類別','測試','情境','職業','現象']:continue
  if len(cells)<2:continue
  key=(section,cells[0]);
  if key in seen:continue
  seen.add(key);current=next((n for k,n in notes.items() if k in section),'既有紀錄/參考觀測；當前 E24 已持有 HP/Status HP/死亡延遲、auto busy flytext。新場次量測 OPEN；不把歷史數值當現行結果。')
  change='保留既有規則；未核對語意列 OPEN，待 Claude 實機/補模型。';patchname='無；OPEN 或現行已修';gold='不變；此輪未改傷害/技能規則'
  text=' '.join(cells)
  if ('CNJ/WHM' in section and '治療百合' in cells[0]) or ('ARC/BRD' in section and cells[0].startswith('歌 ')):
   change='補 authoritative timer 訊息與欄位映射，實機 HUD 仍未驗';patchname='fifo-gauge.patch';gold='戰鬥 trace 不變；新 host gauge 欄位、封包 timer/flags 改變'
  if '0.85' in text or '詠唱' in cells[0] or 'AI' in cells[0]:current+=' OriginalKit 已停用 Roguelike castTimeMultiplier；LeyLines 0.85 為有效技能機制，保留；專用檢查驗 120 ticks。'
  if 'HP' in cells[0] or '死亡' in cells[0] or '傷害' in cells[0]:patchname='effect-result-draft.patch（未接線）';change='只提供 sequence/延遲結果排隊草稿；真封包與逐技能延遲 OPEN'
  items.append({'source':f+':'+str(ln),'section':section,'item':cells[0],'historical': ' / '.join(cells[1:]),'current':current,'recommendation':change,'patch':patchname,'golden_expected':gold})
with (O/'audit-items.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
(O/'audit-items.md').write_text('結論：兩份歷史稽核的每個表格項目逐列保留；以下是現況核對，不代表本輪已實機驗證。細節含原始描述見 audit-items.csv。\n\n|來源/項目|現況|建議/修補|黃金樣本預期|\n|---|---|---|---|\n'+''.join('|'+x['source']+' '+x['item'].replace('|','／')+'|'+x['current']+'|'+x['recommendation']+' '+x['patch']+'|'+x['golden_expected']+'|\n' for x in items),encoding='utf-8')
(O/'patch-check.json').write_text(json.dumps({'base':base,'paths':paths,'apply_check':'PASS on immutable Codex before tree','audit_rows':len(items)},indent=2),encoding='utf-8');print('audit rows',len(items),'patch check PASS')
