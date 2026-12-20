#requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(ParameterSetName="Package", Mandatory=$true)][ValidatePattern('^v2-[a-z0-9_-]{8}$')][string]$Stage,
    [Parameter(ParameterSetName="Source", Mandatory=$true)][switch]$Source,
    [switch]$Systems
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$net = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$nuget = Join-Path $root 'work/engine_route/nuget'
$folder = Join-Path $root 'work/e27/suite/results'
$label = if ($Source) { 'source' } else { $Stage }
$package = if ($Source) { $null } else { Join-Path $root "work/e27/suite/$Stage/package" }
$out = Join-Path $folder ('scholar-host-' + [Guid]::NewGuid().ToString('N'))
foreach ($file in $net,$nuget,$folder,$package,$PSScriptRoot) {
    if (!$file) { continue }
    for ($path=$file; $path.Length -ge $root.Length; $path=Split-Path -Path $path -Parent) {
        $item=Get-Item -Force -LiteralPath $path
        if ($item.FullName -ne $path -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unexpected path' }
    }
}
if (!$Source) {
    $doc=Get-Item -LiteralPath (Join-Path $package 'manifest.json')
    if ($doc.Length -gt 128KB -or ($doc.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Invalid manifest' }
    $manifest=Get-Content -Raw -LiteralPath $doc.FullName | ConvertFrom-Json
}
$assemblies=@('Reimagined.OriginalFront','Reimagined.Server','Reimagined.Runs','Reimagined.Combat','Reimagined.Geometry')
if (!$Source -and ($manifest.release -notmatch '^v2-[0-9a-f]{16}$' -or $manifest.selftest -notmatch '^SELFTEST (\d+)/\1$')) {throw 'Incomplete package'}
function Assert-Package([string]$Directory) {
    if ((Get-ChildItem -File -LiteralPath $Directory -Filter 'Reimagined.*.dll').Count -ne $assemblies.Count) {throw 'Assembly set'}
    foreach ($assembly in $assemblies) {
        $file=$assembly + '.dll'
        $dll=Get-Item -LiteralPath (Join-Path $Directory $file)
        if ($dll.LinkType -or ($dll.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            (Get-FileHash -LiteralPath $dll.FullName).Hash -ne $manifest.sha256.$file) { throw "Assembly drift $file" }
    }
}
if (!$Source) { Assert-Package $package }
if (Test-Path -LiteralPath $out) { throw 'Reused scratch directory' }
[void][IO.Directory]::CreateDirectory($out)
Write-Output ("{0} {1} {2}" -f (Split-Path $out -Leaf),$label,$manifest.release)
$local = @{
    DOTNET_ROOT=(Split-Path -Parent $net); DOTNET_CLI_HOME=$out
    DOTNET_NOLOGO='1'; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_PROCESSOR_COUNT='2'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    MSBuildEnableWorkloadResolver='false'; NuGetAudit='false'
    DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out; APPDATA=$out; LOCALAPPDATA=$out
    NUGET_PACKAGES=(Join-Path $out 'packages'); NUGET_HTTP_CACHE_PATH=(Join-Path $out 'nuget-http')
    OF_QUEST_LOCK_INTERIM='0'; REIMAGINED_SAVE_VERIFY='1'
}
if ($Systems) {
    $local.OF_LOCAL_SERVICES='systems'
} else {
    $local.OF_SOUL_CRYSTALS='1'
    $local.OF_CLASS_CHANGE='1'
}
function Invoke-ScholarCheck([string]$Label,[string[]]$Arguments) {
    $config = [Diagnostics.ProcessStartInfo]::new($net)
    $config.WorkingDirectory = $out
    $config.UseShellExecute = $false
    $config.CreateNoWindow = $true
    $config.StandardOutputEncoding = $config.StandardErrorEncoding = [Text.Encoding]::UTF8
    $config.RedirectStandardOutput = $config.RedirectStandardError = $true
    foreach ($k in @($config.Environment.Keys)) {
        if ($k -match '^(OF|REIMAGINED|FFXIV|NUGET)_') { [void]$config.Environment.Remove($k) }
    }
    foreach ($k in $local.Keys) { $config.Environment[$k]=$local[$k] }
    foreach ($arg in $Arguments) { $config.ArgumentList.Add($arg) }
    $child=[Diagnostics.Process]::Start($config)
    try {
        $stdout=$child.StandardOutput.ReadToEndAsync()
        $stderr=$child.StandardError.ReadToEndAsync()
        if (!$child.WaitForExit(1200000)) { $child.Kill($true); throw 'Scholar check timed out' }
        $lines=$stdout.GetAwaiter().GetResult() + [Environment]::NewLine + $stderr.GetAwaiter().GetResult()
        $log=Join-Path $out ($Label+'.log')
        [IO.File]::WriteAllText($log,$lines)
        if ($child.ExitCode) { Get-Content -LiteralPath $log -Tail 14; throw "$Label failed" }
        Select-String -LiteralPath $log -Pattern '^(SCH (report|manual-|legacy-)|PASS |OPEN )' | ForEach-Object { $_.Line }
    } finally { $child.Dispose() }
}
Invoke-ScholarCheck 'build' @('build',(Join-Path $PSScriptRoot 'ScholarHost.csproj'),
    '--configfile',(Join-Path $PSScriptRoot 'NuGet.Config'),'--source',$nuget,
    '-c','Release','--artifacts-path',$out,'--disable-build-servers','-m:1','-v:q',
    '-p:UseSharedCompilation=false','-p:NuGetAudit=false',"-p:PackageDir=$package")
$bin=Join-Path $out 'bin/ScholarHost/release'
if (!$Source) { Assert-Package $bin; Assert-Package $package }
Invoke-ScholarCheck 'check' @((Join-Path $bin 'ScholarHost.dll'),$root,$label)
if (!$Source) { Assert-Package $bin; Assert-Package $package }
