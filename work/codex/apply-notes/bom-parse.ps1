param([Parameter(Mandatory=$true)][string]$Root,[Parameter(Mandatory=$true)][string]$Out)
$ErrorActionPreference='Stop'
$rows=@()
foreach($relative in @('work/original-client-run/run_e1.ps1','work/original-client-run/run_e3.ps1')) {
  $tokens=$null
  $errors=$null
  [System.Management.Automation.Language.Parser]::ParseFile((Join-Path $Root $relative),[ref]$tokens,[ref]$errors) | Out-Null
  $rows += [PSCustomObject]@{file=$relative;parser='PowerShell Parser only';errors=@($errors | ForEach-Object { $_.Message });passed=($errors.Count -eq 0)}
}
$json=ConvertTo-Json -InputObject @($rows) -Depth 5
[IO.File]::WriteAllText($Out,$json,(New-Object Text.UTF8Encoding($false)))
if (@($rows | Where-Object { -not $_.passed }).Count -gt 0) {exit 1}
