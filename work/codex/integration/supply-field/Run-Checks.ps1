# 只測 397 區既有靜態快取與候選觀測群。視圖及角色只會寫進本次新建的 run 目錄。
# 合成位置與代號並非原生配置。此程式不接取 67121、不模擬掉率、不執行遊戲或開服務。
# 僅限在獨立的 PowerShell 程序執行，此處的建置變數只作用於當前程序。
[CmdletBinding()]
param([guid]$Batch = [guid]::NewGuid(), [ValidateSet('sites','sweep')][string]$Mode='sites')
$ErrorActionPreference='Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$sdk = Join-Path $root 'work/engine_route'
$dotnet = Join-Path $sdk 'dotnet/dotnet.exe'
$parent = Join-Path $root ('work/e27/suite/results/supply-field-' + $Batch.ToString('N'))
$out = Join-Path $parent ('run-' + [guid]::NewGuid().ToString('N'))
if (!(Test-Path -LiteralPath $dotnet -PathType Leaf)) { throw 'Project SDK missing' }
if (Test-Path -LiteralPath $out) { throw 'Refuse output reuse' }
[IO.Directory]::CreateDirectory($out) | Out-Null
Write-Output $out
foreach ($key in 'TEMP','TMP','DOTNET_CLI_HOME','NUGET_PACKAGES','NUGET_HTTP_CACHE_PATH','NUGET_SCRATCH','NUGET_PLUGINS_CACHE_PATH','MSBuildUserExtensionsPath','APPDATA','LOCALAPPDATA') {
    $path=Join-Path $out $key
    [IO.Directory]::CreateDirectory($path) | Out-Null
    [Environment]::SetEnvironmentVariable($key,$path,'Process')
}
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'
$env:DOTNET_NOLOGO='1'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
$env:DOTNET_GENERATE_ASPNET_CERTIFICATE='false'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='1'
$env:DOTNET_PROCESSOR_COUNT='2'
$env:DOTNET_EnableDiagnostics='0'
$env:COMPlus_DbgEnableMiniDump='0'
$env:DOTNET_DbgEnableMiniDump='0'
$env:MSBUILDDISABLENODEREUSE='1'
$env:DOTNET_MULTILEVEL_LOOKUP='0'
$env:DOTNET_ROOT=Join-Path $sdk 'dotnet'
$config=Join-Path $out 'NuGet.Config'
[IO.File]::WriteAllText($config,'<configuration><packageSources><clear /></packageSources></configuration>')
$artifacts=Join-Path $out 'artifacts'
$project=Join-Path $PSScriptRoot 'SupplyField.Checks.csproj'
& $dotnet build $project -c Release --artifacts-path $artifacts --configfile $config --disable-build-servers -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 -v:q 2>&1 | Tee-Object -FilePath (Join-Path $out 'build.log')
if ($LASTEXITCODE -ne 0) { throw 'Offline build failed' }
$assembly=Join-Path $artifacts 'bin/SupplyField.Checks/release/SupplyField.Checks.dll'
& $dotnet $assembly $root $out $Mode 2>&1 | Tee-Object -FilePath (Join-Path $out 'check.log')
if ($LASTEXITCODE -ne 0) { throw 'Isolated checks failed' }