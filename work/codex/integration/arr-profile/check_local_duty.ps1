# Preflight only. This command never starts a game or host.
[CmdletBinding(DefaultParameterSetName='CityDuty',PositionalBinding=$false)]
param(
    [Parameter(Mandatory,Position=0)][ValidatePattern('\Alive-[0-9a-f]{8}\z')][string]$Session,
    [Parameter(Mandatory,ParameterSetName='CityDuty',Position=1)]
    [ValidateSet('uldah','gridania','limsa')][string]$City,
    [Parameter(ParameterSetName='CityDuty',Position=2)]
    [ValidateSet('sastasha','tamtara','copperbell')][string]$Duty = 'sastasha',
    [Parameter(Mandatory,ParameterSetName='Route')]
    [ValidateSet('uldah-archon','gridania-archon','limsa-archon',
                 'uldah-finale','gridania-finale','limsa-finale',
                 'uldah-dawn','gridania-dawn','limsa-dawn','thunder-check','thunder-phases-check',IgnoreCase=$false)]
    [string]$Route
)
$ErrorActionPreference = 'Stop'

function Test-LocalDutyResult {
    param([string]$Selector, [string]$Text, [int]$ExitCode)
    if ($ExitCode -ne 0) { return $false }
    $expected = if ($Selector.EndsWith('-sastasha-check')) { "Selected first duty check $Selector" }
                elseif ($Selector -cmatch '-(tamtara|copperbell)-check$') { "Selected follow-up duty check $Selector" }
                else { "Selected ARR route $Selector" }
    # Require one complete selection line and the final no-start confirmation,
    # in order. A different city, a partial name or an extra selection fails.
    $markers = @($Text -split '\r?\n' | Where-Object { $_ -match '^(Selected |PASS preflight)' })
    return ($markers.Count -eq 2 -and $markers[0] -ceq $expected -and
            $markers[1] -ceq 'PASS preflight only. No host or client started.')
}

$selector = if ($PSCmdlet.ParameterSetName -eq 'Route') { $Route }
            else { "$($City.ToLowerInvariant())-$($Duty.ToLowerInvariant())-check" }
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
    if (-not (Test-LocalDutyResult -Selector $selector -Text $text -ExitCode $process.ExitCode)) {
        throw "Preflight failed for $selector (exit $($process.ExitCode)). $err"
    }
    Write-Output "PASS $selector isolated preflight only. No host or client started."
} finally {
    $process.Dispose()
}
