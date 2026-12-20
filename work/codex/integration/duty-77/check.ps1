#requires -Version 7.0
[CmdletBinding()]
param(
    [switch]$Classic,
    [switch]$StationTrial,
    [ValidatePattern('^[0-9a-f]{32}$')][string]$Relay
)
if ($Classic) { Write-Verbose '-Classic is accepted for compatibility only. This check uses the shared build.' }
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$folder = Join-Path $root 'work/e27/suite/results'
$out = Join-Path $folder ('duty-77-' + [Guid]::NewGuid().ToString('N'))
if ((Test-Path -LiteralPath $out) -or ((Test-Path -LiteralPath $folder) -and
    ((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint))) { throw 'Invalid suite directory' }
[void][IO.Directory]::CreateDirectory($out)
$settings = @{
    REIMAGINED_STATION_TMP=(Join-Path $out 'tmp/station-checks')
    DOTNET_ROOT=(Split-Path -Parent $net); DOTNET_CLI_HOME=$out
    DOTNET_NOLOGO='1'; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_PROCESSOR_COUNT='2'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out; APPDATA=$out; LOCALAPPDATA=$out
    NUGET_PACKAGES=(Join-Path $out 'packages')
}
function Invoke-Duty77Check([string[]]$Arguments) {
    $context = [Diagnostics.ProcessStartInfo]::new($net)
    $context.WorkingDirectory=$out
    $context.UseShellExecute=$false
    $context.CreateNoWindow=$true
    $context.RedirectStandardOutput=$true
    $context.RedirectStandardError=$true
    foreach ($key in @($context.Environment.Keys)) {
        if ($key -match '^(OF|REIMAGINED|FFXIV|NUGET)_') { [void]$context.Environment.Remove($key) }
    }
    foreach ($key in $settings.Keys) { $context.Environment[$key]=$settings[$key] }
    foreach ($arg in $Arguments) { $context.ArgumentList.Add($arg) }
    $child = [Diagnostics.Process]::Start($context)
    try {
        $stdout = $child.StandardOutput.ReadToEndAsync()
        $stderr = $child.StandardError.ReadToEndAsync()
        if (!$child.WaitForExit(180000)) { $child.Kill($true); throw 'Timed out' }
        foreach ($pipe in $stdout,$stderr) {
            $message=$pipe.GetAwaiter().GetResult()
            if ($message) { Write-Output $message.TrimEnd() }
        }
        if ($child.ExitCode) { throw "CFC 77 checks failed ($($child.ExitCode))" }
    } finally { $child.Dispose() }
}
Write-Output (Split-Path -Leaf $out)
$flags = @(
    '--configfile',(Join-Path $PSScriptRoot 'NuGet.Config'),
    '--source',(Join-Path $root 'work/engine_route/nuget'),'-c','Release','--artifacts-path',$out,
    '--disable-build-servers','-m:1','-v:q','-p:UseSharedCompilation=false','-p:NuGetAudit=false')
Invoke-Duty77Check (@('build',(Join-Path $PSScriptRoot 'Duty77.csproj')) + $flags)
$entry = Join-Path $out 'bin/Duty77/release/Reimagined.Server.Checks.dll'
if (!$Relay -or $StationTrial) { Invoke-Duty77Check @($entry,$root) }
if ($Relay) { Invoke-Duty77Check @($entry,$root,'--relay',$Relay) }
if ($StationTrial) {
    $test='Reimagined.StationTrial.Checks'
    Invoke-Duty77Check (@('build',(Join-Path $root "tests/$test/$test.csproj")) + $flags)
    Invoke-Duty77Check @((Join-Path $out "bin/$test/release/$test.dll"),$root)
}
