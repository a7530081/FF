#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidatePattern('^[a-f0-9]{32}$')][string]$Bucket = [Guid]::NewGuid().ToString('N'),
    [switch]$ServerV2
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../../..')).Path
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$suite = Join-Path $root 'work/e27/suite/results'
$parent = Join-Path $suite ('qb59-host-' + $Bucket)
foreach ($folder in $suite, $parent) {
    if ((Test-Path -LiteralPath $folder) -and
        ((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Expected a regular output folder'
    }
}
$run = [Guid]::NewGuid().ToString('N')
$output = Join-Path $parent $run
if (Test-Path -LiteralPath $output) { throw 'Output already exists' }
$settings = @{
    DOTNET_ROOT = Split-Path -Parent $dotnet
    DOTNET_CLI_HOME = Join-Path $output 'home'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
    DOTNET_MULTILEVEL_LOOKUP = '0'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_NOLOGO = '1'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_PROCESSOR_COUNT = '2'
    DOTNET_DbgEnableMiniDump = '0'
    APPDATA = Join-Path $output 'home/roaming'
    LOCALAPPDATA = Join-Path $output 'home/local'
    NUGET_PACKAGES = Join-Path $output 'packages'
    NUGET_HTTP_CACHE_PATH = Join-Path $output 'nuget-http'
    TEMP = Join-Path $output 'tmp'
    TMP = Join-Path $output 'tmp'
}
foreach ($name in 'TEMP','APPDATA','LOCALAPPDATA','NUGET_PACKAGES') {
    [void][IO.Directory]::CreateDirectory($settings[$name])
}
function Invoke-QbHost([string[]]$Arguments) {
    $context = [Diagnostics.ProcessStartInfo]::new($dotnet)
    $context.WorkingDirectory = $output
    $context.UseShellExecute = $false
    $context.CreateNoWindow = $true
    $context.RedirectStandardOutput = $true
    $context.RedirectStandardError = $true
    foreach ($key in @($context.Environment.Keys)) {
        if ($key -match '^(OF|REIMAGINED|FFXIV|NUGET)_' -or $key -eq 'ServerV2') { [void]$context.Environment.Remove($key) }
    }
    foreach ($key in $settings.Keys) { $context.Environment[$key] = $settings[$key] }
    foreach ($arg in $Arguments) { $context.ArgumentList.Add($arg) }
    $child = [Diagnostics.Process]::Start($context)
    try {
        $out = $child.StandardOutput.ReadToEndAsync()
        $err = $child.StandardError.ReadToEndAsync()
        if (-not $child.WaitForExit(300000)) { $child.Kill($true); throw 'Host check timed out' }
        $stdout = $out.GetAwaiter().GetResult()
        $stderr = $err.GetAwaiter().GetResult()
        if ($stdout) { Write-Output $stdout.TrimEnd() }
        if ($stderr) { Write-Output $stderr.TrimEnd() }
        if ($child.ExitCode -ne 0) { throw "Host check failed ($($child.ExitCode))" }
    } finally { $child.Dispose() }
}
Write-Output "Output work/e27/suite/results/qb59-host-$Bucket/$run"
$mode = if ($ServerV2) { 'v2' } else { 'default' }
Write-Output "Bridge build (shared BatchWriter, compatibility label $mode)"
$build = @('build', (Join-Path $PSScriptRoot 'Host.csproj'),
    '--configfile', (Join-Path $PSScriptRoot '../geometry/NuGet.Config'), '--source', (Join-Path $root 'work/engine_route/nuget'),
    '-c','Release','--artifacts-path',$output,'--disable-build-servers','-m:1','-v:q',
    '-p:NuGetAudit=false','-p:UseSharedCompilation=false')
Invoke-QbHost $build
Invoke-QbHost @((Join-Path $output 'bin/Host/release/Host.dll'),$root,$mode)
