#requires -Version 7.0


<#
.SYNOPSIS
從 expansion-routes.json 逐條重播 QuestHost 與 RunService 的對話任務。
.DESCRIPTION
預設先跑規則，再由正式 TerritoryCatalog 與 FieldTerritory.Stand 檢查互動點。
合成角色只預設清單外的起始前置。清單內連續任務須由同一角色接續及結算。
每條任務驗證地點、實例、順序、等級、職業、過場、放棄重接、重載、重複領獎，
並逐一比對所有可選獎勵和實際背包增量。不讀取玩家存檔，不開遊戲或服務。
.PARAMETER RulesOnly
只測規則，假設所有所需區域均由主機提供，採用清單座標，不讀地形。
.OUTPUTS
每次在 work/codex/cache/compiled-routes-<id>/ 產出一組獨立結果。
rules.json 和 terrain.json 列出各模式的覆蓋與失敗原因。若未測地形則無後者。
各模式的 -details.json 逐任務列出含前置的重播結果，地形版含落點與互動距離。
gates.json 記錄五個開關全部 32 種組合的結果。開關只作用於驗證子程序。
catalog-cost.json 只比較記憶體中逐筆和批次登錄的成本，含原始 21 對交錯樣本。
.NOTES
2026-12-17 清單 7ecfbf78 的驗收基準為 19 條、14 區、65 站、90 幕。
四個必要開關 OF_SCENES_NEW、OF_E27_EXPANSION_NPCS、OF_EXPANSION_TERRAIN、
OF_EXPANSION_ROUTES 全開時載入 15 條。另開 OF_EXPANSION_SCENE_PROOF 才載入
67984、67988、69298、70287。每站均依 cutscenes 驗回覆，與選用開關分開。
18 個外部前置由測試設定。67984 到 67985 由同一角色實際接續。
兩模式各進行 217 次推進與 66 次結算，覆蓋 55 個可選獎勵、19 次重接、
40 次重載、2,135 次拒絕。檢查數量與測試對象皆依當前清單重新推導。
這組結果只驗證規則與附近可站立的地面，未驗證跨區移動或實機畫面。
.EXAMPLE
& ./work/codex/integration/compiled-routes/check.ps1 -RulesOnly
.EXAMPLE
& ./work/codex/integration/compiled-routes/check.ps1
#>
[CmdletBinding()]
param([switch]$RulesOnly)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$project = Join-Path $PSScriptRoot 'CompiledRoutes.csproj'
$slot = Join-Path $root ('work/codex/cache/compiled-routes-' + [Guid]::NewGuid().ToString('N'))
$settings = @{
    APPDATA = Join-Path $slot 'home/roaming'
    LOCALAPPDATA = Join-Path $slot 'home/local'
    DOTNET_CLI_HOME = Join-Path $slot 'home'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
    DOTNET_MULTILEVEL_LOOKUP = '0'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_NOLOGO = '1'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    NUGET_PACKAGES = Join-Path $slot 'packages'
    NUGET_HTTP_CACHE_PATH = Join-Path $slot 'nuget-http'
    MSBuildEnableWorkloadResolver = 'false'
    REIMAGINED_SAVE_VERIFY = '1'
    TEMP = Join-Path $slot 'tmp'
    TMP = Join-Path $slot 'tmp'
}
foreach ($name in 'APPDATA','LOCALAPPDATA','TEMP','NUGET_PACKAGES') {
    [void][IO.Directory]::CreateDirectory($settings[$name])
}
function Invoke-RouteProbe([string[]] $Arguments) {
    $start = [Diagnostics.ProcessStartInfo]::new($dotnet)
    $start.WorkingDirectory = $slot
    $start.CreateNoWindow = $true
    $start.UseShellExecute = $false
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    foreach ($key in @($start.Environment.Keys)) {
        if ($key -like 'OF_*' -or $key -like 'REIMAGINED_*') {
            [void]$start.Environment.Remove($key)
        }
    }
    foreach ($key in $settings.Keys) { $start.Environment[$key] = $settings[$key] }
    foreach ($argument in $Arguments) { $start.ArgumentList.Add($argument) }
    $child = [Diagnostics.Process]::Start($start)
    try {
        $out = $child.StandardOutput.ReadToEndAsync()
        $err = $child.StandardError.ReadToEndAsync()
        $child.WaitForExit()
        if ($out.Result) { Write-Output $out.Result.TrimEnd() }
        if ($err.Result) { Write-Output $err.Result.TrimEnd() }
        if ($child.ExitCode) { throw "Compiled route exercise failed ($($child.ExitCode))" }
    } finally { $child.Dispose() }
}
Write-Host ('Isolated run ' + (Split-Path -Leaf $slot))
$maps = -not $RulesOnly
# This project has SDK and project references only. Generate the asset graph
# against an empty private folder. Any new package dependency must fail offline.
$offline = Join-Path $slot 'empty-source'
[void][IO.Directory]::CreateDirectory($offline)
$common = @('--artifacts-path',$slot,'--disable-build-servers','-p:NuGetAudit=false',
    '-p:DisableImplicitNuGetFallbackFolder=true',"-p:LocalMaps=$maps",'-m:1','-v:q')
Invoke-RouteProbe (@('restore',$project,'--source',$offline,'--disable-parallel',
    '--configfile',(Join-Path $PSScriptRoot '../expansion-interactions/NuGet.Config'),
    '-p:Configuration=Release') + $common)
Invoke-RouteProbe (@('build',$project,'--no-restore','-c','Release','-p:UseSharedCompilation=false') + $common)
Invoke-RouteProbe @((Join-Path $slot 'bin/CompiledRoutes/release/CompiledRoutes.dll'),$root)
