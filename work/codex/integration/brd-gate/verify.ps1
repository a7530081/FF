#requires -Version 7.0
param([switch]$Record)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$artifacts = Join-Path $PSScriptRoot '.artifacts'
$cache = Join-Path $artifacts 'local'
[void][IO.Directory]::CreateDirectory($cache)

function Invoke-BardOfflineCheck([string[]]$Arguments) {
    $config = [Diagnostics.ProcessStartInfo]::new($dotnet)
    $config.WorkingDirectory = $PSScriptRoot
    $config.UseShellExecute = $false
    $config.RedirectStandardOutput = $true
    $config.RedirectStandardError = $true
    $config.CreateNoWindow = $true
    foreach ($key in @($config.Environment.Keys)) {
        if ($key -like 'OF_*') { [void]$config.Environment.Remove($key) }
    }
    foreach ($key in 'DOTNET_CLI_HOME','APPDATA','LOCALAPPDATA','NUGET_PACKAGES','NUGET_HTTP_CACHE_PATH','TEMP','TMP') {
        $config.Environment[$key] = $cache
    }
    $config.Environment['DOTNET_CLI_TELEMETRY_OPTOUT'] = '1'
    $config.Environment['DOTNET_GENERATE_ASPNET_CERTIFICATE'] = 'false'
    $config.Environment['DOTNET_ADD_GLOBAL_TOOLS_TO_PATH'] = 'false'
    $config.Environment['DOTNET_NOLOGO'] = '1'
    $config.Environment['DOTNET_SKIP_FIRST_TIME_EXPERIENCE'] = '1'
    $config.Environment['DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE'] = 'true'
    foreach ($arg in $Arguments) { $config.ArgumentList.Add($arg) }
    $process = [Diagnostics.Process]::Start($config)
    try {
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        $process.WaitForExit()
        if ($stdout.Result) { Write-Output $stdout.Result.TrimEnd() }
        if ($stderr.Result) { Write-Output $stderr.Result.TrimEnd() }
        if ($process.ExitCode -ne 0) { throw "BRD check failed ($($process.ExitCode))" }
    } finally { $process.Dispose() }
}

Invoke-BardOfflineCheck @('build','BrdGate.csproj','--artifacts-path',$artifacts,
    '-c','Release','--configfile','NuGet.Config','--disable-build-servers',
    '-p:NuGetAudit=false','-p:UseSharedCompilation=false','-m:1','-v:q')
Invoke-BardOfflineCheck @((Join-Path $artifacts 'bin/BrdGate/release/BrdGate.dll'))
$actual = [IO.File]::ReadAllText((Join-Path $artifacts 'verified.json')) -replace "\r\n","`n"
$receipt = Join-Path $PSScriptRoot 'verified.json'
if ($Record) {
    [IO.File]::WriteAllText($receipt, $actual)
} elseif ($actual -cne ([IO.File]::ReadAllText($receipt) -replace "\r\n","`n")) {
    throw 'BRD receipt differs. Inspect .artifacts/verified.json.'
}
