#requires -Version 7.0
[CmdletBinding(DefaultParameterSetName='Source')]
param(
    [Parameter(ParameterSetName='Source')][switch]$FromSource,
    [Parameter(ParameterSetName='Package',Mandatory)]
    [ValidatePattern('^v2-[a-z0-9_-]{8,32}$')][string]$Build,
    [Parameter(ParameterSetName='Package',Mandatory)]
    [ValidatePattern('^v2-[0-9a-f]{16}$')][string]$Release
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
function Assert-GearPath([string]$Path) {
    $item=Get-Item -LiteralPath $Path -Force
    while ($null -ne $item) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {throw "Unexpected link $($item.Name)"}
        if ($item.FullName -eq $root) {return}
        $item=if ($item -is [IO.DirectoryInfo]) {$item.Parent} else {$item.Directory}
    }
    throw 'Outside project'
}
$folder=Join-Path $root 'work/e27/suite/results'
$net=Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
foreach ($path in $PSScriptRoot,$net,$folder) {Assert-GearPath $path}
if ($PSCmdlet.ParameterSetName -eq 'Package') {
    $package=Join-Path $root "work/e27/suite/$Build/package"
    $manifest=Join-Path $package 'manifest.json'
    Assert-GearPath $manifest
    $meta=Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json -AsHashtable
    if ($meta.release -cne $Release -or $meta.selftest -notmatch '^SELFTEST ([1-9]\d*)/\1$') {throw 'Missing verified release'}
}
function Assert-GearAssemblies([string]$Directory) {
    foreach ($part in 'Server','Runs','Combat','Geometry','OriginalFront') {
        $file="Reimagined.$part.dll"
        $path=Join-Path $Directory $file
        Assert-GearPath $path
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash -ne $meta.sha256[$file]) {throw "Version mismatch $file"}
    }
}
if ($PSCmdlet.ParameterSetName -eq 'Package') {Assert-GearAssemblies $package}
$nonce=[Guid]::NewGuid().ToString('N')
$out=Join-Path $folder "gear-purchase-$nonce"
if (Test-Path -LiteralPath $out) {throw 'Existing suite directory'}
[void](New-Item -ItemType Directory -Path $out)
$relay=Join-Path $out "relay-$nonce"
[void](New-Item -ItemType Directory -Path $relay)
Assert-GearPath $relay
Write-Output "BEGIN gear-purchase-$nonce"
$settings=@{
    DOTNET_ROOT=(Split-Path -Parent $net); DOTNET_CLI_HOME=$out
    DOTNET_NOLOGO='1'; DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_PROCESSOR_COUNT='2'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out; APPDATA=$out; LOCALAPPDATA=$out
    NUGET_PACKAGES=(Join-Path $out 'packages'); REIMAGINED_GEAR_OUTPUT=$out
    REIMAGINED_SAVE_VERIFY='1'; MSBuildEnableWorkloadResolver='false'; NuGetAudit='false'
}
function Invoke-GearCheck([string]$Name,[string]$WorkingDirectory,[string[]]$Arguments,[string]$Executable=$net) {
    $context=[Diagnostics.ProcessStartInfo]::new($Executable)
    $context.WorkingDirectory=$WorkingDirectory
    $context.UseShellExecute=$false
    $context.CreateNoWindow=$true
    $context.RedirectStandardOutput=$true
    $context.RedirectStandardError=$true
    foreach ($key in @($context.Environment.Keys)) {
        if ($key -match '^(OF|REIMAGINED|FFXIV|NUGET)_') {[void]$context.Environment.Remove($key)}
    }
    foreach ($key in $settings.Keys) {$context.Environment[$key]=$settings[$key]}
    if ($Name -eq 'thunder-profile') {$context.Environment['OF_ARR_PROFILE']='thunder-check'}
    foreach ($arg in $Arguments) {$context.ArgumentList.Add($arg)}
    $child=[Diagnostics.Process]::Start($context)
    try {
        $stdout=$child.StandardOutput.ReadToEndAsync()
        $stderr=$child.StandardError.ReadToEndAsync()
        if (!$child.WaitForExit(600000)) {$child.Kill($true);throw "$Name timed out"}
        $result=@($stdout.GetAwaiter().GetResult(),$stderr.GetAwaiter().GetResult()) -join [Environment]::NewLine
        [IO.File]::WriteAllText((Join-Path $out "$Name.log"),$result)
        if ($child.ExitCode) {
            $result -split '\r?\n' | Where-Object {$_} | Select-Object -Last 12
            throw "$Name returned $($child.ExitCode)"
        }
        $result -split '\r?\n' | Where-Object {$_ -match '^PASS (8 jobs|Tidal 8|Undertow \w+ 8|gear |purchase )'}
    } finally {$child.Dispose()}
}
# Resolve the same opt-in profile as the launcher, against the current project.
# The helper only reads content manifests, and is isolated from user settings.
$python=Join-Path $root 'work/original-client-study/venv/Scripts/python.exe'
$resolver=Join-Path $root 'work/original-client-run/content_profiles.py'
foreach ($path in $python,$resolver) {Assert-GearPath $path}
Invoke-GearCheck 'thunder-profile' $out @('-I','-S','-B',$resolver) $python
$common=@(
    '--configfile',(Join-Path $PSScriptRoot 'NuGet.Config'),
    '--source',(Join-Path $root 'work/engine_route/nuget'),'-c','Release',
    '--disable-build-servers','-m:1','-v:q','-p:UseSharedCompilation=false','-p:NuGetAudit=false'
)
if ($PSCmdlet.ParameterSetName -eq 'Source') {
    # Always mark a source build separately from any verified release.
    $hostProject=Join-Path $root 'src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj'
    Assert-GearPath $hostProject
    $scratch=Join-Path $out 'host'
    Invoke-GearCheck 'host-build' $out (@('build',$hostProject,'--artifacts-path',$scratch) + $common)
    $package=Join-Path $scratch 'bin/Reimagined.OriginalFront/release'
    $meta=@{sha256=@{}}
    foreach ($part in 'Server','Runs','Combat','Geometry','OriginalFront') {
        $file="Reimagined.$part.dll"
        $path=Join-Path $package $file
        Assert-GearPath $path
        $meta.sha256[$file]=(Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash
    }
    $hostIdentity='source-'+$meta.sha256['Reimagined.OriginalFront.dll'].Substring(0,16).ToLowerInvariant()
} else { $hostIdentity=$Release }
Assert-GearAssemblies $package
[IO.File]::WriteAllText((Join-Path $out 'assemblies.json'),($meta.sha256 | ConvertTo-Json))
Write-Output "HOST $hostIdentity"
$project=Join-Path $PSScriptRoot 'GearPurchase.csproj'
$flags=@('build',$project,'--artifacts-path',$out,"-p:VerifiedPackage=$package") + $common
$bin=Join-Path $out 'bin/GearPurchase/release'
$entry=Join-Path $bin 'Reimagined.Server.Checks.dll'
# Build fresh eight-job fixtures from the existing seven phases. Only the
# private output path and synthetic owner differ. Never accept a save path.
$old='Path.Combine(root,"work","codex","cache","arr-route-host","relay-"+args[1])'
$new='Path.Combine(Environment.GetEnvironmentVariable("REIMAGINED_GEAR_OUTPUT")!,"relay-"+args[1])'
foreach ($stage in 'Finale','Dawn','Trail','Tidal','Undertow') {
    $file=Join-Path $PSScriptRoot "../arr-continuation/$($stage.ToLowerInvariant())-host/Program.cs"
    Assert-GearPath $file
    $source=[IO.File]::ReadAllText($file)
    if ($source.Split($old,[StringSplitOptions]::None).Count -ne 2 -or !$source.Contains('"test-owner"')) {throw "Review $stage fixture"}
    $fixture=Join-Path $out "$stage.cs"
    [IO.File]::WriteAllText($fixture,$source.Replace($old,$new).Replace('"test-owner"','"original-client"'))
    Invoke-GearCheck "$stage-build" $out ($flags + @("-p:RelaySource=$fixture","-p:RelayStage=$stage"))
    Assert-GearAssemblies $bin
    if ($stage -eq 'Undertow') {
        foreach ($part in 'project','report','follow') {
            Invoke-GearCheck "$stage-$part" $root @($entry,'--relay',$nonce,$part)
        }
    } else {Invoke-GearCheck $stage $root @($entry,'--relay',$nonce)}
}
$hashes=@{}
foreach ($job in 'GLA','MRD','PGL','LNC','ARC','THM','CNJ','ACN') {
    $file=Join-Path $relay "$job.json"
    Assert-GearPath $file
    $hashes[$file]=(Get-FileHash -LiteralPath $file).Hash
}
Invoke-GearCheck 'purchase-build' $out $flags
Assert-GearAssemblies $bin
try {
    Invoke-GearCheck 'purchase' $out @($entry,$root,$nonce,$hostIdentity)
} finally {
    foreach ($path in $hashes.Keys) {
        Assert-GearPath $path
        if ((Get-FileHash -LiteralPath $path).Hash -ne $hashes[$path]) {throw 'Synthetic input changed'}
    }
}
Write-Output "PASS immutable inputs 8/8, host $hostIdentity, gear-purchase-$nonce"
