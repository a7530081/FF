#requires -Version 7.2
# Local headless replay of the actual Runs source and host adapter. No save or endpoint from the game.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
& (Join-Path $PSScriptRoot 'Compile-Catalog.ps1')
$dotnet = Join-Path $project 'work/engine_route/dotnet/dotnet.exe'
$packages = Join-Path $project 'work/engine_route/nuget'
if (!(Test-Path -LiteralPath $dotnet) -or !(Test-Path -LiteralPath $packages -PathType Container)) {
    throw 'Local build tools are missing'
}
$base = Join-Path $project 'work/e27/suite/estate-transaction'
[void][IO.Directory]::CreateDirectory($base)
$check = Join-Path $base 'EstateCheck.csproj'
$artifacts = Join-Path $base 'artifacts'
$settings = @{
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
DOTNET_CLI_HOME=$base; DOTNET_ROOT=(Split-Path -Parent $dotnet); NUGET_PACKAGES=$packages
    DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='1'; DOTNET_NOLOGO='1'
    DOTNET_MULTILEVEL_LOOKUP='0'; DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
    DOTNET_PROCESSOR_COUNT='2'; TEMP=$base; TMP=$base
    REIMAGINED_SAVE_VERIFY='1'; DOTNET_DbgEnableMiniDump='0'
    OF_HOUSING='0'; OF_ESTATE='0'; OF_E27_GC='0'
}
$before = @{}
try {
    foreach ($key in $settings.Keys) {
        $before[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $settings[$key])
    }
    $projectText = @"
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>
    <DefineConstants>E27_ADAPT_MARKET;ESTATE_FAULT_TESTS</DefineConstants>
  </PropertyGroup>
  <ItemGroup>
    <Compile Include="../../../../src/Reimagined.Runs/*.cs"/>
    <Compile Include="../../../../src/Reimagined.OriginalFront/Estate*.cs"/>
    <Compile Include="../../../../work/codex/integration/estate/EstateFaults.cs"/>
    <Compile Include="../../../../work/codex/integration/estate/EstatePersonalChecks.cs"/>
    <Compile Include="Run.cs"/>
  </ItemGroup>
</Project>
"@
    [IO.File]::WriteAllText($check, $projectText)
    # Use exactly the DTO from the production host without loading the server, its networking, or its game data.
    $source = Get-Content -LiteralPath (Join-Path $project 'src/Reimagined.OriginalFront/RoomWarpHost.cs') -Raw -Encoding UTF8
    $dto = [regex]::Match($source, 'public sealed record RoomWarpState\([a-zA-Z0-9_\s,<>?]+\);').Value
    if ($dto.Length -lt 50 -or $dto.Length -gt 400) { throw 'RoomWarpState changed' }
    $main = @"
using System.Numerics;
using Reimagined.OriginalFront;
int failed = 0, total = 0;
try
{
    void Check(bool ok, string description)
    {
        total++;
        if (!ok) {
            failed++;
            Console.WriteLine("FAIL " + description);
        }
    }
    EstateChecks.Run(args[0], args[1], Check);
    Reimagined.Runs.RunService.EstateFaults(args[0], args[1], Check);
    Reimagined.Runs.RunService.EstatePersonalChecks(args[0], args[1], Check);
}
catch (Exception e)
{
    Console.WriteLine("Estate harness failure: " + e.GetType().Name);
    return 1;
}
Console.WriteLine("Estate checks " + (total-failed) + "/" + total);
return failed == 0 && total > 0 ? 0 : 1;
namespace Reimagined.OriginalFront { $dto }
"@
    [IO.File]::WriteAllText((Join-Path $base 'Run.cs'), $main)
    & $dotnet build $check --source $packages --artifacts-path $artifacts --disable-build-servers -p:UseSharedCompilation=false -p:NuGetAudit=false -m:1 -v:q
    if ($LASTEXITCODE -ne 0) { throw 'Isolated build failed' }
    $runner = Join-Path $artifacts 'bin/EstateCheck/debug/EstateCheck.dll'
    foreach ($flags in @('000','100','010','110','001','101','011','111')) {
        $env:OF_HOUSING = [string]$flags[0]
        $env:OF_ESTATE = [string]$flags[1]
        $env:OF_E27_GC = [string]$flags[2]
        $result = & $dotnet $runner $project $base
        Write-Output "OF_HOUSING=$env:OF_HOUSING OF_ESTATE=$env:OF_ESTATE OF_E27_GC=$env:OF_E27_GC"
        Write-Output $result
        if ($LASTEXITCODE -ne 0) { throw 'Estate replay failed' }
    }
}
finally {
    foreach ($key in $before.Keys) {
        [Environment]::SetEnvironmentVariable($key, $before[$key])
    }
}
