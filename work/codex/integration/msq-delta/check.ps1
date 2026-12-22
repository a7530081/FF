#requires -Version 7.0
# Invoke Bridge.Load and Bridge.Handle only. Inputs are selected by numeric ID,
# no save path, fixture template, port, network endpoint or interactive UI.
[CmdletBinding(DefaultParameterSetName='Source')]
param(
    [Parameter(Mandatory,ParameterSetName='Stage')]
    [ValidatePattern('\Av2-[a-z0-9_-]{6,40}\z')][string]$Stage,
    [Parameter(Mandatory,ParameterSetName='Source')][switch]$Source,
    [ValidateSet('Baseline','Delta','Handoff','Shops','RubyDive','MapParity','PrivateDuty','DutySteps','SoloSteps','EscortSteps','DialogueSteps','GatherTrade','HuntSteps','WaterBatch','Water613','Water957','Water813','Fields','Senses','FieldActions','Landing','RewardGear')][string]$Mode='Handoff',
    [ValidatePattern('\A[1-9][0-9]{4}(,[1-9][0-9]{4})*\z')][string]$Ids,
    [ValidatePattern('\A[1-9][0-9]{4}>[1-9][0-9]{4}(,[1-9][0-9]{4}>[1-9][0-9]{4})*\z')][string]$Pairs,
    [ValidatePattern('\Amsq-host-[a-f0-9]{32}\z')][string]$Prior,
    [ValidatePattern('\Amsq-host-[a-f0-9]{32}:[a-f0-9]{64}\z')][string]$Resume,
    [ValidatePattern('\A[1-9][0-9]{0,5}(,[1-9][0-9]{0,5})*\z')][string]$ChangedMaps,
    [ValidatePattern('\A[a-z]+(,[a-z]+)*\z')][string]$ChangedOps,
    [switch]$PlanOnly,
    [switch]$SampleOps,
    [switch]$WithHandoffs,
    [switch]$CompileOnly
)
$ErrorActionPreference='Stop'
if (($Mode -in 'Baseline','Delta') -ne [bool]$Prior) {throw 'Use -Prior for Baseline or Delta only'}
if ($Mode -notin 'Handoff','Delta' -and $Pairs) {throw 'Use -Pairs only for Handoff or Delta'}
if ($WithHandoffs -and ($Mode -ne 'Delta' -or $Pairs)) {throw 'Use -WithHandoffs for Delta without -Pairs'}
if (($ChangedMaps -or $ChangedOps -or $PlanOnly) -and $Mode -ne 'Delta') {throw 'Map and action selection requires Delta'}
if ($SampleOps -and (!$ChangedOps -or $Resume -or $Pairs -or $CompileOnly)) {throw 'SampleOps requires ChangedOps and cannot resume, force pairs or just compile'}
if ($PlanOnly -and ($Resume -or $CompileOnly)) {throw 'PlanOnly cannot resume or just compile'}
if ($Mode -eq 'Landing') {
    if ($Ids -notmatch '\A[1-9][0-9]{4}\z' -or $Resume -or $Pairs -or $Prior) {throw 'Landing requires one quest ID only'}
} elseif ($Mode -in 'WaterBatch','DutySteps','SoloSteps','EscortSteps','DialogueSteps') {
    if ($Resume) {throw 'This alternate check cannot resume default-profile results'}
} elseif ($Mode -ne 'Delta' -and ($Ids -or $Resume)) {throw 'Use -Ids with Delta, Landing, DutySteps, EscortSteps, SoloSteps, DialogueSteps or WaterBatch'}
if ($Mode -eq 'Handoff' -and !$Pairs) {$Pairs='65899>65900,70839>70840'}
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
function Get-MsqInput([string]$Relative) {
    $path = $root
    foreach ($part in ($Relative -split '/')) {
        if ($part -in '', '.', '..' -or $part -notmatch '\A[a-zA-Z0-9_.-]+\z') { throw 'Invalid input path' }
        $path = Join-Path $path $part
        $item = Get-Item -LiteralPath $path
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected link in $Relative" }
    }
    $path
}
$net = Get-MsqInput 'work/engine_route/dotnet/dotnet.exe'
$feed = Get-MsqInput 'work/engine_route/nuget'
$base = Get-MsqInput 'work/e27/suite/results'
$offline = Get-MsqInput 'work/codex/integration/route-qb59/geometry/NuGet.Config'
$proj = Get-MsqInput 'work/codex/integration/msq-delta/MsqDelta.csproj'
$assemblies = @{}
$package = ''
if ($Stage) {
    $package = Get-MsqInput "work/e27/suite/$Stage/package"
    $manifest = Get-Content -LiteralPath (Get-MsqInput "work/e27/suite/$Stage/package/manifest.json") -Raw | ConvertFrom-Json
    if ($manifest.release -cnotmatch '\Av2-[a-f0-9]{16}\z') { throw 'Unexpected release identifier' }
    foreach ($component in 'OriginalFront','Server','Combat','Runs','Geometry') {
        $file = "Reimagined.$component.dll"
        $inputDll = Get-MsqInput "work/e27/suite/$Stage/package/$file"
        $hash = $manifest.sha256.$file
        if ($hash -notmatch '\A[a-f0-9]{64}\z' -or (Get-FileHash -LiteralPath $inputDll).Hash -ne $hash) {
            throw "Package manifest mismatch for $file"
        }
        $assemblies[$file] = $hash
    }
}
$out = Join-Path $base ('msq-host-' + [guid]::NewGuid().ToString('N'))
$dir = New-Item -ItemType Directory -Path $out
if ($dir.FullName -ne $out -or ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unexpected output' }
Write-Output $dir.Name
$envMap = @{
    DOTNET_CLI_HOME=$out; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_NOLOGO='1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_PROCESSOR_COUNT='2'; DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out
    DOTNET_ROOT=(Split-Path -Parent $net); DOTNET_MULTILEVEL_LOOKUP='0'
    NUGET_PACKAGES=(Join-Path $out 'nuget'); NuGetAudit='false'
    NUGET_HTTP_CACHE_PATH=(Join-Path $out 'nuget-http')
    APPDATA=(Join-Path $out 'roaming'); LOCALAPPDATA=(Join-Path $out 'local')
    REIMAGINED_SAVE_VERIFY='1'; MSBuildEnableWorkloadResolver='false'
}
foreach ($key in 'APPDATA','LOCALAPPDATA') { [void][IO.Directory]::CreateDirectory($envMap[$key]) }
$old = @{}
Push-Location -LiteralPath $root
try {
    foreach ($entry in (Get-ChildItem Env:)) {
        if ($entry.Name -match '^(OF|REIMAGINED|FFXIV)_' -or $entry.Name -in 'ServerV2','HostPackage') {
            $old[$entry.Name] = $entry.Value
            [Environment]::SetEnvironmentVariable($entry.Name, $null, 'Process')
        }
    }
    foreach ($key in $envMap.Keys) {
        if (-not $old.ContainsKey($key)) { $old[$key] = [Environment]::GetEnvironmentVariable($key, 'Process') }
        [Environment]::SetEnvironmentVariable($key, $envMap[$key], 'Process')
    }
    $buildLog = Join-Path $out 'build.log'
    & $net build $proj -c Release --configfile $offline --source $feed --artifacts-path $out --disable-build-servers "-p:HostPackage=$package" -p:UseSharedCompilation=false -p:NuGetAudit=false -v:q -m:1 *> $buildLog
    if ($LASTEXITCODE) { Get-Content -LiteralPath $buildLog -Tail 12; throw 'build failed' }
    $bin = Join-Path $out 'bin/MsqDelta/release'
    $dll = Join-Path $bin 'MsqDelta.dll'
    foreach ($file in $assemblies.Keys) {
        if ((Get-FileHash -LiteralPath (Join-Path $bin $file)).Hash -ne $assemblies[$file]) {
            throw "Test binary differs from package for $file"
        }
    }
    if ($Stage) { Write-Output "Verified five assemblies for $($manifest.release)" }

    if ($CompileOnly) { Write-Output 'PASS compilation only. No host executed.'; return }

    $callArgs = @($Mode.ToLowerInvariant(), ($Stage ? $Stage : 'source'), ($Prior ? $Prior : '-'), ($Ids ? $Ids : '-'), ($WithHandoffs ? 'auto' : ($Pairs ? $Pairs : '-')))
    if ($Mode -eq 'Delta') {
        $callArgs += @(($Resume ? $Resume : '-'), ($ChangedMaps ? $ChangedMaps : '-'),
            ($ChangedOps ? $ChangedOps : '-'), ($SampleOps ? ($PlanOnly ? 'sample-plan' : 'sample') : ($PlanOnly ? 'plan' : 'run')))
    }
    & $net $dll @callArgs
    if($LASTEXITCODE){throw 'MSQ focused checks failed. See the isolated test result.'}
} finally {
    Pop-Location
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key, $old[$key], 'Process') }
}
