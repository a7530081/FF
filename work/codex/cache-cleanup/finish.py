from pathlib import Path
import json,hashlib,os,ast
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
j=json.loads((O/'classification.json').read_text(encoding='utf-8'));rows=j['units'];summary=j['summary'];first=json.loads((O/'first-level.json').read_text(encoding='utf-8'))
def human(n):return f'{n/1024**3:.2f} GiB' if n>=1024**3 else f'{n/1024**2:.2f} MiB'
def refs(x):return '、'.join(y['source']+(':'+str(y['line']) if y.get('line') is not None else '') for y in x['evidence'][:5]) or '無具體引用；動態路徑仍OPEN'
def quoted(s):return "'"+s.replace("'","''")+"'"
def absolute(p):return str(R/Path(p)).replace('/','\\')
candidates=sorted([x for x in rows if x['choice']=='可以刪'],key=lambda x:x['bytes'],reverse=True)
protected=[x for x in rows if x['choice']!='可以刪' and x['path'].startswith('state/conversion-cache/')]
# Exact literal path rows only. No variables, wildcard or runtime target construction.
ps=r"""# Snapshot audit only. This script was generated and parsed, never executed by Codex.
[CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
param([switch]$Apply)
$ErrorActionPreference = 'Stop'
$Root = 'D:\Download\remake\state\conversion-cache'
$RootPrefix = 'D:\Download\remake\state\conversion-cache\'
$SaveRoots = @('D:\Download\remake\state\original-client', 'D:\Download\remake\state\server-v31')
$Candidates = @(
"""
ps+='\n'.join('    [pscustomobject]@{ Path = '+quoted(absolute(x['path']))+'; ExpectedFiles = '+str(x['files'])+'L; ExpectedBytes = '+str(x['bytes'])+'L }' for x in candidates)
ps+='\n)\n$ProtectedPaths = @(\n'+'\n'.join('    '+quoted(absolute(x['path'])) for x in protected)+'\n)\n'
ps+=r'''
function Test-Overlap([string]$A, [string]$B) {
    $aPath = [IO.Path]::GetFullPath($A).TrimEnd('\')
    $bPath = [IO.Path]::GetFullPath($B).TrimEnd('\')
    return $aPath.Equals($bPath, [StringComparison]::OrdinalIgnoreCase) -or
           $aPath.StartsWith($bPath + '\', [StringComparison]::OrdinalIgnoreCase) -or
           $bPath.StartsWith($aPath + '\', [StringComparison]::OrdinalIgnoreCase)
}
function Assert-CandidatePath([string]$Path) {
    if (-not [IO.Path]::IsPathRooted($Path) -or [Management.Automation.WildcardPattern]::ContainsWildcardCharacters($Path)) {
        throw '拒絕：目標必須是完整絕對路徑，且不能含萬用字元。'
    }
    $full = [IO.Path]::GetFullPath($Path).TrimEnd('\')
    if (-not $full.StartsWith($RootPrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw '拒絕：目標在轉換快取之外，或是快取根目錄。'
    }
    foreach ($save in $SaveRoots) { if (Test-Overlap $full $save) { throw '拒絕：目標涉及存檔路徑。' } }
    foreach ($keep in $ProtectedPaths) { if (Test-Overlap $full $keep) { throw '拒絕：目標與保留或待決清單交疊。' } }
    $parent = $full
    while ($parent) {
        $entry = Get-Item -LiteralPath $parent -Force -ErrorAction Stop
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw '拒絕：目標或祖先目錄含重解析點。' }
        $parent = [IO.Path]::GetDirectoryName($parent)
    }
    $resolved = (Resolve-Path -LiteralPath $full -ErrorAction Stop).ProviderPath.TrimEnd('\')
    if (-not $resolved.Equals($full, [StringComparison]::OrdinalIgnoreCase)) { throw '拒絕：解析後的路徑不同。' }
}
function Get-CandidateStats([string]$Path) {
    [long]$count = 0; [long]$bytes = 0
    $stack = [Collections.Generic.Stack[string]]::new()
    $stack.Push($Path)
    while ($stack.Count -gt 0) {
        $next = $stack.Pop()
        $entry = Get-Item -LiteralPath $next -Force -ErrorAction Stop
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw '拒絕：目標子樹含連結點或符號連結。' }
        if ($entry.PSIsContainer) {
            foreach ($child in @(Get-ChildItem -LiteralPath $next -Force -ErrorAction Stop)) {
                if ($child.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw '拒絕：目標子樹含連結點或符號連結。' }
                $stack.Push($child.FullName)
            }
        } else { $count++; $bytes += $entry.Length }
    }
    return [pscustomobject]@{ Files = $count; Bytes = $bytes }
}
# Validate every target and descendant before the first possible mutation.
$review = @()
foreach ($item in $Candidates) {
    Assert-CandidatePath $item.Path
    $stats = Get-CandidateStats $item.Path
    $unchanged = ($stats.Files -eq $item.ExpectedFiles -and $stats.Bytes -eq $item.ExpectedBytes)
    $review += [pscustomobject]@{ Path=$item.Path; Files=$stats.Files; Bytes=$stats.Bytes; SnapshotMatches=$unchanged }
}
$review | Format-Table -AutoSize
if (-not $Apply) { Write-Output '僅預覽，沒有刪除。請先核對報告；只有 -Apply 才會進入刪除流程。'; return }
if (@($review | Where-Object { -not $_.SnapshotMatches }).Count -gt 0) {
    throw '拒絕：檔案數或大小與盤點快照不同，請先更新清單。'
}
foreach ($item in $Candidates) {
    Assert-CandidatePath $item.Path
    if ($PSCmdlet.ShouldProcess($item.Path, '刪除已審閱的舊轉換輸出')) {
        Remove-Item -LiteralPath $item.Path -Recurse -Force -ErrorAction Stop
    }
}
'''
(O/'remove-candidates.ps1').write_bytes(ps.encode('utf-8-sig'))
(O/'delete-candidates.json').write_text(json.dumps([{'path':absolute(x['path']),'files':x['files'],'bytes':x['bytes']} for x in candidates],ensure_ascii=False,indent=2),encoding='utf-8')
# Exact mandatory list with source line evidence.
runtime=json.loads((R/'work/codex/data-upload/runtime-cache.json').read_text(encoding='utf-8'))
(O/'runtime-files.json').write_text(json.dumps(runtime,ensure_ascii=False,indent=2),encoding='utf-8')
keep=summary['一定要留'];delete=summary['可以刪'];decide=summary['要我決定']
lines=[f"結論：可刪候選18項、{delete['files']}檔，合計{human(delete['bytes'])}（{delete['bytes']} B邏輯大小）；一定要留{keep['files']}檔、{human(keep['bytes'])}；另有{decide['groups']}項、{human(decide['bytes'])}待你決定。沒有刪除、搬移或修改state/data，刪除腳本連預覽都未執行。",'', '# 任務16：轉換快取與state清理清單','', 'MEASURED-static：本機檔案數／大小與來源位置；INFERRED：依讀取路徑與呼叫用途分類。未啟動遊戲，動態路徑與未實測重建標OPEN。數字是檔案邏輯大小，實際可釋放磁碟區塊未量測。','', '## 三份互斥清單','', '| 類別 | 項目數 | 檔案數 | 位元組 | 大小 |','| --- | ---: | ---: | ---: | ---: |']
for k,v in summary.items():lines.append(f"| {k} | {v['groups']} | {v['files']} | {v['bytes']} | {human(v['bytes'])} |")
lines += ['', '兩個存檔目錄排除於本任務，沒有進入或開啟；其餘state共391840檔的三份集合加總精確相等。不能把整個towns、field-hunts或territories一起刪，因為每棵樹都有主線或工具需要的部分。','', '## 一定要留：主線逐檔讀取樣式','', '完整205個確切路徑、各檔大小、程式檔及行號見runtime-files.json和keep.md。現行索引／設定選取子集126檔、848789845 B；其餘為已烘焙區域或條件式回退／未選用設定，仍保留以維持現有可用輸入。','| 樣式 | 來源 | 刪除影響 |','| --- | --- | --- |','| territories/<bg>/collision/collision.rcol | src/Reimagined.Server/Territories.cs:121,137,162 | 對應碰撞／區域提供或Toto-Rak幾何失效 |','| territories/<bg>/scene/markers.json | Territories.cs:138,245 | 區域索引不再提供或地點／標記缺失 |','| territories/<bg>/spawns/spawns.json | FieldWorld.cs:167–173；124 | 原生生成表缺少或conversion-spawns分支的回退出生點失效 |','| territories/<bg>/music/music.json | FieldWorld.cs:222–225 | 範圍音樂提示缺失；此項是補查發現 |','| field-hunts/<id>/navigation.json | FieldTravel.cs:119–121 | 野外進入被拒絕 |','| field-hunts/<id>/region.json | FieldTravel.cs:141 | 風脈與原生座標對照缺失 |','| towns/uldah/district.json | Territories.cs:174–177 | 城鎮出生中心資料缺失 |','', '## 可以刪：照大小排序','', '| 路徑 | 檔案數 | 大小 | 分類／來源 | 刪掉會怎樣 |','| --- | ---: | ---: | --- | --- |']
for x in candidates:lines.append(f"| {x['path']} | {x['files']} | {human(x['bytes'])} | {x['kind']}；{refs(x)} | {x['impact']} |")
lines += ['', '這份「可以刪」限定目前原版用戶端主線與已核對工具／測試的路徑契約，包含停止維護的自製用戶端輸出；刪除會使其舊呈現或相關檢查缺檔。未找到具體引用不等於證明毫無歷史價值，仍由你檢查腳本後自行決定。','', '## 要你決定','', '完整704個單位在decision.md及classification.json；其中towns/limsa、towns/gridania雖非現行主線district讀取，仍是district生成器的其他城市分支輸入。','工具／測試引用的檔案不進刪除腳本；只找到根路徑或未解析動態輸入時，也沒有冒充逐檔讀取。','', '## conversion-cache每個第一層子資料夾','', '| 路徑 | 檔案數 | 大小 | 組成判定 |','| --- | ---: | ---: | --- |']
for x in first:lines.append(f"| {x['path']} | {x['files']} | {human(x['bytes'])} | {'、'.join(x['kinds'])}；{str(x['choices'])} |")
lines += ['', 'towns、field-hunts、territories依主線精確檔案拆開，保留清單之外逐單位判定見remainder.md。沒有將同一父子目錄重複計入三份合計。','', '## state其他大項','', '| 路徑 | 檔案數 | 大小 | 類型／引用 | 影響與重建 |','| --- | ---: | ---: | --- | --- |']
for x in rows:
 if not x['path'].startswith('state/conversion-cache/'):
  lines.append(f"| {x['path']} | {x['files']} | {human(x['bytes'])} | {x['kind']}；{refs(x)} | {x['impact']}；{x['regeneration']} |")
lines += ['', 'assets.sqlite的WAL/SHM一起統計，沒有開啟資料庫。original-client-runs是歷史實測與進度副本，不能把重新跑測試視為等價還原；不列為可刪。server-checks等測試輸出需由你決定是否保存故障證據。','', '## 工具、測試與重建','', '分類明細含每個單位的工具檔名、測試檔名、是否在work/e14/run-suites.sh。舊tests/client與src/Reimagined.Client/*Check.gd不在該套件；Geometry.Checks也不在E14 runner。直接路徑／靜態組合仍可能含寫出位置，沒有把全部靜態命中都宣稱為實際讀取。','主線重建依賴tools/server/build_served_index.py、run_geometry_gate.py，tools/territory的碰撞／markers／生成工具，tools/original-client的生成／傳送工具；collision/gate-input.json、gate-report.json及scene/layers等工具輸入列待決。','特別補上prepare_field_hunts.py:109透過import常數與root.parent讀取field-sources/npc-name-links.json，沒有把這個小資料夾誤刪。prepare_town_district.py:233起會讀models/model-lookup.json、terrain-selected及模型資料，相關城市輸入列待決。','主要來源的存在性（遊戲安裝、素材包、資產索引）均已用中繼資料確認存在；這不代表工具鏈或每個中間資料可完整重建。已定位的工具可能只是消費端，精確產生器未確定者為OPEN。','所有重建時間都未量測；本輪沒有跑生成器。舊橋接程式與中間轉換版本是否能完全重建也未驗證，不作保證。','', '## 供你自行檢查的腳本','', 'remove-candidates.ps1預設只列路徑、檔案數、大小與快照是否相符，只有加上-Apply並通過ShouldProcess才會刪除。Codex沒有執行它，包括預覽。','腳本的18個目標全部是寫死的完整絕對路徑，不接受路徑參數，不含目標萬用字元或動態拼接。它拒絕conversion-cache之外、cache根目錄、存檔、保留／待決清單交疊，以及祖先或子樹中的junction/symlink。所有目標先驗證，Apply時檔案數／大小與快照不符就停止。','提供的只有靜態語法與路徑集合檢查，不宣稱已實際驗證刪除效果；有其他程式同時改動檔案時不提供交易保證。','', '## 方法與限制','', '沿用任務15的主線讀取量測，只更新一次state中繼資料，跳過存檔與連結點。來源分析1680個程式／設定檔，補上人工追查的import與Path.parent依賴。未重新掃描大素材內容。','報告與腳本是目前磁碟與程式的快照；動態反射、外部未列入的個人工具仍OPEN。原state與data沒有寫入；只提交本任務資料夾，然後停止等待你。']
(O/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
for choice,name in [('一定要留','keep.md'),('可以刪','can-delete.md'),('要我決定','decision.md')]:
 parts=[f'# {choice}',f"合計{summary[choice]['files']}檔、{summary[choice]['bytes']} B。",'', '| 路徑 | 檔案數 | 位元組 | 分類 | 來源與影響 |','| --- | ---: | ---: | --- | --- |']
 for x in sorted((z for z in rows if z['choice']==choice),key=lambda z:z['bytes'],reverse=True):parts.append(f"| {x['path']} | {x['files']} | {x['bytes']} | {x['kind']} | {refs(x)}；{x['impact']}；重建OPEN、耗時未量測 |")
 (O/name).write_text('\n'.join(parts)+'\n',encoding='utf-8')
parts=['# 三個混合樹：主線保留檔以外的部分','第一、二層單位在主線精確檔案旁拆分，父目錄未重複相加。','','| 路徑 | 檔案數 | 位元組 | 判定 | 依據 |','| --- | ---: | ---: | --- | --- |']
for x in rows:
 if x['path'].startswith(('state/conversion-cache/towns/','state/conversion-cache/field-hunts/','state/conversion-cache/territories/')) and not x['exact_runtime']:parts.append(f"| {x['path']} | {x['files']} | {x['bytes']} | {x['choice']}／{x['kind']} | {refs(x)} |")
(O/'remainder.md').write_text('\n'.join(parts)+'\n',encoding='utf-8')
# Generation-side safety proof: disjoint targets and protected units.
def overlap(a,b):return a==b or a.startswith(b+'/') or b.startswith(a+'/')
assert all(x['path'].startswith('state/conversion-cache/') for x in candidates)
assert not any(overlap(x['path'],p['path']) for x in candidates for p in protected)
assert not any(overlap(a['path'],b['path']) for i,a in enumerate(candidates) for b in candidates[i+1:])
(O/'generation-check.json').write_text(json.dumps({'targets':len(candidates),'target_files':delete['files'],'target_bytes':delete['bytes'],'only_conversion_cache':True,'disjoint_from_all_keep_and_decision':True,'no_nested_duplicate_candidates':True,'script_executed':False,'state_content_opened':False,'protected_directories_entered':False},indent=2),encoding='utf-8')
(O/'STATUS.md').write_text('# 任務16狀態\n結論：報告、三份清單及未執行腳本已產出，正在靜態語法／集合驗證。\n已完成：state中繼資料更新、1680來源引用分析、205主線逐檔保留、混合樹拆分、間接輸入人工複核。\n產出：report.md、classification.json、keep.md、can-delete.md、decision.md、remainder.md、remove-candidates.ps1。\n限制：未開存檔、未執行刪除腳本（包括預覽）；重建與動態引用OPEN。\n下一步：靜態檢查後只提交／推送本資料夾，停等擁有者。\n',encoding='utf-8')
print(json.dumps({'delete_bytes':delete['bytes'],'keep_bytes':keep['bytes'],'decision_bytes':decide['bytes'],'script_targets':len(candidates),'script_executed':False}))
