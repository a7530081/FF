# Offline only. Do not invoke the launcher. Run as a standalone PowerShell script.
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/content_profile.ps1"
$py = "$PSScriptRoot/../original-client-study/venv/Scripts/python.exe"
$launcher = "$PSScriptRoot/../../Play-Original.ps1"
$errors = $null
$ast = [Management.Automation.Language.Parser]::ParseFile($launcher,[ref]$null,[ref]$errors)
if ($errors.Count) { throw 'Launcher syntax error' }
$commands = @($ast.FindAll({param($n) $n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -eq 'Invoke-WithProjectContent'}, $true))
if ($commands.Count -ne 2) { throw 'Host and front must use the same profile.' }
$env:OF_CONTENT_PROFILE = $null
$env:OF_QB59_CONTEST = $null
$env:OF_ARR_PROFILE = $null
$env:OF_QUEST_TRIAL = $null
$env:OF_QUEST_LOCK_INTERIM = '0'
if ((Get-ProjectContentOverlay $py).Count) { throw 'No profile should be selected.' }
foreach ($name in 'uldah-envoy','uldah-sastasha-check','limsa-sastasha-check','gridania-sastasha-check','uldah-tamtara-check','gridania-tamtara-check','limsa-tamtara-check','uldah-copperbell-check','gridania-copperbell-check','limsa-copperbell-check','gridania-copperbell','limsa-coast','limsa-contest','limsa-banquet','limsa-titan','limsa-aftermath','limsa-highlands','limsa-vigil','limsa-return','limsa-campfire','limsa-wind','limsa-breakout','limsa-council') {
    $env:OF_ARR_PROFILE = $name
    $settings = Get-ProjectContentOverlay $py
    if ($settings.ContainsKey('OF_QB59_CONTEST') -ne ($name -match '-(contest|banquet|titan|aftermath|highlands|vigil|return|campfire|wind|breakout|council)$')) { throw 'Unexpected contest selection.' }
    if ($settings.ContainsKey('OF_DUTY_TITAN_TRIAL') -ne ($name -match '-(titan|aftermath|highlands|vigil|return|campfire|wind|breakout|council)$')) { throw 'Unexpected Titan selection.' }
    if ($settings.ContainsKey('OF_E27_LOOT_COFFERS') -ne $name.EndsWith('-sastasha-check')) { throw 'Unexpected chest retry option.' }
    if ($settings.ContainsKey('OF_SASTASHA_PRESENCE') -ne $name.EndsWith('-sastasha-check')) { throw 'Unexpected presence option.' }
    if ($name -match '-(tamtara|copperbell)-check$') {
        $cfc = if ($name.EndsWith('-tamtara-check')) { 2 } else { 3 }
        if ($settings.OF_CITY_FLIGHT -cne '1' -or $settings.OF_CITY_FLIGHT_CONFIRM -cne '1') { throw 'Missing flight desk.' }
        if ($settings.OF_DUTY_WIRE -cne "spawnid,acs-late,finder,finder-929,finder-only-$cfc") { throw 'Unexpected follow-up duty setting.' }
        if ($settings.ContainsKey('OF_DUTY_SASTASHA_GATE') -or $settings.ContainsKey('OF_DUTY_ENTER_ARG') -or $settings.ContainsKey('OF_DUTY_EOBJ_HANDLER')) { throw 'First duty settings leaked.' }
    }
    elseif ($settings.ContainsKey('OF_CITY_FLIGHT') -or $settings.ContainsKey('OF_CITY_FLIGHT_CONFIRM')) { throw 'City desk leaked.' }
    if ($name.EndsWith('-sastasha-check')) {
        if ($settings.OF_DUTY_ENTER_ARG -cne '1' -or $settings.OF_DUTY_EOBJ_HANDLER -cne 'coral' -or $settings.OF_DUTY_SASTASHA_GATE -ne '1' -or
            $settings.OF_E27_LOOT_COFFERS -cne '1' -or $settings.OF_SASTASHA_PRESENCE -cne '1' -or $settings.OF_DUTY_WIRE -cne 'spawnid,acs-late,finder') { throw 'Missing first duty options.' }
    }
    $values = 1..2 | ForEach-Object {
        Invoke-WithProjectContent $settings { "$env:OF_QUEST_TRIAL/$env:OF_QUEST_LOCK_INTERIM" }
    }
    if ($values.Count -ne 2 -or $values[0] -ne $values[1] -or $values[0] -notmatch '^\d{5}(,\d{5})*/0$') { throw 'Split profile.' }
    try {
        Invoke-WithProjectContent $settings { throw 'simulate startup refusal' }
    } catch { if ($_.Exception.Message -ne 'simulate startup refusal') { throw } }
    if ((Test-Path Env:OF_QUEST_TRIAL) -or (Test-Path Env:OF_QB59_CONTEST) -or $env:OF_QUEST_LOCK_INTERIM -ne '0') { throw 'Profile leaked.' }
    if ((Get-ProjectContentOverlay $py).Count -ne $settings.Count) { throw 'Repeated resolution changed.' }
}
foreach ($city in $null,'limsa-banquet') {
    $env:OF_ARR_PROFILE = $city
    foreach ($profile in 'chapters','chapters-scenes') {
        $env:OF_CONTENT_PROFILE = $profile
        $settings = Get-ProjectContentOverlay $py
        $ids = $settings['OF_EXPANSION_QUEST_TRIAL']
        $expected = if ($profile -eq 'chapters') { 14 } else { 16 }
        if ($ids.Split(',').Length -ne $expected -or $settings.ContainsKey('OF_QUEST_TRIAL') -ne [bool]$city) { throw 'Unexpected selection.' }
        $checks = 1..2 | ForEach-Object {
            Invoke-WithProjectContent $settings { "$env:OF_EXPANSION_ROUTES/$env:OF_EXPANSION_TERRAIN/$env:OF_EXPANSION_QUEST_TRIAL" }
        }
        if ($checks[0] -ne $checks[1] -or $checks[0] -ne "1/1/$ids") { throw 'Chapter mismatch.' }
        foreach ($k in $settings.Keys) { if (Test-Path -LiteralPath ("Env:" + $k)) { throw 'Leaked chapter setting.' } }
    }
}
if ($PSVersionTable.PSVersion -ge [version]'7.5') {
    $env:OF_TEST_RESTORE_EMPTY = ''
    Invoke-WithProjectContent @{ OF_TEST_RESTORE_EMPTY = '1' } { if ($env:OF_TEST_RESTORE_EMPTY -ne '1') { throw 'Setting missing' } }
    if (-not (Test-Path Env:OF_TEST_RESTORE_EMPTY) -or $env:OF_TEST_RESTORE_EMPTY -ne '') { throw 'Empty setting lost.' }
    Remove-Item -LiteralPath Env:OF_TEST_RESTORE_EMPTY
}
$started = [Collections.Generic.List[object]]::new()
$fake = [pscustomobject]@{ HasExited = $false; Calls = 0 }
$fake | Add-Member -MemberType ScriptMethod -Name Kill -Value { $this.Calls++; $this.HasExited = $true }
$fake | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value { param($TimeoutMs) $this.HasExited }
$sample = @{ OF_OVERLAY_EXAMPLE = '1'; OF_SECOND_EXAMPLE = '1' }
try {
    $first = Invoke-WithProjectContent $sample { Remove-Item -LiteralPath Env:OF_OVERLAY_EXAMPLE; $fake } $started
    $null = Invoke-WithProjectContent $sample { throw 'second start failed' } $started
} catch {
    if ($_.Exception.Message -ne 'second start failed') { throw }
} finally {
    Stop-ProjectHosts $started
}
if ($fake.Calls -ne 1 -or $started.Count -ne 0 -or (Test-Path Env:OF_SECOND_EXAMPLE) -or (Test-Path Env:OF_OVERLAY_EXAMPLE)) {
    throw 'Failed startup cleanup leaked settings or a child.'
}
Stop-ProjectHosts $started
if ($fake.Calls -ne 1) { throw 'Repeated cleanup was not idempotent.' }
# A launched pair must give the rules host time to flush. The fake front
# reports a closed connection when killed. These checks never create processes.
foreach ($mode in 'graceful','timeout','error','preclosed','unknown') {
    $front = [pscustomobject]@{ HasExited = $false; Calls = 0 }
    $front | Add-Member -MemberType ScriptMethod -Name Kill -Value { $this.Calls++; $this.HasExited = $true }
    $front | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value { param($TimeoutMs) $this.HasExited }
    $rules = [pscustomobject]@{ HasExited = $mode -eq 'preclosed'; ExitCode = [int]($mode -eq 'error')
        Calls = 0; Waits = 0; Delayed = $mode -eq 'timeout'; Front = $front }
    $rules | Add-Member -MemberType ScriptMethod -Name Kill -Value { $this.Calls++; $this.HasExited = $true }
    $rules | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value {
        param($TimeoutMs)
        if ($TimeoutMs -eq 10000 -and $this.Front.HasExited) {
            $this.Waits++
            if (-not $this.Delayed) { $this.HasExited = $true }
        }
        $this.HasExited
    }
    if ($mode -eq 'unknown') { $rules.ExitCode = $null }
    $started.Add($rules)
    $started.Add($front)
    $warnings = @(Stop-ProjectHosts $started 3>&1)
    if ($started.Count -or $front.Calls -ne 1 -or -not $rules.HasExited -or
        $rules.Waits -ne [int]($mode -ne 'preclosed') -or $rules.Calls -ne [int]($mode -eq 'timeout') -or
        $warnings.Count -ne [int]($mode -in 'timeout','error','unknown')) { throw "Incorrect rules shutdown ($mode)." }
    if ($mode -eq 'unknown' -and "$warnings" -notmatch 'exit code unavailable') { throw 'Missing code was misclassified.' }
}

# Exercise redirected child handles on Windows, independently of the game.
if ($env:OS -eq 'Windows_NT') {
    foreach ($expected in 0,7) {
        try {
            $child = Invoke-WithProjectContent @{} {
                Start-Process -FilePath "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -WindowStyle Hidden -PassThru -RedirectStandardOutput 'NUL' -ArgumentList "-NoProfile -NonInteractive -Command Start-Sleep -Milliseconds 80; exit $expected"
            } $started
            if (-not $child.WaitForExit(8000)) { throw 'Exit probe timed out.' }
            $started.Add([pscustomobject]@{ HasExited = $true })
            $messages = @(Stop-ProjectHosts $started 3>&1 6>&1)
            if ($messages.Count -ne 1 -or "$messages" -notmatch "exited with code $expected\." -or
                ($messages[0] -is [System.Management.Automation.WarningRecord]) -ne ($expected -ne 0)) {
                throw "Incorrect redirected exit status ($expected): $messages"
            }
        } finally { Stop-ProjectHosts $started }
    }
}
'PASS redirected exit codes 0 and 7, unavailable code, timeout and normal shutdown'
'PASS offline launch profile, paired settings, chapter selection, failed startup rollback, deferred shutdown and syntax'
