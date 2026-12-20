# Preflight only. This command never starts a game or host.
[CmdletBinding(DefaultParameterSetName='CityDuty',PositionalBinding=$false)]
param(
    [Parameter(Mandatory,Position=0)][ValidatePattern('\Alive-[0-9a-f]{8}\z')][string]$Session,
    [Parameter(Mandatory,ParameterSetName='CityDuty',Position=1)]
    [ValidateSet('uldah','gridania','limsa')][string]$City,
    [Parameter(ParameterSetName='CityDuty',Position=2)]
    [ValidateSet('sastasha','tamtara','copperbell')][string]$Duty = 'sastasha',
    [Parameter(ParameterSetName='Route')]
    [ValidateSet('uldah-archon','gridania-archon','limsa-archon',
                 'uldah-finale','gridania-finale','limsa-finale',
                 'uldah-dawn','gridania-dawn','limsa-dawn',
                 'uldah-escort','gridania-escort','limsa-escort',
                 'uldah-crown','gridania-crown','limsa-crown','thunder-check','thunder-phases-check','tidal-check','arr-handoff',IgnoreCase=$false)]
    [string]$Route,
    [Parameter(ParameterSetName='Route')]
    [ValidateSet('chapters-batch','chapters-jobs',IgnoreCase=$false)][string]$ContentProfile
)
$ErrorActionPreference = 'Stop'

function Test-LocalDutyResult {
    param([string]$Selector, [string]$Text, [int]$ExitCode, [string]$ContentProfile='')
    if ($ExitCode -ne 0 -or (-not $Selector -and -not $ContentProfile)) { return $false }
    $expected = @()
    if ($Selector) {
        if ($Selector.EndsWith('-sastasha-check')) { $expected += "Selected first duty check $Selector" }
        elseif ($Selector -cmatch '-(tamtara|copperbell)-check$') { $expected += "Selected follow-up duty check $Selector" }
        else { $expected += "Selected ARR route $Selector" }
    }
    if ($ContentProfile) {
        if ($ContentProfile -cnotin 'chapters-batch','chapters-jobs') { return $false }
        $expected += "Selected chapter profile $ContentProfile"
    }
    $expected += 'PASS preflight only. No host or client started.'
    # Require each complete selection line and the final no-start confirmation,
    # in order. A different city, a partial name or an extra selection fails.
    $markers = @($Text -split '\r?\n' | Where-Object { $_ -match '^(Selected |PASS preflight)' })
    return (($markers -join "`n") -ceq ($expected -join "`n"))
}

$selector = if ($PSCmdlet.ParameterSetName -eq 'Route') {
    if (-not $Route -and -not $ContentProfile) { throw 'Missing route or chapter selection.' }
    if ($Route -and $ContentProfile -ceq 'chapters-jobs') { throw 'Use the standalone jobs profile.' }
    if ($Route -and $ContentProfile -and $Route -cnotmatch '-(escort|crown)$') {
        throw 'Only the dedicated escort or crown can accompany the chapter batch in this check.'
    }
    [string]$Route
} else { "$($City.ToLowerInvariant())-$($Duty.ToLowerInvariant())-check" }
$label = (@($selector, $ContentProfile) | Where-Object { $_ }) -join ' + '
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
if ($selector) { $start.EnvironmentVariables['OF_ARR_PROFILE'] = $selector }
if ($ContentProfile) { $start.EnvironmentVariables['OF_CONTENT_PROFILE'] = $ContentProfile }
$process = [Diagnostics.Process]::Start($start)
try {
    $output = $process.StandardOutput.ReadToEndAsync()
    $errors = $process.StandardError.ReadToEndAsync()
    $process.WaitForExit()
    $text = $output.GetAwaiter().GetResult()
    $err = $errors.GetAwaiter().GetResult()
    if (-not (Test-LocalDutyResult -Selector $selector -Text $text -ExitCode $process.ExitCode -ContentProfile $ContentProfile)) {
        throw "Preflight failed for $label (exit $($process.ExitCode)). $err"
    }
    Write-Output "PASS $label isolated preflight only. No host or client started."
} finally {
    $process.Dispose()
}
