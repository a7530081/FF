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
$env:OF_ARR_PROFILE = $null
$env:OF_QUEST_TRIAL = $null
$env:OF_QUEST_LOCK_INTERIM = '0'
if ((Get-ProjectContentOverlay $py).Count) { throw 'No profile should be selected.' }
foreach ($name in 'uldah-envoy','gridania-copperbell','limsa-coast','limsa-contest') {
    $env:OF_ARR_PROFILE = $name
    $settings = Get-ProjectContentOverlay $py
    if ($settings.ContainsKey('OF_QB59_CONTEST') -ne $name.EndsWith('-contest')) { throw 'Unexpected contest selection.' }
    $values = 1..2 | ForEach-Object {
        Invoke-WithProjectContent $settings { "$env:OF_QUEST_TRIAL/$env:OF_QUEST_LOCK_INTERIM" }
    }
    if ($values.Count -ne 2 -or $values[0] -ne $values[1] -or $values[0] -notmatch '^\d{5}(,\d{5})*/0$') { throw 'Split profile.' }
    try {
        Invoke-WithProjectContent $settings { throw 'simulate startup refusal' }
    } catch { if ($_.Exception.Message -ne 'simulate startup refusal') { throw } }
    if ($env:OF_QUEST_TRIAL -or $env:OF_QUEST_LOCK_INTERIM -ne '0') { throw 'Profile leaked.' }
}
'PASS offline launch profile, paired settings, rollback and syntax'
