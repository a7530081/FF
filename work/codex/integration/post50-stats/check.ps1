#requires -Version 7.0
[CmdletBinding()]
param([Guid]$RunId=[Guid]::NewGuid())
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$net=Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$feed=Join-Path $root 'work/engine_route/nuget'
$results=Join-Path $root 'work/e27/suite/results'
foreach ($target in $net,$feed,$results,$PSScriptRoot) {
    for ($p=$target;$p.Length -ge $root.Length;$p=Split-Path -Parent $p) {
        $item=Get-Item -LiteralPath $p -Force
        if ($item.FullName -ne $p -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unexpected path' }
    }
}
$out=Join-Path $results ('post50-stats-'+$RunId.ToString('N'))
if (Test-Path -LiteralPath $out) { throw 'Fresh output required' }
[void][IO.Directory]::CreateDirectory($out)
Write-Output (Split-Path -Leaf $out)
$local=@{
    DOTNET_ROOT=(Split-Path -Parent $net); DOTNET_CLI_HOME=$out
    DOTNET_NOLOGO='1'; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_PROCESSOR_COUNT='2'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out; APPDATA=$out; LOCALAPPDATA=$out
    NUGET_PACKAGES=(Join-Path $out 'packages'); NUGET_HTTP_CACHE_PATH=(Join-Path $out 'nuget-http')
    REIMAGINED_SAVE_VERIFY='1'
}
function Invoke-StatCheck([string]$Label,[string[]]$Arguments) {
    $psi=[Diagnostics.ProcessStartInfo]::new($net)
    $psi.WorkingDirectory=$out
    $psi.UseShellExecute=$false
    $psi.CreateNoWindow=$true
    $psi.StandardOutputEncoding=$psi.StandardErrorEncoding=[Text.Encoding]::UTF8
    $psi.RedirectStandardOutput=$psi.RedirectStandardError=$true
    foreach ($key in @($psi.Environment.Keys)) {
        if ($key -match '^(OF|REIMAGINED|FFXIV|NUGET)_') { [void]$psi.Environment.Remove($key) }
    }
    foreach ($key in $local.Keys) { $psi.Environment[$key]=$local[$key] }
    foreach ($argument in $Arguments) { $psi.ArgumentList.Add($argument) }
    $child=[Diagnostics.Process]::Start($psi)
    try {
        $stdout=$child.StandardOutput.ReadToEndAsync()
        $stderr=$child.StandardError.ReadToEndAsync()
        if (!$child.WaitForExit(600000)) { $child.Kill($true); throw 'Stat check timed out' }
        $log=Join-Path $out ($Label+'.log')
        [IO.File]::WriteAllText($log,$stdout.GetAwaiter().GetResult()+[Environment]::NewLine+$stderr.GetAwaiter().GetResult())
        if ($child.ExitCode) { Get-Content -LiteralPath $log -Tail 16; throw "$Label failed" }
        Select-String -LiteralPath $log -Pattern '^(CHECK|PASS) ' | ForEach-Object { $_.Line }
    } finally { $child.Dispose() }
}
Invoke-StatCheck 'build' @('build',(Join-Path $PSScriptRoot 'Post50Stats.csproj'),
    '--configfile',(Join-Path $PSScriptRoot 'NuGet.Config'),'--source',$feed,
    '-c','Release','--artifacts-path',$out,'--disable-build-servers','-m:1','-v:q',
    '-p:UseSharedCompilation=false','-p:NuGetAudit=false')
Invoke-StatCheck 'check' @((Join-Path $out 'bin/Post50Stats/release/Post50Stats.dll'),$root)
