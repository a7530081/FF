from pathlib import Path
import json,subprocess,hashlib,re,os,ast
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
git=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)]
run=lambda args:subprocess.check_output(git+args).decode('utf-8').strip()
receipts=json.loads((O/'commits.json').read_text(encoding='utf-8'));v=json.loads((O/'staged-validation.json').read_text(encoding='utf-8'));cache=json.loads((O/'runtime-cache.json').read_text(encoding='utf-8'));blobs=json.loads((O/'staged-blobs.json').read_text(encoding='utf-8'));largest=max(blobs,key=lambda x:x['bytes'])
assert run(['rev-parse','HEAD'])==run(['rev-parse','origin/main'])==receipts[-1]['commit'];assert v['passed'] and not v['failures'];assert not run(['diff','--cached','--name-only'])
proof={'data_push_confirmed':True,'remote_tip':receipts[-1]['commit'],'commits':receipts,'source_files':v['files'],'source_bytes':v['bytes'],'new_scan_matches':0,'binary_or_archive_files':0,'state_files':0,'over_100MB':sum(x['bytes']>100_000_000 for x in blobs),'largest_file':{'path':largest['path'],'bytes':largest['bytes']},'gitignore_extra_file':True,'no_force_push':True,'no_installation':True}
(O/'delivery.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['結論：三次資料提交已推送main，8465檔、689404571位元組精確符合A+B+C；新掃描命中0，C全部通過條件並已提交，沒有state、二進位或封存檔。','', '# 任務15：config與主線資料上傳','', '| 部分 | 提交 | 授權資料檔案數 | 原樣blob位元組 | 控制檔 |','| --- | --- | ---: | ---: | --- |']
for x in receipts:lines.append(f"| {x['part']} | {x['commit'][:7]} | {x['data_files']} | {x['data_bytes']} | {','.join(x['control_files']) or '無'} |")
lines += ['', 'config提交另含.gitignore（1檔）；不計入8465個資料檔的合計。報告以後續獨立work/codex提交交付。','', '## 範圍與驗證（MEASURED-static）','', '- A：8285檔、583161036 B；B：77檔、25665183 B；C：103檔、80578352 B。preflight.json三組精確吻合、互斥，禁止路徑0。','- B的reference 28檔包含huiji與official-guide子目錄；初步只列直屬4檔的口徑已修正，未擴大到任務外資料。','- 暫存集合精確等於A+B+C；對索引blob執行任務14同一組模式，沒有新增命中，沒有非允許命中，沒有state或二進位／封存檔；任何檔案均低於100 MB。詳staged-validation.json、staged-blobs.json。','- 三批提交直接使用已掃描的不可變blob，不在提交時重新抓取可能改變的來源內容；各提交的集合與分批名單精確相等。','- .gitignore改為169行資料夾／副檔名規則區塊，未使用幾千個逐檔例外；在現有全部config/data上驗證只放行8465檔，未選集合仍忽略。也檢查新同類JSON自動放行，禁止目錄、二進位、封存檔、憑證與state繼續忽略，見ignore-validation.json。','- data/story/cutscenes、quests、jobquests、opening、直屬檔案，data/ui、data/reference及catalogue/README.md都未提交。','', '## C命中判讀','', '102個檔案共2306個字串欄位情境，命中全部位於Lua解碼器輸出的函式原型編號。不是主機、網址或位址欄位；逐筆判定見c-assessment.json，未貼實際命中字串。','程式依據：tools/story/luab_decode.py的_func原型path與closure render（68、243、489-490行），build_quest_scenes.py:451–458將方法名稱複製到method/raw。','C103檔全部已重新掃描，包括任務14略過的大檔；沒有額外命中。GitHub對data/story/scenes/69387.json顯示58.42 MB大小提醒，推送成功；未安裝LFS。',f"最大檔案：{largest['path']}，{largest['bytes']} B。",'', '## 主線轉換快取（唯讀量測）','',f"已知及補齊樣式實存 {cache['all_matching_patterns']['files']} 檔、{cache['all_matching_patterns']['bytes']} B；超50 MB {cache['all_matching_patterns']['over_50MB']}檔、超100 MB {cache['all_matching_patterns']['over_100MB']}檔。",f"現行served-index與fields設定選到的條件式子集 {cache['current_index_or_config']['files']} 檔、{cache['current_index_or_config']['bytes']} B。這是靜態讀取可能集合，不是每次啟動都實際讀取的追蹤結果。",'補查music/music.json；spawns屬原生生成表缺少時的回退。完整路徑、大小與程式行號見runtime-cache.md/json。沒有打開state檔案內容，也沒有任何state進入Git。','data/tests/zone不存在；test_e3.py:14、test_event_packets.py:17、test_inventory_packets.py:16以分段常數組出該路徑，是否必備或選用跨檢取決於分支。本輪不執行測試。','', '## 交付範圍','', '未改遊戲、服務程式或存檔，未安裝工具，未強制推送。先前未提交工作保留。資料推送已完成，接著交付本任務報告；任務15完成後才開始任務16。']
(O/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8');(O/'STATUS.md').write_text('# 任務15狀態\n結論：三次資料提交及推送完成，A/B/C全部精確吻合，索引掃描0新增命中。\n產出：report.md、commits.json、delivery.json、staged-validation.json、runtime-cache.md及核對明細。\nC：102檔的命中全部為Lua原型編號，103檔整批已提交；最大檔GitHub僅警告且推送成功。\n下一步：提交／推送本報告後，依擁有者指示開始任務16；不開始遊戲實測。\n',encoding='utf-8')
section='<!-- task15-start -->\n## 任務15：config與主線資料上傳\n3009797（config）、eb2fa9d（data非story）、9a7c772（story）已推送。\n8465資料檔、689404571 B精確吻合，C原型編號判讀通過，重掃0新增命中。\nstate及禁止資料未提交；主線快取唯讀量測與報告見data-upload/report.md。\n任務15完成後才處理任務16；先前未提交內容保持原狀。\n<!-- task15-end -->\n\n'
p=R/'work/codex/REPORT.md';local=p.read_text(encoding='utf-8-sig');p.write_text(section+local,encoding='utf-8');head=run(['show','HEAD:work/codex/REPORT.md']);(O/'REPORT-index.local.md').write_text(section+head+'\n',encoding='utf-8')
# Record and validate report-only commit list; no local index fixtures or raw backup are included.
selected=[p for p in O.iterdir() if p.is_file() and '.local.' not in p.name and not p.name.startswith('refine')]
for p in selected:
 if p.suffix=='.py':ast.parse(p.read_text(encoding='utf-8-sig'))
 text=p.read_text(encoding='utf-8-sig');name=os.environ.get('USERNAME','');assert not name or name.lower() not in text.lower(),p.name
 assert p.stat().st_size<20*1024*1024
 s='\n'.join(x.rstrip() for x in text.splitlines()).rstrip()+'\n'
 # Patch context whitespace is syntax: leave patch bytes untouched.
 if p.suffix!='.patch':p.write_bytes(s.encode('utf-8'))
(O/'report-commit-files.local.json').write_text(json.dumps(sorted(p.relative_to(R).as_posix() for p in selected),indent=2),encoding='utf-8')
print(json.dumps({'report_files':len(selected),'data_push_confirmed':True,'commits':[x['commit'][:7] for x in receipts],'bytes':v['bytes']}))
