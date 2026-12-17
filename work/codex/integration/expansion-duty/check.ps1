$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
Push-Location -LiteralPath $root
try {
    $dest = Join-Path $root 'work/codex/integration/expansion-duty'
    $tmpdir = Join-Path $dest '.temp'
    [void][System.IO.Directory]::CreateDirectory($tmpdir)
    $env:DOTNET_CLI_HOME = $tmpdir
    $env:TEMP = $tmpdir
    $env:TMP = $tmpdir
    $env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    $env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    $env:DOTNET_NOLOGO = 'true'
    $env:DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    $env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
    $env:NUGET_PACKAGES = Join-Path $tmpdir 'nuget'
    & work/original-client-study/venv/Scripts/python.exe -B -X utf8 "$dest/compare.py"
    if ($LASTEXITCODE) { throw "Expansion duty check failed ($LASTEXITCODE)" }
    & work/engine_route/dotnet/dotnet.exe build "$dest/ExpansionDuty.Checks.csproj" -c Release --artifacts-path "$tmpdir/artifacts" --source "$root/work/engine_route/nuget" --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -v:q
    if ($LASTEXITCODE) { throw "Expansion duty check failed ($LASTEXITCODE)" }
    & work/engine_route/dotnet/dotnet.exe "$tmpdir/artifacts/bin/ExpansionDuty.Checks/release/ExpansionDuty.Checks.dll" "$root"
    if ($LASTEXITCODE) { throw "Expansion duty self-test failed ($LASTEXITCODE)" }
} finally {
    Pop-Location
}
