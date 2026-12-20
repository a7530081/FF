#requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(ParameterSetName="Package", Mandatory=$true)][ValidatePattern('^v2-[a-z0-9_-]{8}$')][string]$Stage,
    [Parameter(ParameterSetName="Source", Mandatory=$true)][switch]$Source,
    [ValidateSet('v2-hn1a59ea')][string]$LegacyStage
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$nuget = Join-Path $root 'work/engine_route/nuget'
$folder = Join-Path $root 'work/e27/suite/results'
$label = if ($Source) { 'source' } else { $Stage }
$package = if ($Source) { $null } else { Join-Path $root "work/e27/suite/$Stage/package" }
$out = Join-Path $folder ('duty-first-clear-' + [Guid]::NewGuid().ToString('N'))
foreach ($file in $net,$nuget,$folder,$package,$PSScriptRoot) {
    if (!$file) { continue }
    for ($path=$file; $path.Length -ge $root.Length; $path=Split-Path -Path $path -Parent) {
        $item=Get-Item -Force -LiteralPath $path
        if ($item.FullName -ne $path -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unexpected path' }
    }
}
$manifest=$null
if (!$Source) { $manifest=Get-Content -Raw -LiteralPath (Join-Path $package 'manifest.json') | ConvertFrom-Json }
$assemblies=@('Reimagined.OriginalFront','Reimagined.Server','Reimagined.Runs','Reimagined.Combat','Reimagined.Geometry')
if (!$Source -and ($manifest.release -notmatch '^v2-[0-9a-f]{16}$' -or $manifest.selftest -notmatch '^SELFTEST (\d+)/\1$')) {throw 'Incomplete package'}
function Assert-Package([string]$Directory,$Expected=$manifest) {
    if ((Get-ChildItem -File -LiteralPath $Directory -Filter 'Reimagined.*.dll').Count -ne $assemblies.Count) {throw 'Assembly set'}
    foreach ($assembly in $assemblies) {
        $file=$assembly + '.dll'
        $dll=Get-Item -LiteralPath (Join-Path $Directory $file)
        if ($dll.LinkType -or ($dll.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            (Get-FileHash -LiteralPath $dll.FullName).Hash -ne $Expected.sha256.$file) { throw "Assembly drift $file" }
    }
    foreach ($id in 2,3,4) {
        $key="data/original-client/duties/cfc-$id.json"
        $data=Get-Item -LiteralPath (Join-Path $root $key)
        if ($data.LinkType -or (Get-FileHash -LiteralPath $data.FullName).Hash -ne $Expected.externalSha256.$key) {
            throw "Duty data drift $key"
        }
    }
}
if (!$Source) { Assert-Package $package }
if ($LegacyStage) {
    $legacy=Join-Path $root "work/e27/suite/$LegacyStage/package"
    if ((Get-Item -LiteralPath $legacy).LinkType -or (Get-Item -LiteralPath (Split-Path $legacy -Parent)).LinkType) {throw 'Unexpected legacy path'}
    $legacyManifest=Get-Content -Raw -LiteralPath (Join-Path $legacy 'manifest.json') | ConvertFrom-Json
    if ($legacyManifest.release -ne 'v2-6b12dbec55250cb5') {throw 'Wrong legacy release'}
    Assert-Package $legacy $legacyManifest
}
if (Test-Path -LiteralPath $out) { throw 'Reused scratch directory' }
[void][IO.Directory]::CreateDirectory($out)
Write-Output ("{0} {1} {2}" -f (Split-Path $out -Leaf),$label,$manifest.release)
$local = @{
    DOTNET_ROOT=(Split-Path -Parent $net); DOTNET_CLI_HOME=$out
    DOTNET_NOLOGO='1'; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_PROCESSOR_COUNT='2'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out; APPDATA=$out; LOCALAPPDATA=$out
    NUGET_PACKAGES=(Join-Path $out 'packages'); NUGET_HTTP_CACHE_PATH=(Join-Path $out 'nuget-http')
    OF_DUTY='1'; OF_DUTY_COMBAT='0'; OF_PARALLEL_WALK_GRAPH='1'; REIMAGINED_SAVE_VERIFY='1'
}
function Invoke-FirstClear([string]$Label,[string[]]$Arguments) {
    $config = [Diagnostics.ProcessStartInfo]::new($net)
    $config.WorkingDirectory = $out
    $config.UseShellExecute = $false
    $config.CreateNoWindow = $true
    $config.StandardOutputEncoding = $config.StandardErrorEncoding = [Text.Encoding]::UTF8
    $config.RedirectStandardOutput = $config.RedirectStandardError = $true
    foreach ($k in @($config.Environment.Keys)) {
        if ($k -match '^(OF|REIMAGINED|FFXIV|NUGET)_') { [void]$config.Environment.Remove($k) }
    }
    foreach ($k in $local.Keys) { $config.Environment[$k]=$local[$k] }
    foreach ($arg in $Arguments) { $config.ArgumentList.Add($arg) }
    $child=[Diagnostics.Process]::Start($config)
    try {
        $stdout=$child.StandardOutput.ReadToEndAsync()
        $stderr=$child.StandardError.ReadToEndAsync()
        if (!$child.WaitForExit(1200000)) { $child.Kill($true); throw 'Duty first clear timed out' }
        $lines=$stdout.GetAwaiter().GetResult() + [Environment]::NewLine + $stderr.GetAwaiter().GetResult()
        $log=Join-Path $out ($Label+'.log')
        [IO.File]::WriteAllText($log,$lines)
        if ($child.ExitCode) { Get-Content -LiteralPath $log -Tail 14; throw "$Label failed" }
        Select-String -LiteralPath $log -Pattern '^(DUTY_TEST|PASS|FAIL) ' | ForEach-Object { $_.Line }
    } finally { $child.Dispose() }
}
Invoke-FirstClear 'build' @('build',(Join-Path $PSScriptRoot 'FirstClear.csproj'),
    '--configfile',(Join-Path $PSScriptRoot 'NuGet.Config'),'--source',$nuget,
    '-c','Release','--artifacts-path',$out,'--disable-build-servers','-m:1','-v:q',
    '-p:UseSharedCompilation=false','-p:NuGetAudit=false',"-p:PackageDir=$package")
$bin=Join-Path $out 'bin/FirstClear/release'
if (!$Source) { Assert-Package $bin }
function Invoke-DutyPhase([string]$Lane,[string]$Phase,[string]$Store) {
    $dir = if ($Phase -eq 'legacy') { $legacyBin } else { $bin }
    $expected = if ($Phase -eq 'legacy') { $legacyManifest } else { $manifest }
    if ($expected) { Assert-Package $dir $expected }
    Invoke-FirstClear "$Lane-$Phase" @((Join-Path $dir 'FirstClear.dll'),$root,$Lane,$Phase,$Store)
    if (!(Select-String -Quiet -LiteralPath (Join-Path $out "$Lane-$Phase.log") -Pattern "^DUTY_TEST $Lane/$Phase checks=[1-9][0-9]* mismatches=[0-9]+$")) {
        throw "Missing completion marker for $Lane/$Phase"
    }
    if ($expected) { Assert-Package $dir $expected }
}
foreach ($mode in 'off','on') {
    Invoke-DutyPhase $mode 'seed' $mode
    Invoke-DutyPhase $mode 'resume' $mode
    Invoke-DutyPhase $mode 'toggle' $(if ($mode -eq 'off') {'on'} else {'off'})
}
if ($LegacyStage) {
    $legacyBin=Join-Path $out 'legacy-bin'
    [void][IO.Directory]::CreateDirectory($legacyBin)
    foreach ($name in 'FirstClear.dll','FirstClear.runtimeconfig.json','FirstClear.deps.json') {
        Copy-Item -LiteralPath (Join-Path $bin $name) -Destination $legacyBin
    }
    foreach ($assembly in $assemblies) {
        Copy-Item -LiteralPath (Join-Path $legacy ($assembly + '.dll')) -Destination $legacyBin
    }
    # Actual old binary writes the new scratch fixture. Never rewrite save JSON.
    foreach ($mode in 'on','off') {
        Invoke-DutyPhase "legacy-$mode" 'legacy' $mode
        Invoke-DutyPhase "legacy-$mode" 'upgrade' 'off'
        Invoke-DutyPhase "legacy-$mode" 'reopen' 'on'
    }
}
$logs=Get-ChildItem -LiteralPath $out -File -Filter '*.log'
$failed=$logs | Select-String -Pattern '^FAIL '
$counts=$logs | Select-String -Pattern '^DUTY_TEST (\S+) checks=(\d+) mismatches=(\d+)$' | ForEach-Object {
    [ordered]@{phase=$_.Matches[0].Groups[1].Value; checks=[int]$_.Matches[0].Groups[2].Value; mismatches=[int]$_.Matches[0].Groups[3].Value}
}
$total=($counts | ForEach-Object {$_.checks} | Measure-Object -Sum).Sum
$mismatches=($counts | ForEach-Object {$_.mismatches} | Measure-Object -Sum).Sum
[ordered]@{
    stage=$label; release=$manifest.release; legacyStage=$LegacyStage; checks=$total; mismatches=$mismatches; processes=$counts
} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $out 'summary.json') -Encoding utf8
if ($mismatches -ne @($failed).Count) { throw 'Mismatch count changed' }
if ($failed) {throw "First-clear mismatches $(@($failed).Count). See the per-process logs."}
Write-Output "PASS $label isolated duty first-clear cases $total checks"
