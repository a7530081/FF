$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$tool = Join-Path $repo 'work/engine_route/dotnet/dotnet.exe'
$packages = Join-Path $repo 'work/engine_route/nuget'
$project = Join-Path $PSScriptRoot 'MateriaPreviewChecks.csproj'
$out = Join-Path $repo ('work/e27/suite/results/materia-' + [Guid]::NewGuid().ToString('N'))
if (!(Test-Path -LiteralPath $tool -PathType Leaf) -or !(Test-Path -LiteralPath $packages -PathType Container) -or (Test-Path -LiteralPath $out)) {
    throw 'Missing local SDK or package source, or scratch directory is not new.'
}
$set = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME = Join-Path $out 'home'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_NOLOGO = '1'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    NUGET_PACKAGES = Join-Path $out 'nuget'
    NUGET_HTTP_CACHE_PATH = Join-Path $out 'http'
    TEMP = Join-Path $out 'temp'
    TMP = Join-Path $out 'temp'
    OF_E27_GLAMOUR = '0'
    REIMAGINED_SAVE_VERIFY = '1'
}
$before = @{}
try {
    $null = New-Item -Path $set.TEMP -ItemType Directory -Force
    foreach ($key in $set.Keys) {
        $before[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $set[$key])
    }
    $source = Get-Content -Raw -LiteralPath (Join-Path $repo 'src/Reimagined.OriginalFront/RoomWarpHost.cs')
    $state = [regex]::Match($source, 'public sealed record RoomWarpState\([^;]+\);')
    if (!$state.Success) { throw 'RoomWarpState was not found' }
    Set-Content -Encoding utf8 -LiteralPath (Join-Path $out 'RoomWarpState.g.cs') -Value ("using System.Numerics; namespace Reimagined.OriginalFront; " + $state.Value)
    & $tool build $project --configuration Release --artifacts-path $out --source $packages --disable-build-servers "-p:MateriaSourceDir=$out" -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 --verbosity quiet
    if ($LASTEXITCODE) { throw "Offline build failed ($LASTEXITCODE)" }
    foreach ($flag in '0','1') {
        $env:OF_E27_GLAMOUR = $flag
        & $tool (Join-Path $out 'bin/MateriaPreviewChecks/release/MateriaPreviewChecks.dll') $repo (Join-Path $out "scratch-$flag")
        if ($LASTEXITCODE) { throw "Offline preview checks failed ($LASTEXITCODE)" }
    }
} finally {
    foreach ($key in $before.Keys) { [Environment]::SetEnvironmentVariable($key, $before[$key]) }
}
