#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidateSet('Full','Probe','Disabled','Batch','Minimum','Matrix','Restart')][string]$Mode = 'Full',
    [ValidatePattern('^v2-[a-z0-9_-]{6,40}$')][string]$Stage
)
# This entry point only runs a small console checker. It never calls Program.Main,
# starts a listener, uses the launcher or accepts a character path.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
function Get-ArchonPath([string]$Name) {
    $current = $root
    foreach ($part in ($Name -split '/')) {
        if ($part -in '', '.', '..' -or $part -notmatch '^[a-zA-Z0-9_.-]+$') { throw 'Invalid component' }
        $current = Join-Path $current $part
        $item = Get-Item -LiteralPath $current -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected path alias' }
    }
    $current
}
$net = Get-ArchonPath 'work/engine_route/dotnet/dotnet.exe'
$feed = Get-ArchonPath 'work/engine_route/nuget'
$offline = Get-ArchonPath 'work/codex/integration/route-qb59/geometry/NuGet.Config'
$project = Get-ArchonPath 'work/codex/integration/archon-live-host/ArchonHost.csproj'
$base = Get-ArchonPath 'work/e27/suite/results'
$work = Join-Path $base ('archon-live-host-' + [Guid]::NewGuid().ToString('N'))
[void](New-Item -Path $work -ItemType Directory)
Write-Output ('Output ' + (Split-Path $work -Leaf))
$envMap = @{
    DOTNET_ROOT = (Split-Path -Parent $net)
    DOTNET_CLI_HOME = (Join-Path $work 'home')
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = '0'
    DOTNET_MULTILEVEL_LOOKUP = '0'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_NOLOGO = '1'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_PROCESSOR_COUNT = '2'
    DOTNET_DbgEnableMiniDump = '0'
    APPDATA = (Join-Path $work 'home/roaming')
    LOCALAPPDATA = (Join-Path $work 'home/local')
    MSBuildEnableWorkloadResolver = 'false'
    NUGET_PACKAGES = (Join-Path $work 'packages')
    NUGET_HTTP_CACHE_PATH = (Join-Path $work 'nuget-http')
    TEMP = (Join-Path $work 'tmp')
    TMP = (Join-Path $work 'tmp')
    REIMAGINED_SAVE_VERIFY = '1'
}
foreach ($key in 'APPDATA','LOCALAPPDATA','TEMP','NUGET_PACKAGES') {
    [void][IO.Directory]::CreateDirectory($envMap[$key])
}
function Invoke-ArchonCheck([string[]]$Arguments, [string]$OutputPath = $work) {
    $info = [Diagnostics.ProcessStartInfo]::new($net)
    $info.WorkingDirectory = $OutputPath
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    foreach ($key in @($info.Environment.Keys)) {
        if ($key -match '^(OF|REIMAGINED|NUGET|FFXIV)_' -or $key -eq 'ServerV2') { [void]$info.Environment.Remove($key) }
    }
    foreach ($key in $envMap.Keys) { $info.Environment[$key] = $envMap[$key] }
    foreach ($arg in $Arguments) { $info.ArgumentList.Add($arg) }
    $child = [Diagnostics.Process]::Start($info)
    try {
        $stdout = $child.StandardOutput.ReadToEndAsync()
        $stderr = $child.StandardError.ReadToEndAsync()
        if (-not $child.WaitForExit(600000)) { $child.Kill($true); throw 'Archon check timed out' }
        foreach ($stream in $stdout, $stderr) {
            $text = $stream.GetAwaiter().GetResult().TrimEnd()
            if ($text) { Write-Output $text }
        }
        if ($child.ExitCode -ne 0) { throw "Archon check failed ($($child.ExitCode))" }
    } finally { $child.Dispose() }
}
$build = @('build',$project,'--configfile',$offline,'--source',$feed,'--artifacts-path',$work,'--disable-build-servers',
    '-m:1','-c','Release','-v:q','-p:NuGetAudit=false','-p:UseSharedCompilation=false')
$release = 'source'
if ($Stage) {
    $package = Get-ArchonPath "work/e27/suite/$Stage/package"
    $manifest = Get-Content -LiteralPath (Get-ArchonPath "work/e27/suite/$Stage/package/manifest.json") -Raw | ConvertFrom-Json
    if ($manifest.release -notmatch '^v2-[a-f0-9]{16}$') { throw 'Invalid release name' }
    $release = $manifest.release
    $build += "-p:HostPackage=$package"
}
Invoke-ArchonCheck $build
$bin = Join-Path $work 'bin/ArchonHost/release'
if ($Stage) {
    foreach ($assembly in 'OriginalFront','Combat','Server','Runs','Geometry') {
        $file = "Reimagined.$assembly.dll"
        $source = Get-ArchonPath "work/e27/suite/$Stage/package/$file"
        $digest = $manifest.sha256.$file
        if ($digest -notmatch '^[a-f0-9]{64}$' -or (Get-FileHash -LiteralPath $source).Hash -ne $digest -or
            (Get-FileHash -LiteralPath (Join-Path $bin $file)).Hash -ne $digest) { throw 'Incorrect host module' }
    }
    Write-Output "Package $release verified 5 assemblies"
}
$checker = Join-Path $bin 'ArchonHost.dll'
$matrix = $Mode -eq 'Matrix'
if ($Mode -eq 'Batch' -or $matrix) {
    # One build for both configurations, with distinct processes, logs and test careers.
    $disabled = Join-Path $base ('archon-live-host-' + [Guid]::NewGuid().ToString('N'))
    [void](New-Item -Path $disabled -ItemType Directory)
    Write-Output ('Disabled output ' + (Split-Path $disabled -Leaf))
    Invoke-ArchonCheck @($checker,$root,'disabled',$release) $disabled
    $Mode = 'Full'
}
Invoke-ArchonCheck @($checker,$root,$Mode.ToLowerInvariant(),$release)
if ($matrix) {
    $minimum = Join-Path $base ('archon-live-host-' + [Guid]::NewGuid().ToString('N'))
    [void](New-Item -Path $minimum -ItemType Directory)
    Write-Output ('Minimum output ' + (Split-Path $minimum -Leaf))
    Invoke-ArchonCheck @($checker,$root,'minimum',$release) $minimum
}
