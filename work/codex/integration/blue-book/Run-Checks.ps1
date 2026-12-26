$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "../../../..")).Path
$dotnet = Join-Path $root "work/engine_route/dotnet/dotnet.exe"
$local = Join-Path $root "work/engine_route/nuget"
$out = Join-Path $PSScriptRoot ".artifacts"
$project = Join-Path $PSScriptRoot "BlueBookChecks.csproj"
if (!(Test-Path -LiteralPath $dotnet -PathType Leaf) -or !(Test-Path -LiteralPath $local -PathType Container)) {
    throw "The local SDK and package source are required."
}
$variables = @{
    DOTNET_CLI_TELEMETRY_OPTOUT='1'
    DOTNET_NOLOGO='1'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE='false'
    DOTNET_DbgEnableMiniDump='0'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME=(Join-Path $out 'cli')
    NUGET_PACKAGES=(Join-Path $out 'packages')
    NUGET_HTTP_CACHE_PATH=(Join-Path $out 'http')
    TEMP=(Join-Path $out 'tmp')
    TMP=(Join-Path $out 'tmp')
    APPDATA=(Join-Path $out 'appdata')
    LOCALAPPDATA=(Join-Path $out 'localappdata')
}
$prior = @{}
try {
    foreach ($entry in $variables.GetEnumerator()) {
        $prior[$entry.Key] = [Environment]::GetEnvironmentVariable($entry.Key, "Process")
        [Environment]::SetEnvironmentVariable($entry.Key, $entry.Value, "Process")
    }
    $null = New-Item -Path $env:TEMP,$env:APPDATA,$env:LOCALAPPDATA -ItemType Directory -Force
    $config = Join-Path $out 'Offline.Config'
    Set-Content -LiteralPath $config -Encoding UTF8 -Value '<configuration><packageSources><clear /></packageSources></configuration>'
    $source = Get-Content -Raw -LiteralPath (Join-Path $root "src/Reimagined.OriginalFront/RoomWarpHost.cs")
    $declaration = [regex]::Match($source, 'public sealed record RoomWarpState\([^;]+\);')
    if (!$declaration.Success) { throw "No RoomWarpState declaration." }
    Set-Content -LiteralPath (Join-Path $out 'RoomWarpState.g.cs') -Encoding UTF8 -Value ("using System.Numerics; namespace Reimagined.OriginalFront; " + $declaration.Value)
    & $dotnet build $project --artifacts-path $out -c Release --source $local --disable-build-servers "-p:RestoreConfigFile=$config" -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 --verbosity quiet
    if ($LASTEXITCODE) { throw "Blue book build failed ($LASTEXITCODE)." }
    & $dotnet (Join-Path $out "bin/BlueBookChecks/release/BlueBookChecks.dll") $root (Join-Path $out "scratch")
    if ($LASTEXITCODE) { throw "Blue book checks failed ($LASTEXITCODE)." }
}
finally {
    foreach ($key in $prior.Keys) { [Environment]::SetEnvironmentVariable($key, $prior[$key], "Process") }
}
