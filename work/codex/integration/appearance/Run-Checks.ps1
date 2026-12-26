$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "../../../..")).Path
$dotnet = Join-Path $root "work/engine_route/dotnet/dotnet.exe"
$packages = Join-Path $root "work/engine_route/nuget"
$artifacts = Join-Path $PSScriptRoot ".artifacts"
$project = Join-Path $PSScriptRoot "AppearanceChecks.csproj"
if (!(Test-Path -LiteralPath $dotnet -PathType Leaf) -or !(Test-Path -LiteralPath $packages -PathType Container)) {
    throw "Offline SDK and packages required."
}
$before = @{}
foreach ($key in "DOTNET_CLI_TELEMETRY_OPTOUT",'DOTNET_ADD_GLOBAL_TOOLS_TO_PATH',"DOTNET_CLI_HOME","DOTNET_NOLOGO","DOTNET_SKIP_FIRST_TIME_EXPERIENCE",
        "DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE","DOTNET_GENERATE_ASPNET_CERTIFICATE","NUGET_PACKAGES",
        "NUGET_HTTP_CACHE_PATH","APPDATA","LOCALAPPDATA","TEMP","TMP") {
    $before[$key] = [Environment]::GetEnvironmentVariable($key, "Process")
}
try {
$env:DOTNET_CLI_TELEMETRY_OPTOUT = "1"
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME = Join-Path $artifacts "cli"
$env:DOTNET_NOLOGO = "1"
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = "1"
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = "true"
$env:DOTNET_GENERATE_ASPNET_CERTIFICATE = "false"
$env:NUGET_PACKAGES = Join-Path $artifacts "nuget"
$env:NUGET_HTTP_CACHE_PATH = Join-Path $artifacts "nuget-http"
$env:APPDATA = Join-Path $artifacts "appdata"
$env:LOCALAPPDATA = Join-Path $artifacts "localappdata"
$env:TEMP = Join-Path $artifacts "tmp"
$env:TMP = $env:TEMP
$null = New-Item -ItemType Directory -Path $artifacts -Force
$null = New-Item -ItemType Directory -Path $env:APPDATA,$env:LOCALAPPDATA,$env:TEMP -Force
$config = Join-Path $artifacts "Offline.Config"
Set-Content -LiteralPath $config -Encoding UTF8 -Value '<configuration><packageSources><clear /></packageSources></configuration>'
# Use the bridge's own declaration without building or starting a server.
$source = Get-Content -Raw -LiteralPath (Join-Path $root "src/Reimagined.OriginalFront/RoomWarpHost.cs")
$state = [regex]::Match($source, 'public sealed record RoomWarpState\([^;]+\);')
if (!$state.Success) { throw "Missing RoomWarpState declaration." }
Set-Content -LiteralPath (Join-Path $artifacts "RoomWarpState.g.cs") -Encoding UTF8 -Value ("using System.Numerics; namespace Reimagined.OriginalFront; " + $state.Value)
& $dotnet build $project --artifacts-path $artifacts --configuration Release --source $packages --disable-build-servers "-p:RestoreConfigFile=$config" -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 --verbosity quiet
if ($LASTEXITCODE) { throw "Appearance offline build failed ($LASTEXITCODE)." }
& $dotnet (Join-Path $artifacts "bin/AppearanceChecks/release/AppearanceChecks.dll") $root (Join-Path $artifacts "scratch")
if ($LASTEXITCODE) { throw "Appearance offline checks failed ($LASTEXITCODE)." }
}
finally {
    foreach ($key in $before.Keys) {
        [Environment]::SetEnvironmentVariable($key, $before[$key], "Process")
    }
}
