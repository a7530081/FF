# E16 launcher pre-check (read-only; dot-source this file). The game copy dies with 「DirectX 出現異常錯誤。(10000000)」 when Windows has
# no physical display output (E15: only the virtual display "WinDisc 1280x720" after the TV went off). This check only READS the
# display list: System.Windows.Forms.Screen.AllScreens (GDI display names) and, for the log line, PnP monitor status and the WMI
# monitor flags. It never wakes, powers or pokes anything: no SC_MONITORPOWER, no input, no DDC/physical-monitor calls.
# Rule: at least one screen whose DeviceName is \.\DISPLAYn. Anything else (WinDisc, empty list) refuses.
function Test-PhysicalDisplay {
  $names = @()
  try { Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop; $names = @([System.Windows.Forms.Screen]::AllScreens | ForEach-Object { $_.DeviceName }) }
  catch { $names = @() }
  $phys = @($names | Where-Object { $_ -match '^\\\\\.\\DISPLAY\d+$' })
  $pnp = @()
  try { $pnp = @(Get-PnpDevice -Class Monitor -ErrorAction Stop | Where-Object { $_.Present } | ForEach-Object { "$($_.FriendlyName)=$($_.Status)" }) } catch { }
  $ok = $phys.Count -gt 0
  $detail = "screens=[$($names -join ', ')] pnpPresent=[$($pnp -join ', ')]"
  $msg = if ($ok) { "實體螢幕已連接：$($phys -join ', ')" } else {
    "找不到實體螢幕（目前 Windows 只有：$(if ($names.Count) { $names -join '、' } else { '無' })）。遊戲在沒有實體螢幕時會跳出「DirectX 出現異常錯誤。(10000000)」。請先打開電視／螢幕並確認 Windows 已顯示桌面，再重新執行。本程式不會嘗試喚醒任何裝置。" }
  [pscustomobject]@{ Ok = $ok; Message = $msg; Detail = $detail; Screens = $names }
}
