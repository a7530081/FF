#requires -Version 7.0
# Invoke Bridge.Load and Bridge.Handle only. Inputs are selected by numeric ID,
# no save path, fixture template, port, network endpoint or interactive UI.
[CmdletBinding(DefaultParameterSetName='Source')]
param(
    [Parameter(Mandatory,ParameterSetName='Stage')]
    [ValidatePattern('\Av2-[a-z0-9_-]{6,40}\z')][string]$Stage,
    [Parameter(Mandatory,ParameterSetName='Source')][switch]$Source,
    [ValidateSet('Smoke','All','Remaining','Selected','Terrain')][string]$Mode='Smoke',
    [ValidatePattern('\A[1-9][0-9]{4}(,[1-9][0-9]{4})*\z')][string]$Ids,
    [ValidatePattern('\Amsq-host-[a-f0-9]{32}\z')][string]$IncludeSmoke,
    [switch]$CompileOnly,
    [ValidateRange(1,4)][int]$Workers=1
)
$ErrorActionPreference='Stop'
if (($Mode -in 'Selected','Terrain') -ne [bool]$Ids) {throw 'Use -Ids only for Selected or Terrain'}
if ($Mode -eq 'Terrain' -and $Ids.Contains(',')) { throw 'Use a single offer for a collision report' }
if ($IncludeSmoke -and ($Mode -ne 'Remaining' -or !$Stage -or $CompileOnly)) {
    throw 'Use -IncludeSmoke only with a staged Remaining run'
}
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
$proj = Get-MsqInput 'work/codex/integration/msq-host/MsqHost.csproj'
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
    MSQ_HOST_SMOKE_ID=$IncludeSmoke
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
    $bin = Join-Path $out 'bin/MsqHost/release'
    $dll = Join-Path $bin 'MsqHost.dll'
    foreach ($file in $assemblies.Keys) {
        if ((Get-FileHash -LiteralPath (Join-Path $bin $file)).Hash -ne $assemblies[$file]) {
            throw "Test binary differs from package for $file"
        }
    }
    if ($Stage) { Write-Output "Verified five assemblies for $($manifest.release)" }

    if ($CompileOnly) { Write-Output 'PASS compilation only. No host executed.'; return }
    $m = $Mode.ToLowerInvariant()
    if ($m -eq 'terrain') {
        & $net $dll @('terrain', ($Stage ? $Stage : 'source'), $Ids, '0', '1')
        if ($LASTEXITCODE){throw 'Terrain diagnosis failed'}
        return
    }
    $runArgs = @($dll, $m, ($Stage ? $Stage : 'source'), ($Ids ? $Ids : '-'))
    # Each worker gets a distinct nonce and fresh careers. Layers are split
    # deterministically to avoid creating the same test character twice.
    if ($m -eq 'smoke' -or ($m -eq 'selected' -and $Ids.Split(',').Count -lt $Workers)) { $Workers=1 }
    $jobs = @()
    try {
        for($w=0;$w -lt $Workers;$w++){
            $info = [Diagnostics.ProcessStartInfo]::new($net)
            $info.WorkingDirectory = $root
            $info.UseShellExecute=$false
            $info.CreateNoWindow=$true
            $info.RedirectStandardOutput=$true
            $info.RedirectStandardError=$true
            foreach($value in ($runArgs + @("$w","$Workers"))){$info.ArgumentList.Add($value)}
            $child=[Diagnostics.Process]::Start($info)
            $jobs += @{Proc=$child;Out=$child.StandardOutput.ReadToEndAsync();Err=$child.StandardError.ReadToEndAsync()}
        }
        $failed=$false
        foreach($j in $jobs){
            $j.Proc.WaitForExit()
            Write-Output ($j.Out.GetAwaiter().GetResult())
            $stderr=$j.Err.GetAwaiter().GetResult()
            if($stderr){Write-Output $stderr}
            if($j.Proc.ExitCode -ne 0){$failed=$true}
        }
        if ($failed){throw 'MSQ host check failed. See the named isolated result directory.'}
        & $net $dll @('summary', ($Stage ? $Stage : 'source'), ($Ids ? $Ids : '-'), $m, "$Workers")
        if($LASTEXITCODE){throw 'Incomplete or inconsistent shard results'}
    }finally{
        foreach ($j in $jobs){$j.Proc.WaitForExit();$j.Proc.Dispose()}
    }
} finally {
    Pop-Location
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key, $old[$key], 'Process') }
}
