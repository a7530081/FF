#requires -Version 7.0
[CmdletBinding(DefaultParameterSetName='Source')]
param(
    [Parameter(ParameterSetName='Package',Mandatory=$true)]
    [ValidatePattern('^v2-[a-z0-9_-]{8}$')][string]$Stage,
    [Parameter(ParameterSetName='Source')][switch]$Source,
    [ValidateSet('control','success','wipe','all')][string]$Case='control'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$base = Join-Path $root 'work/e27/suite/results'
$out = Join-Path $base ('thunder-host-' + [Guid]::NewGuid().ToString('N'))
$mode = if ($Stage) { $Stage } else { 'source' }
$package = if ($Stage) { Join-Path $root "work/e27/suite/$Stage/package" } else { '' }
$assemblies = @('Reimagined.OriginalFront.dll','Reimagined.Server.dll','Reimagined.Runs.dll','Reimagined.Combat.dll','Reimagined.Geometry.dll')

function Assert-ThunderStage([string]$Directory) {
    $found = @(Get-ChildItem -LiteralPath $Directory -File -Filter 'Reimagined.*.dll')
    if ($found.Count -ne $assemblies.Count) { throw "Unexpected host assembly set" }
    foreach ($file in $assemblies) {
        $dll = Get-Item -LiteralPath (Join-Path $Directory $file)
        if ($dll.LinkType -or ($dll.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            $manifest.sha256.$file -notmatch '^[0-9a-f]{64}$' -or
            (Get-FileHash -LiteralPath $dll.FullName -Algorithm SHA256).Hash -ne $manifest.sha256.$file) {
            throw "Assembly mismatch $file"
        }
    }
}

if ($Stage) {
    $metadata = Join-Path $package 'manifest.json'
    for ($path=$metadata; $path.Length -ge $root.Length; $path=Split-Path -Path $path -Parent) {
        $item = Get-Item -Force -LiteralPath $path
        if ($item.FullName -ne $path -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Invalid package path"
        }
    }
    $manifest = Get-Content -LiteralPath $metadata -Raw | ConvertFrom-Json
    if ($manifest.release -notmatch '^v2-[0-9a-f]{16}$' -or $manifest.selftest -notmatch '^SELFTEST ([1-9][0-9]*)/\1$') {
        throw 'Ineligible package'
    }
    Assert-ThunderStage $package
    Write-Output "STAGE $Stage release=$($manifest.release) $($manifest.selftest) SHA256=5/5"
}
if ((Test-Path -LiteralPath $out) -or ((Test-Path -LiteralPath $base) -and
    ((Get-Item -LiteralPath $base).Attributes -band [IO.FileAttributes]::ReparsePoint))) {
    throw 'Invalid suite directory'
}
[void][IO.Directory]::CreateDirectory($out)
$settings = @{
    REIMAGINED_STATION_TMP=(Join-Path $out 'tmp/station-checks')
    DOTNET_ROOT=(Split-Path -Parent $net); DOTNET_CLI_HOME=$out
    DOTNET_NOLOGO='1'; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_PROCESSOR_COUNT='3'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out; APPDATA=$out; LOCALAPPDATA=$out
    NUGET_PACKAGES=(Join-Path $out 'packages')
}

function Invoke-ThunderHostCheck([string[]]$Arguments) {
    $proc = [Diagnostics.ProcessStartInfo]::new($net)
    $proc.WorkingDirectory=$out
    $proc.UseShellExecute=$false
    $proc.CreateNoWindow=$true
    $proc.RedirectStandardOutput=$true
    $proc.RedirectStandardError=$true
    foreach ($key in @($proc.Environment.Keys)) {
        if ($key -match '^(OF|REIMAGINED|FFXIV|NUGET)_') { [void]$proc.Environment.Remove($key) }
    }
    foreach ($key in $settings.Keys) { $proc.Environment[$key]=$settings[$key] }
    foreach ($entry in $Arguments) { $proc.ArgumentList.Add($entry) }
    $child = [Diagnostics.Process]::Start($proc)
    try {
        $stdout = $child.StandardOutput.ReadToEndAsync()
        $stderr = $child.StandardError.ReadToEndAsync()
        if (!$child.WaitForExit(480000)) { $child.Kill($true); throw 'Timed out' }
        foreach ($pipe in $stdout,$stderr) {
            $message=$pipe.GetAwaiter().GetResult()
            if ($message) { Write-Output $message.TrimEnd() }
        }
        if ($child.ExitCode) { throw "Thunder host checks failed ($($child.ExitCode))" }
    } finally { $child.Dispose() }
}

Write-Output (Split-Path -Leaf $out)
Invoke-ThunderHostCheck @('build',(Join-Path $PSScriptRoot 'ThunderHost.csproj'),
    '--configfile',(Join-Path $PSScriptRoot '../duty-77/NuGet.Config'),
    '--source',(Join-Path $root 'work/engine_route/nuget'),'-c','Release','--artifacts-path',$out,
    '--disable-build-servers','-m:1','-v:q','-p:UseSharedCompilation=false','-p:NuGetAudit=false',"-p:PackageDir=$package")
$bin = Join-Path $out 'bin/ThunderHost/release'
if ($Stage) { Assert-ThunderStage $bin }
$cases = if ($Case -eq 'all') { @('control','success','wipe') } else { @($Case.ToLowerInvariant()) }
foreach ($scenario in $cases) {
    Write-Output "Scenario $scenario"
    Invoke-ThunderHostCheck @((Join-Path $bin 'ThunderHost.dll'),$root,$mode,$scenario)
}
if ($Stage) {
    Assert-ThunderStage $package
    Assert-ThunderStage $bin
    Write-Output "PASS package and executed assembly sets match after run"
}
