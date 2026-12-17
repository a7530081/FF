#requires -Version 7.0
[CmdletBinding()]
param([switch]$Smoke)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$output = Join-Path $root ('work/e27/suite/results/xq-field-objectives-' + [Guid]::NewGuid().ToString('N'))
$project = Join-Path $PSScriptRoot 'FieldObjectives.csproj'
$envForTest = @{
    APPDATA = Join-Path $output 'home/roaming'
    LOCALAPPDATA = Join-Path $output 'home/local'
    DOTNET_CLI_HOME = Join-Path $output 'home'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
    DOTNET_MULTILEVEL_LOOKUP = '0'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_NOLOGO = '1'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    NUGET_PACKAGES = Join-Path $output 'packages'
    NUGET_HTTP_CACHE_PATH = Join-Path $output 'nuget-http'
    REIMAGINED_SAVE_VERIFY = '1'
    TEMP = Join-Path $output 'tmp'
    TMP = Join-Path $output 'tmp'
}
foreach ($name in 'TEMP','APPDATA','LOCALAPPDATA','NUGET_PACKAGES') {
    [void][IO.Directory]::CreateDirectory($envForTest[$name])
}
function Invoke-ObjectiveCheck([string[]] $Arguments) {
    $context = [Diagnostics.ProcessStartInfo]::new($dotnet)
    $context.WorkingDirectory = $output
    $context.UseShellExecute = $false
    $context.RedirectStandardOutput = $true
    $context.RedirectStandardError = $true
    $context.CreateNoWindow = $true
    foreach ($key in @($context.Environment.Keys)) {
        if ($key -like 'OF_*' -or $key -like 'REIMAGINED_*') {
            [void]$context.Environment.Remove($key)
        }
    }
    foreach ($key in $envForTest.Keys) { $context.Environment[$key] = $envForTest[$key] }
    foreach ($arg in $Arguments) { $context.ArgumentList.Add($arg) }
    $child = [Diagnostics.Process]::Start($context)
    try {
        $stdout = $child.StandardOutput.ReadToEndAsync()
        $stderr = $child.StandardError.ReadToEndAsync()
        $child.WaitForExit()
        if ($stdout.Result) { Write-Output $stdout.Result.TrimEnd() }
        if ($stderr.Result) { Write-Output $stderr.Result.TrimEnd() }
        if ($child.ExitCode -ne 0) { throw "Field objective checks failed ($($child.ExitCode))." }
    } finally { $child.Dispose() }
}
Write-Host ('Isolated run ' + (Split-Path -Leaf $output))
Invoke-ObjectiveCheck @('build',$project,'--artifacts-path',$output,'-c','Release',
    '--configfile',(Join-Path $PSScriptRoot 'NuGet.Config'),'--disable-build-servers',
    '-p:NuGetAudit=false','-p:UseSharedCompilation=false','-m:1','-v:q')
Invoke-ObjectiveCheck @((Join-Path $output 'bin/FieldObjectives/release/Reimagined.OriginalFront.dll'),$root,$output,$(if ($Smoke) { 'smoke' } else { 'all' }))
