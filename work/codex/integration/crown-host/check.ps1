#requires -Version 7.0
# One fresh character for each selected profile. No service, listener or UI.
param(
    [switch]$CheckSeed,
    [ValidateSet('uldah-crown','limsa-crown','gridania-crown','all')]
    [string]$Profile='uldah-crown',
    [ValidatePattern('\Av2-[a-z0-9_-]{6,40}\z')][string]$Stage
)
$ErrorActionPreference = 'Stop'
$Profile = $Profile.ToLowerInvariant()
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
function Get-CrownInput([string]$Relative) {
    $path = $root
    foreach ($part in ($Relative -split '/')) {
        if ($part -in '', '.', '..' -or $part -notmatch '\A[a-zA-Z0-9_.-]+\z') { throw 'Invalid input path' }
        $path = Join-Path $path $part
        $item = Get-Item -LiteralPath $path
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected link in $Relative" }
    }
    $path
}
$net = Get-CrownInput 'work/engine_route/dotnet/dotnet.exe'
$feed = Get-CrownInput 'work/engine_route/nuget'
$local = [IO.Path]::GetRelativePath($root,$PSScriptRoot).Replace('\','/')
if ($local -cnotin 'work/codex/cache/duty27-test66','work/codex/integration/crown-host') {throw 'unexpected probe'}
$base = if ($local -eq 'work/codex/cache/duty27-test66') { Get-CrownInput $local } else {Get-CrownInput 'work/e27/suite/results'}
$offline = Get-CrownInput 'work/codex/integration/route-qb59/geometry/NuGet.Config'
$proj = Get-CrownInput "$local/CrownHost.csproj"
$assemblies = @{}
$package = ''
if ($Stage) {
    $package = Get-CrownInput "work/e27/suite/$Stage/package"
    $manifest = Get-Content -LiteralPath (Get-CrownInput "work/e27/suite/$Stage/package/manifest.json") -Raw | ConvertFrom-Json
    if ($manifest.release -cnotmatch '\Av2-[a-f0-9]{16}\z') { throw 'Unexpected release identifier' }
    foreach ($component in 'OriginalFront','Server','Combat','Runs','Geometry') {
        $file = "Reimagined.$component.dll"
        $source = Get-CrownInput "work/e27/suite/$Stage/package/$file"
        $hash = $manifest.sha256.$file
        if ($hash -notmatch '\A[a-f0-9]{64}\z' -or (Get-FileHash -LiteralPath $source).Hash -ne $hash) {
            throw "Package manifest mismatch for $file"
        }
        $assemblies[$file] = $hash
    }
}
$out = Join-Path $base ('crown-host-' + [guid]::NewGuid().ToString('N'))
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
    & $net build $proj -c Release --configfile $offline --source $feed --artifacts-path $out --disable-build-servers "-p:HostPackage=$package" -p:UseSharedCompilation=false -p:NuGetAudit=false -v:q -m:2 *> $buildLog
    if ($LASTEXITCODE) { Get-Content -LiteralPath $buildLog -Tail 12; throw 'build failed' }
    $bin = Join-Path $out 'bin/CrownHost/release'
    $dll = Join-Path $bin 'CrownHost.dll'
    foreach ($file in $assemblies.Keys) {
        if ((Get-FileHash -LiteralPath (Join-Path $bin $file)).Hash -ne $assemblies[$file]) {
            throw "Test binary differs from package for $file"
        }
    }
    if ($Stage) { Write-Output "Verified five assemblies for $($manifest.release)" }
    $selected = if ($Profile -eq 'all') { 'uldah-crown','gridania-crown','limsa-crown' } else { $Profile }
    foreach ($case in $selected) {
        $inputs = @()
        if ($Stage) { $inputs += '--stage', $Stage }
        if ($CheckSeed) { $inputs += '--check-seed' }
        & $net $dll @inputs --profile $case
        if ($LASTEXITCODE) { throw "in-process check failed $case" }
    }
} finally {
    Pop-Location
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key, $old[$key], 'Process') }
}
