#requires -Version 7.0
# All build outputs and the fresh test character stay below a new results folder.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
function Resolve-MoogleInput([string] $Relative) {
    $current = $root
    foreach ($part in $Relative.Split('/')) {
        $current = Join-Path $current $part
        $item = Get-Item -LiteralPath $current -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected linked input $Relative" }
    }
    $current
}
$net = Resolve-MoogleInput 'work/engine_route/dotnet/dotnet.exe'
$feed = Resolve-MoogleInput 'work/engine_route/nuget'
$config = Resolve-MoogleInput 'work/codex/integration/route-qb59/geometry/NuGet.Config'
$base = Resolve-MoogleInput 'work/codex'
foreach ($part in 'cache','moogle26-rules') {
    $base = Join-Path $base $part
    if (-not (Test-Path -LiteralPath $base)) { [void](New-Item -ItemType Directory -Path $base) }
    $item = Get-Item -LiteralPath $base -Force
    if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unsafe cache path' }
}
$out = Join-Path $base ('check-' + [Guid]::NewGuid().ToString('N'))
$dir = New-Item -ItemType Directory -Path $out
if ($dir.FullName -ne $out -or ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unexpected output path' }
Write-Output $dir.Name
# These projects only need C# sources. Build in the isolated tree so a concurrent
# front or developer build cannot share incremental artifacts. Read data in place.
function Copy-MoogleSources([string]$From,[string]$To) {
    [void](New-Item -ItemType Directory -Path $To -Force)
    foreach ($item in (Get-ChildItem -LiteralPath $From -Force)) {
        if ($item.Name -in 'obj','bin') { continue }
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected link in $From" }
        $destination = Join-Path $To $item.Name
        if ($item.PSIsContainer) { Copy-MoogleSources $item.FullName $destination }
        elseif ($item.Extension -in '.cs','.csproj') { Copy-Item -LiteralPath $item.FullName -Destination $destination }
    }
}
foreach ($component in 'Geometry','Runs','Combat','Server','OriginalFront') {
    $relative = "src/Reimagined.$component"
    Copy-MoogleSources (Resolve-MoogleInput $relative) (Join-Path $out $relative)
}
$stage = Join-Path $out 'work/codex/integration/moogle-rules'
[void](New-Item -ItemType Directory -Path $stage -Force)
foreach ($file in 'Program.cs','MoogleRules.csproj') {
    Copy-Item -LiteralPath (Resolve-MoogleInput "work/codex/integration/moogle-rules/$file") -Destination $stage
}
$project = Join-Path $stage 'MoogleRules.csproj'
$settings = @{
    DOTNET_ROOT=(Split-Path -Parent $net); DOTNET_CLI_HOME=$out; DOTNET_CLI_TELEMETRY_OPTOUT='1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_NOLOGO='1'; DOTNET_MULTILEVEL_LOOKUP='0'; MSBuildEnableWorkloadResolver='false'
    DOTNET_PROCESSOR_COUNT='2'; DOTNET_DbgEnableMiniDump='0'; TEMP=$out; TMP=$out
    NUGET_PACKAGES=(Join-Path $out 'nuget'); NUGET_HTTP_CACHE_PATH=(Join-Path $out 'nuget-http')
    APPDATA=(Join-Path $out 'roaming'); LOCALAPPDATA=(Join-Path $out 'local')
}
foreach ($key in 'APPDATA','LOCALAPPDATA') { [void][IO.Directory]::CreateDirectory($settings[$key]) }
$previous = @{}
Push-Location -LiteralPath $root
try {
    foreach ($key in $settings.Keys) {
        $previous[$key] = [Environment]::GetEnvironmentVariable($key, 'Process')
        [Environment]::SetEnvironmentVariable($key,$settings[$key],'Process')
    }
    $artifacts = Join-Path $out 'build'
    & $net build $project -c Release --configfile $config --source $feed --artifacts-path $artifacts --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -v:q -m:1
    if ($LASTEXITCODE) { throw 'Moogle rules build failed' }
    & $net (Join-Path $artifacts 'bin/MoogleRules/release/MoogleRules.dll')
    if ($LASTEXITCODE) { throw 'Moogle rules failed' }
} finally {
    foreach ($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key,$previous[$key],'Process') }
    Pop-Location
}
