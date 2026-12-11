param(
    [string]$Python = (Join-Path $PSScriptRoot '../../original-client-study/venv/Scripts/python.exe'),
    [ValidateSet('false','true')][string]$AutoCrlf = 'false',
    [string]$Label = ('takeover02-' + [Guid]::NewGuid().ToString('N').Substring(0,8))
)
$ErrorActionPreference = 'Stop'
# Verification in a NEW local sparse clone only. Never applies to the main working tree.
& $Python -B (Join-Path $PSScriptRoot 'scan-patches.py')
if ($LASTEXITCODE -ne 0) { throw 'Canonical patch inventory failed.' }
& $Python -B (Join-Path $PSScriptRoot 'apply-eol.py') takeover02 --label $Label --autocrlf $AutoCrlf
if ($LASTEXITCODE -ne 0) { throw 'Patch/EOL verification failed.' }
