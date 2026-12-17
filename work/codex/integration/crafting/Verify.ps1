# Local, isolated checks. Reads the repository's own data, never an existing player save.
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$checks = Join-Path $PSScriptRoot '.checks'
$artifacts = Join-Path $checks 'artifacts'
$tools = Join-Path $project 'work/engine_route'
$dotnet = Join-Path $tools 'dotnet/dotnet.exe'
$cache = Join-Path $tools 'nuget'
if (!(Test-Path -LiteralPath $dotnet -PathType Leaf) -or !(Test-Path -LiteralPath $cache -PathType Container)) {
    throw 'Local .NET toolchain unavailable.'
}

$settings = @{
    DOTNET_ROOT = (Split-Path -Path $dotnet -Parent)
    DOTNET_CLI_HOME = (Join-Path $checks 'home')
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_NOLOGO = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
    NUGET_PACKAGES = (Join-Path $checks 'pkg')
    TEMP = (Join-Path $checks 'tmp')
    TMP = (Join-Path $checks 'tmp')
    REIMAGINED_SAVE_VERIFY = '1'
}
$saved = @{}
Push-Location -LiteralPath $project
try {
    [IO.Directory]::CreateDirectory($settings.TEMP) | Out-Null
    foreach ($key in $settings.Keys) {
        $saved[$key] = [Environment]::GetEnvironmentVariable($key, 'Process')
        [Environment]::SetEnvironmentVariable($key, $settings[$key], 'Process')
    }

    $suite = [ordered]@{
        CraftIntegration = 'work/codex/integration/crafting/CraftIntegration.csproj'
        'Reimagined.ManualCraft.Checks' = 'tests/Reimagined.ManualCraft.Checks/Reimagined.ManualCraft.Checks.csproj'
        'Reimagined.Crafting.Checks' = 'tests/Reimagined.Crafting.Checks/Reimagined.Crafting.Checks.csproj'
        'Reimagined.Doh.Checks' = 'tests/Reimagined.Doh.Checks/Reimagined.Doh.Checks.csproj'
        'Reimagined.Gathering.Checks' = 'tests/Reimagined.Gathering.Checks/Reimagined.Gathering.Checks.csproj'
    }
    foreach ($entry in $suite.GetEnumerator()) {
        & $dotnet build $entry.Value --artifacts-path $artifacts --source $cache --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 -c Release -v:q
        if ($LASTEXITCODE) { throw "Build failed: $($entry.Key)" }
        $assembly = Join-Path $artifacts "bin/$($entry.Key)/release/$($entry.Key).dll"
        if ($entry.Key -in 'Reimagined.ManualCraft.Checks', 'Reimagined.Doh.Checks') { & $dotnet $assembly $project }
        elseif ($entry.Key -eq 'Reimagined.Crafting.Checks') {
            & $dotnet $assembly (Join-Path $project 'data/original-client/systems/crafting/recipes.sample.json')
        }
        else { & $dotnet $assembly }
        if ($LASTEXITCODE) { throw "Checks failed: $($entry.Key)" }
    }
}
finally {
    foreach ($key in $saved.Keys) {
        [Environment]::SetEnvironmentVariable($key, $saved[$key], 'Process')
    }
    Pop-Location
}
