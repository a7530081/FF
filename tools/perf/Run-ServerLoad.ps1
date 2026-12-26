# -Cycle: settle and re-enter after each run so kills continue (soak). -CpuHogs N: N busy processes at normal priority
# beside the server for the whole capture (emulates a client saturating every core). -ServerDll: build to measure.
param([string]$Mode='move',[int]$Seconds=45,[string]$Label='load-move',[switch]$Cycle,[int]$CpuHogs=0,
  [string]$ServerDll='',[string]$GcServer='')
$ErrorActionPreference='Stop'
$projectPath=(Get-Item -LiteralPath (Join-Path $PSScriptRoot '..\..')).FullName
$listener=[System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,17431)
try{$listener.Start()}catch{throw 'port in use'}finally{$listener.Stop()}
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
$env:DOTNET_CLI_HOME=Join-Path $projectPath 'work/engine_route/dotnet-home'
$env:Logging__Console__FormatterName='simple'
$env:Logging__Console__FormatterOptions__TimestampFormat='HH:mm:ss.fff '
$serverExe=Join-Path $projectPath 'work/engine_route/dotnet/dotnet.exe'
$serverDll=$(if($ServerDll){$ServerDll}else{Join-Path $projectPath 'state/local-runtime/server/Reimagined.Server.dll'})
if(Test-Path (Join-Path $projectPath "evidence/client/perf/$Label.json")){throw "evidence/client/perf/$Label.json exists; use a new label"}
# Optional GC override for experiments (DOTNET_gcServer=1/0); empty keeps the runtimeconfig setting.
if($GcServer){$env:DOTNET_gcServer=$GcServer}else{Remove-Item Env:DOTNET_gcServer -ErrorAction SilentlyContinue}
$testRoot=(Resolve-Path (Join-Path $projectPath 'state/test-work')).Path
$testState=Join-Path $testRoot ('perf-'+[Guid]::NewGuid().ToString('N'))
if($Label -match 'seeded'){ New-Item -ItemType Directory -Force $testState | Out-Null; Copy-Item (Join-Path $projectPath 'state/server-v31/careers.json') (Join-Path $testState 'careers.json') }
$log=Join-Path $projectPath "evidence/client/perf/$Label.server.log"
$server=Start-Process -FilePath $serverExe -ArgumentList @('"'+$serverDll+'"','--project-root','"'+$projectPath+'"','--state','"'+$testState+'"','--listen','http://127.0.0.1:17431') -WindowStyle Hidden -PassThru -RedirectStandardOutput $log -RedirectStandardError (Join-Path $projectPath 'work/perf-server-error.log')
try{
  $deadline=[DateTime]::UtcNow.AddSeconds(15);$ok=$false
  do{ try{$ok=(Invoke-RestMethod -Uri 'http://127.0.0.1:17431/health' -TimeoutSec 1).status -eq 'ok'}catch{Start-Sleep -Milliseconds 150} }while(-not $ok -and [DateTime]::UtcNow -lt $deadline)
  if(-not $ok){throw 'server did not respond'}
  $env:PYTHONIOENCODING='utf-8'
  # Start the interpreter itself (not the py launcher) so stopping the hog really stops the busy loop.
  $python=(& py -3 -I -c "import sys;print(sys.executable)").Trim()
  $hogs=@(); for($i=0;$i -lt $CpuHogs;$i++){ $hogs+=Start-Process -FilePath $python -ArgumentList @('-I','-c','"while True: pass"') -WindowStyle Hidden -PassThru }
  try{
    & py -3 -I "$PSScriptRoot\server_load.py" $Mode $Seconds (Join-Path $projectPath "evidence/client/perf/$Label.json") $(if($Cycle){'cycle'}else{'once'})
  } finally { foreach($h in $hogs){ if(-not $h.HasExited){ Stop-Process -Id $h.Id -Force } } }
  "server dll: $serverDll; gcServer override: '$GcServer'; cpu hogs: $CpuHogs"
  "save file bytes: $((Get-Item (Join-Path $testState 'careers.json')).Length); server cpu s: $((Get-Process -Id $server.Id).CPU); ws MB: $([int]((Get-Process -Id $server.Id).WorkingSet64/1MB))"
} finally {
  if(-not $server.HasExited){Stop-Process -Id $server.Id; $server.WaitForExit(10000) | Out-Null}
  if(Test-Path $testState){ $r=(Resolve-Path $testState).Path; if((Split-Path $r -Parent) -eq $testRoot -and (Split-Path $r -Leaf) -match '^perf-[a-f0-9]{32}$'){Remove-Item -LiteralPath $r -Recurse -Force} }
}
