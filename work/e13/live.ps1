# E13 live-run wrapper: display kept on (display_on.py), optional control-file driver (drive.py, TEST AID lines), then run_e3.ps1.
# Env flags (OF_*) must be set by the caller in the same PowerShell call.
param([string]$Name, [string]$State, [int]$Seconds=120, [double]$ShotEvery=3, [int]$Shots=40, [string]$BridgeArgs='--territory 140',
      [string]$Extra='', [string[]]$Drive=@(), [switch]$NoChara, [switch]$ShotTrigger, [int]$Burst=4, [double]$BurstEvery=0.35)
$py='C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe'
$run='D:\Download\remake\work\original-client-run'
$ctl="logs\$Name-control.txt"
$disp=Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList "-B D:\Download\remake\work\e13\display_on.py $($Seconds+150)"
$drv=$null
if ($Drive.Count -gt 0) {
  $q = ($Drive | ForEach-Object { '"' + $_ + '"' }) -join ' '
  $drv=Start-Process -PassThru -WindowStyle Hidden -FilePath $py -ArgumentList "-B D:\Download\remake\work\e13\drive.py $Name $run\$ctl $q" -RedirectStandardOutput "$run\logs\$Name-drive.log" -RedirectStandardError "$run\logs\$Name-drive-err.log"
}
$chara = if ($NoChara) { '' } else { "--chara-state `"D:\Download\remake\$State\lobby-characters.json`"" }
$sa = "--bridge-player-cast queue --client-replies on --e3-load all --e3-move --e3-allies --e3-party partylist --e3-control $ctl $chara $Extra"
Set-Location $run
$rest = @{}
if ($ShotTrigger) { $rest['ShotTrigger']=$true; $rest['Burst']=$Burst; $rest['BurstEvery']=$BurstEvery }
try { .\run_e3.ps1 -Name $Name -AutoLogin -Bridge -CastQueue -Seconds $Seconds -ShotEvery $ShotEvery -Shots $Shots -BridgeState $State -BridgeArgs $BridgeArgs -ServerArgs $sa @rest 2>$null | Select-String 'NON-LOOP|LOADWAIT|listeners|ERROR|EXITED|server log|shots:' }
finally { foreach ($p in $drv, $disp) { if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force } } }
