# Preflight only. This command never starts a game or host.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^live-[0-9a-f]{8}$')][string]$Session,
    [Parameter(Mandatory)][ValidateSet('uldah','gridania','limsa')][string]$City,
    [ValidateSet('sastasha','tamtara','copperbell')][string]$Duty = 'sastasha'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot/../../../..").Path
$dir = Join-Path $root "work/codex/cache/$Session"
$python = Join-Path $root 'work/original-client-study/venv/Scripts/python.exe'
# The pin check must run before importing pinned local PowerShell or Python helpers.
foreach ($path in @("$root/work", "$root/work/codex", "$root/work/codex/cache", $dir, "$dir/check.py", "$dir/pin.json")) {
    if ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'Unexpected redirected session component'
    }
}
& $python -I -S -B -X utf8 "$dir/check.py"
if ($LASTEXITCODE) {throw 'Session pin check failed'}
$selector = "$($City.ToLowerInvariant())-$($Duty.ToLowerInvariant())-check"
$label = if ($Duty -eq 'sastasha') { 'first' } else { 'follow-up' }
# Isolate this check from the caller, including any stale duty or quest options.
# Start the checked wrapper only with -CheckOnly. Preserve the normal launcher.
$start = [Diagnostics.ProcessStartInfo]::new()
$start.FileName = Join-Path $env:SystemRoot 'System32\cmd.exe'
$start.WorkingDirectory = $dir
$start.Arguments = '/d /c Play-Trial.cmd -CheckOnly'
$start.UseShellExecute = $false
$start.CreateNoWindow = $true
$start.RedirectStandardOutput = $true
$start.RedirectStandardError = $true
foreach ($name in @($start.EnvironmentVariables.Keys)) {
    if ($name -like 'OF_*') { $start.EnvironmentVariables.Remove($name) }
}
$start.EnvironmentVariables['OF_ARR_PROFILE'] = $selector
$process = [Diagnostics.Process]::Start($start)
try {
    $output = $process.StandardOutput.ReadToEndAsync()
    $errors = $process.StandardError.ReadToEndAsync()
    $process.WaitForExit()
    $text = $output.GetAwaiter().GetResult()
    $err = $errors.GetAwaiter().GetResult()
    if ($process.ExitCode -ne 0 -or -not $text.Contains("Selected $label duty check $selector") -or
        $text -notmatch 'PASS preflight only\. No host or client started\.') {
        throw "Preflight failed for $selector (exit $($process.ExitCode)). $err"
    }
    Write-Output "PASS $selector isolated preflight only. No host or client started."
} finally {
    $process.Dispose()
}
