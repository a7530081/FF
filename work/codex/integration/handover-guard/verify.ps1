#requires -Version 7.0
param([switch]$Record)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$private = Join-Path $root 'work/e27/suite/handover-guard'
$cache = Join-Path $private 'local'
[void][IO.Directory]::CreateDirectory($cache)
[IO.File]::WriteAllText((Join-Path $private '.gitignore'), "*`n")

# The two builds use the same shipping sources. Only the synthetic checks
# select the legacy and proof-required modes independently.
function Invoke-DeliveryReplay([string[]]$Arguments) {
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
        if ($process.ExitCode -ne 0) { throw "Delivery check failed ($($process.ExitCode))" }
    } finally { $process.Dispose() }
}


foreach ($mode in 'original','proposal') {
    $trial = Join-Path $private $mode
    $artifacts = Join-Path $trial '.artifacts'
    foreach ($assembly in 'Reimagined.Runs','Reimagined.OriginalFront','Reimagined.OriginalFront/E27','Reimagined.Server','Reimagined.Combat','Reimagined.Geometry') {
        $folder = "src/$assembly"
        $dst = Join-Path $trial $folder
        [void][IO.Directory]::CreateDirectory($dst)
        $source = Get-ChildItem -LiteralPath (Join-Path $root $folder) -File |
            Where-Object { $_.Extension -in '.cs','.csproj' }
        foreach ($file in $source) {
            $text = [IO.File]::ReadAllText($file.FullName)
            $target = Join-Path $dst $file.Name
            if (![IO.File]::Exists($target) -or [IO.File]::ReadAllText($target) -cne $text) {
                [IO.File]::WriteAllText($target,$text)
            }
        }
    }
    Invoke-DeliveryReplay @('build','HandoverGuard.csproj','--artifacts-path',$artifacts,
        '-c','Release','--configfile','NuGet.Config','--disable-build-servers',
        "-p:TrialRoot=$trial",'-p:NuGetAudit=false','-p:UseSharedCompilation=false','-m:1','-v:q')
    Invoke-DeliveryReplay @((Join-Path $artifacts 'bin/HandoverGuard/release/HandoverGuard.dll'),$mode)
    foreach ($name in @("$mode.json") + $(if ($mode -eq 'original') { @('scope.csv') } else { @() })) {
        if (!$name) { continue }
        $actual = [IO.File]::ReadAllText((Join-Path $trial $name)) -replace "\r\n","`n"
        $receipt = Join-Path $PSScriptRoot $name
        if ($Record) {
            [IO.File]::WriteAllText($receipt, $actual)
        } elseif ($actual -cne ([IO.File]::ReadAllText($receipt) -replace "\r\n","`n")) {
            throw "Delivery check differs. Inspect $name in the private build folder."
        }
    }
}
