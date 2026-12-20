#requires -Version 7.0
# No caller-supplied profile, save path, network endpoint or authorization override.
[CmdletBinding(DefaultParameterSetName='Quest')]
param(
    [Parameter(Mandatory)][ValidatePattern('\Av2-[a-z0-9_-]{6,40}\z')][string]$Stage,
    [Parameter(Mandatory,ParameterSetName='Quest')][ValidateRange(65536,99999)][int]$Quest,
    [Parameter(ParameterSetName='Quest')][ValidateRange(0,255)][int]$Seq,
    [Parameter(Mandatory,ParameterSetName='Jobs')][switch]$Jobs,
    [Parameter(Mandatory,ParameterSetName='Index')][switch]$MapIndex,
    [Parameter(Mandatory,ParameterSetName='Travel')][switch]$Travel,
    [Parameter(ParameterSetName='Travel')][switch]$ReviewPops,
    [Parameter(ParameterSetName='Travel')][switch]$Heavensward
)
$ErrorActionPreference='Stop'
$goal = if ($PSBoundParameters.ContainsKey('Seq')) { "$Seq" } else { '-' }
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
if ($tool -notin 'work/codex/cache/msq28-focus','work/codex/integration/msq-focus') {throw 'Unexpected test directory'}
$proj = Get-MsqInput "$tool/MsqFocus.csproj"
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
    $bin = Join-Path $out 'bin/MsqFocus/release'
    $dll = Join-Path $bin 'MsqFocus.dll'
    foreach ($file in $assemblies.Keys) {
        if ((Get-FileHash -LiteralPath (Join-Path $bin $file)).Hash -ne $assemblies[$file]) {
            throw "Test binary differs from package for $file"
        }
    }
    if ($MapIndex) {
        Write-Output $dir.Name
        & $net $dll $Stage map-index
        if ($LASTEXITCODE) { throw "Map index check failed. See $($dir.Name)/travel.log" }
        return
    }
    if ($Travel) {
        Write-Output $dir.Name
        $travelMode = if ($ReviewPops) { if ($Heavensward) { 'travel-hw' } else { 'travel-pops' } }
                      elseif ($Heavensward) { 'chapter-hw' } else { 'travel' }
        & $net $dll $Stage $travelMode
        if ($LASTEXITCODE) { throw "Travel check failed. See $($dir.Name)/travel.log" }
        return
    }
    if ($Jobs) {
        Write-Output $dir.Name
        & $net $dll $Stage jobs
        if ($LASTEXITCODE) { throw "Job check failed. See $($dir.Name)/hw-job.log" }
        return
    }
    & $net $dll @($Stage,"$Quest",$goal,"$($watch.ElapsedMilliseconds)")
    if($LASTEXITCODE){throw "Focus check failed. See $($dir.Name)/focus.log"}
} finally {
    Pop-Location
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key, $old[$key], 'Process') }
}
