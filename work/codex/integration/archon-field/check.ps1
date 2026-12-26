# Run from the project root with the project's local SDK. Only the unique results directory is written.
$ErrorActionPreference='Stop'
if ((Resolve-Path -LiteralPath "$PSScriptRoot\..\..\..\..").Path -ne (Get-Location).Path) { throw 'Run from the project root.' }
$root=(Get-Location).Path
$suite=Join-Path $root 'work\e27\suite\results'
$out=Join-Path $suite ('archon-field-'+[guid]::NewGuid().ToString('N'))
$null=New-Item -ItemType Directory -Path $out
$env:TEMP=$env:TMP=(New-Item -ItemType Directory -Path (Join-Path $out 'tmp')).FullName
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME=$out
$env:DOTNET_NOLOGO='1'
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:DOTNET_PROCESSOR_COUNT='3'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='1'
$env:NUGET_PACKAGES=Join-Path $root 'work\engine_route\nuget'
$dotnet=Join-Path $root 'work\engine_route\dotnet\dotnet.exe'
$log=Join-Path $out 'build.log'
Write-Output $out
$project=Join-Path $PSScriptRoot 'ArchonField.csproj'
& $dotnet build $project -c Release --artifacts-path $out --source $env:NUGET_PACKAGES --disable-build-servers -p:NuGetAudit=false -p:UseSharedCompilation=false -v:q *> $log
if ($LASTEXITCODE) {Get-Content -LiteralPath $log -Tail 14;throw 'build failed'}
Get-Content -LiteralPath $log -Tail 5
$test=Join-Path $out 'bin\ArchonField\release\ArchonField.dll'
$report=Join-Path $out 'checks.log'
& $dotnet $test $root *> $report
$code=$LASTEXITCODE
Get-Content -LiteralPath $report
if ($code) { throw 'archon checks failed' }
