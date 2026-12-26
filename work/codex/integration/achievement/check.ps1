$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$dotnet = Join-Path $root 'work/engine_route/dotnet/dotnet.exe'
$dir = Join-Path $PSScriptRoot '.scratch'
$settings = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME = Join-Path $dir 'cli'
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    DOTNET_NOLOGO = '1'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    NUGET_PACKAGES = Join-Path $dir 'nuget'
    TEMP = Join-Path $dir 'temp'
    TMP = Join-Path $dir 'temp'
}
[void][IO.Directory]::CreateDirectory($settings.TEMP)
$before = @{}
try {
    foreach ($key in $settings.Keys) {
        $before[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $settings[$key])
    }
    & $dotnet build (Join-Path $PSScriptRoot 'AchievementChecks.csproj') --artifacts-path $dir --source (Join-Path $root 'work/engine_route/nuget') --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 --nologo --verbosity quiet
    if ($LASTEXITCODE -ne 0) { throw 'Achievement checks build failed.' }
    & $dotnet (Join-Path $dir 'bin/AchievementChecks/debug/AchievementChecks.dll') $root (Join-Path $dir 'replays')
    if ($LASTEXITCODE -ne 0) { throw 'Achievement checks failed.' }
    $python = Join-Path $root 'work/original-client-study/venv/Scripts/python.exe'
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'oracle.py')
    if ($LASTEXITCODE -ne 0) { throw 'Achievement table baseline failed.' }
    & $dotnet build (Join-Path $PSScriptRoot 'AchievementTableChecks.csproj') --artifacts-path $dir --source (Join-Path $root 'work/engine_route/nuget') --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 --nologo --verbosity quiet
    if ($LASTEXITCODE -ne 0) { throw 'Achievement table build failed.' }
    & $dotnet (Join-Path $dir 'bin/AchievementTableChecks/debug/AchievementTableChecks.dll') $root (Join-Path $dir 'expected.json')
    if ($LASTEXITCODE -ne 0) { throw 'Achievement parity failed.' }
}
finally {
    foreach ($key in $before.Keys) {
        [Environment]::SetEnvironmentVariable($key, $before[$key])
    }
}
