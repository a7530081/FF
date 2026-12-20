#requires -Version 7.0
# No caller-supplied profile, save path, network endpoint or authorization override.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('\Av2-[a-z0-9_-]{6,40}\z')][string]$Stage,
    [Parameter(Mandatory)][ValidateSet('68022','68023')][string]$Quest,
    [switch]$Dive
)
$ErrorActionPreference='Stop'
$goal = if ($Dive) { 'dive' } else { 'off' }
$watch=[Diagnostics.Stopwatch]::StartNew()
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
$tool = [IO.Path]::GetRelativePath($root, $PSScriptRoot).Replace('\','/')
if ($tool -notin 'work/codex/cache/msq28-focus-extra','work/codex/integration/msq-focus') {throw 'Unexpected test directory'}
$helper = if ($tool -eq 'work/codex/integration/msq-focus') {
    Get-MsqInput "$tool/ruby-focus.ps1"
} else {
    Get-MsqInput 'work/codex/cache/arr28-profiles/ruby-focus.ps1'
}
. $helper
$opt = Assert-RubyFocusProfile -ProjectRoot $root -Dive:$Dive 6>$null
if ($opt -isnot [System.Collections.IDictionary] -or $opt.Count -ne [int]$Dive.IsPresent -or
    ($Dive -and $opt['OF_DIVE'] -cne '1')) { throw 'Invalid Ruby pilot profile' }
$proj = Get-MsqInput "$tool/MsqWater.csproj"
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
Write-Verbose $dir.Name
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
    # Keep compiler-relative sources anchored at this project even under the sandbox.
    Push-Location -LiteralPath $PSScriptRoot
    try {
        & $net build $proj -c Release --configfile $offline --source $feed --artifacts-path $out --disable-build-servers "-p:HostPackage=$package" -p:UseSharedCompilation=false -p:NuGetAudit=false -v:q -m:1 *> $buildLog
        $buildStatus=$LASTEXITCODE
    } finally { Pop-Location }
    if ($buildStatus) { Get-Content -LiteralPath $buildLog -Tail 12; throw 'build failed' }
    $bin = Join-Path $out 'bin/MsqWater/release'
    $dll = Join-Path $bin 'MsqWater.dll'
    foreach ($file in $assemblies.Keys) {
        if ((Get-FileHash -LiteralPath (Join-Path $bin $file)).Hash -ne $assemblies[$file]) {
            throw "Test binary differs from package for $file"
        }
    }
    Invoke-WithProjectContent $opt {
        & $net $dll @($Stage,"$Quest",$goal,"$($watch.ElapsedMilliseconds)")
        if($LASTEXITCODE){throw "Water check failed. See $($dir.Name)/water.log"}
    }
} finally {
    Pop-Location
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key, $old[$key], 'Process') }
}
