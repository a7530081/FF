# Offline only. Do not invoke the launcher. Run as a standalone PowerShell script.
param([switch]$BatchOnly, [switch]$CrownOnly, [switch]$TidalOnly)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/content_profile.ps1"
$py = "$PSScriptRoot/../original-client-study/venv/Scripts/python.exe"
$launcher = "$PSScriptRoot/../../Play-Original.ps1"
$errors = $null
$ast = [Management.Automation.Language.Parser]::ParseFile($launcher,[ref]$null,[ref]$errors)
if ($errors.Count) { throw 'Launcher syntax error' }
$commands = @($ast.FindAll({param($n) $n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -eq 'Invoke-WithProjectContent'}, $true))
if ($commands.Count -ne 2) { throw 'Host and front must use the same profile.' }
# Bind only the public parameters and evaluate the pure selector and result
# checker. Never execute the session wrapper, the pin checker or the child.
$preflight = "$PSScriptRoot/../codex/integration/arr-profile/check_local_duty.ps1"
$checkAst = [Management.Automation.Language.Parser]::ParseFile($preflight,[ref]$null,[ref]$errors)
if ($errors.Count) { throw 'Preflight syntax error.' }
$checkBody = $checkAst.EndBlock.Statements
$checker = @($checkBody | Where-Object { $_ -is [Management.Automation.Language.FunctionDefinitionAst] -and $_.Name -ceq 'Test-LocalDutyResult' })
$selectorLine = @($checkBody | Where-Object { $_ -is [Management.Automation.Language.AssignmentStatementAst] -and $_.Left.Extent.Text -ceq '$selector' })
$childArgs = @($checkBody | Where-Object { $_ -is [Management.Automation.Language.AssignmentStatementAst] -and $_.Left.Extent.Text -ceq '$start.Arguments' })
if ($checker.Count -ne 1 -or $selectorLine.Count -ne 1 -or $childArgs.Count -ne 1 -or
    $childArgs[0].Right.Extent.Text -cne "'/d /c Play-Trial.cmd -CheckOnly'") { throw 'Preflight contract changed.' }
$checkResult = $checker[0].Body.GetScriptBlock()
$bind = [scriptblock]::Create(($checkAst.ParamBlock.Extent.Text,$selectorLine[0].Extent.Text,'$selector') -join [Environment]::NewLine)
# Test only the new selection with -BatchOnly. No session paths are opened.
$batch = 'chapters-batch'
$batchLine = 'Selected chapter profile chapters-batch'
$done = 'PASS preflight only. No host or client started.'
$nl = [Environment]::NewLine
if (($CrownOnly -and $BatchOnly) -or ($TidalOnly -and ($CrownOnly -or $BatchOnly))) { throw 'Choose one focused check.' }
if (-not ($BatchOnly -or $CrownOnly)) {
    $routeName = 'tidal-check'
    if ((& $bind -Session live-00000000 -Route $routeName) -cne $routeName) { throw 'Wrong tidal selection.' }
    try {
        $null = & $bind -Session live-00000000 -Route $routeName -ContentProfile $batch
        throw 'Mixed Leviathan and chapter selection accepted.'
    } catch { if ($_.Exception.Message -cnotlike 'Only the dedicated escort*') { throw } }
    $inputs = @{OF_CONTENT_PROFILE=''; OF_ARR_PROFILE=$routeName; OF_DUTY_WIRE='spawnid,acs-late'; OF_SCENES_NEW='1'}
    Invoke-WithProjectContent $inputs {
        $report = @(Get-ProjectContentOverlay $py 6>&1)
        $settings = $report[-1]
        $messages = @($report | Where-Object { $_ -is [Management.Automation.InformationRecord] })
        if ($messages.Count -ne 1 -or -not (& $checkResult $routeName "$($messages[0])$nl$done" 0)) {
            throw 'Missing tidal selection marker.'
        }
        foreach ($key in 'OF_QUEST_TRIAL','OF_DUTY_WIRE','OF_DUTY_LEVIATHAN_TRIAL','OF_ROOM_WARP','OF_MSQ_BATCH') {
            $invalid = $settings.Clone()
            $invalid[$key] = if ($key -ceq 'OF_MSQ_BATCH') { '1' } else { '0' }
            $refused = $false
            try { Assert-ProjectStoryRoute $routeName $invalid } catch { $refused = $true }
            if (-not $refused) { throw "Accepted incorrect Leviathan option $key" }
        }
        foreach ($side in 'rules','front') {
            Invoke-WithProjectContent $settings {
                if ($env:OF_DUTY_LEVIATHAN_TRIAL -cne '1' -or $env:OF_QUEST_TRIAL -cne '66897' -or
                    $env:OF_ROOM_WARP -cne '1' -or $env:OF_DUTY_WIRE -cne 'spawnid,acs-late,finder,finder-929' -or
                    $env:OF_EXPANSION_TERRAIN -cne '1' -or $env:OF_MSQ_BATCH) { throw "Incomplete tidal selection for $side" }
            }
            if ($env:OF_DUTY_WIRE -cne 'spawnid,acs-late' -or (Test-Path -LiteralPath 'Env:OF_DUTY_LEVIATHAN_TRIAL')) {
                throw 'Leviathan option survived launch scope.'
            }
        }
    }
    'PASS tidal route, independent profile, manual finder, room and restoration'
    if ($TidalOnly) { return }
}
if (-not $BatchOnly) {
    foreach ($routeName in 'uldah-crown','gridania-crown','limsa-crown') {
        foreach ($chapterName in '',$batch) {
            $arguments = @{Session='live-00000000'; Route=$routeName}
            if ($chapterName) { $arguments.ContentProfile = $chapterName }
            if ((& $bind @arguments) -cne $routeName) { throw 'Crown preflight route mismatch.' }
            $inputs = @{OF_CONTENT_PROFILE=$chapterName; OF_ARR_PROFILE=$routeName; OF_LOCAL_SERVICES='systems'
                        OF_DUTY_WIRE='spawnid,acs-late'; OF_SCENES_NEW='1'}
            Invoke-WithProjectContent $inputs {
                $report = @(Get-ProjectContentOverlay $py 6>&1)
                $settings = $report[-1]
                $messages = @($report | Where-Object { $_ -is [Management.Automation.InformationRecord] })
                $text = ($messages -join $nl) + $nl + $done
                if (-not (& $checkResult $routeName $text 0 $chapterName) -or
                    (& $checkResult ($routeName -replace 'crown$', 'escort') $text 0 $chapterName)) {
                    throw 'Incorrect crown preflight selection.'
                }
                if ($settings.OF_DUTY_WIRE -cne 'spawnid,acs-late,finder,finder-929' -or
                    $settings.OF_DUTY_MOOGLE_TRIAL -cne '1' -or $settings.OF_MOOGLE_ESCORT -cne '1' -or
                    $settings.OF_EXPANSION_TERRAIN -cne '1' -or $settings.ContainsKey('OF_MSQ_BATCH') -ne [bool]$chapterName -or
                    -not $settings.OF_QUEST_TRIAL.EndsWith(',69410,66726')) { throw 'Incomplete crown trial.' }
                foreach ($bad in 'OF_DUTY_MOOGLE_TRIAL','OF_DUTY_WIRE','OF_MOOGLE_ESCORT','OF_EXPANSION_TERRAIN') {
                    $wrong = $settings.Clone()
                    $wrong[$bad] = if ($bad -ceq 'OF_DUTY_WIRE') { $settings.OF_DUTY_WIRE + ',finder-auto' } else { '0' }
                    $refused = $false
                    try { Assert-ProjectStoryRoute $routeName $wrong } catch { $refused = $true }
                    if (-not $refused) { throw "Crown preflight accepted incorrect $bad" }
                }
                $wrong = $settings.Clone()
                $wrong['OF_DUTY_WIRE'] = 'spawnid,acs-late'
                $refused = $false
                try { Assert-ProjectStoryRoute ($routeName -replace 'crown$', 'escort') $wrong } catch { $refused = $true }
                if (-not $refused) { throw 'Crown trial leaked into escort.' }
                foreach ($side in 'rules','front') {
                    Invoke-WithProjectContent $settings {
                        if ($env:OF_DUTY_MOOGLE_TRIAL -cne '1' -or $env:OF_DUTY_WIRE -cne 'spawnid,acs-late,finder,finder-929' -or
                            $env:OF_DUTY_COMBAT -cne '1' -or $env:OF_EXPANSION_TERRAIN -cne '1') {
                            throw "Incomplete crown overlay for $side"
                        }
                    }
                    if ($env:OF_DUTY_WIRE -cne 'spawnid,acs-late' -or (Test-Path -LiteralPath 'Env:OF_DUTY_MOOGLE_TRIAL')) {
                        throw 'Crown trial survived launch scope.'
                    }
                }
            }
        }
    }
    'PASS three crown selections with and without the chapter batch, manual finder and restoration'
    if ($CrownOnly) { return }
}
foreach ($bad in (@{ContentProfile='chapters'}, @{ContentProfile='CHAPTERS-BATCH'},
                   @{ContentProfile=$batch;City='uldah'}, @{ContentProfile=$batch;Duty='tamtara'},
                   @{ContentProfile=$batch;Route='thunder-check'})) {
    try {
        $null = & $bind -Session live-00000000 @bad
        throw 'Unsafe chapter option accepted.'
    } catch [Management.Automation.ParameterBindingException] {
    } catch {
        if ($_.Exception.Message -cnotlike 'Only the dedicated escort*') { throw }
    }
}
foreach ($routeName in '','uldah-escort','gridania-escort','limsa-escort') {
    $arguments = @{Session='live-00000000'; ContentProfile=$batch}
    if ($routeName) { $arguments.Route = $routeName }
    if ((& $bind @arguments) -cne $routeName) { throw 'Incorrect chapter route binding.' }
    $prefix = if ($routeName) { "Selected ARR route $routeName$nl" } else { '' }
    $expected = "$prefix$batchLine$nl$done"
    foreach ($bad in ("$prefix$done", "$prefix$batchLine$nl$batchLine$nl$done", "$prefix$done$nl$batchLine",
                      "$prefix$batchLine-extra$nl$done", "Selected ARR route thunder-check$nl$expected")) {
        if (& $checkResult $routeName $bad 0 $batch) { throw 'Incomplete or repeated chapter marker accepted.' }
    }
    if (& $checkResult $routeName $expected 1 $batch) { throw 'Failed chapter preflight accepted.' }
    $inputs = @{ OF_ARR_PROFILE=$routeName; OF_CONTENT_PROFILE=$batch; OF_SCENES_NEW='1'; OF_LOCAL_SERVICES='systems' }
    Invoke-WithProjectContent $inputs {
        $report = @(Get-ProjectContentOverlay $py 6>&1)
        $settings = $report[-1]
        $messages = @($report | Where-Object { $_ -is [Management.Automation.InformationRecord] })
        $text = ($messages -join $nl) + $nl + $done
        if ($text -cne $expected -or -not (& $checkResult $routeName $text 0 $batch)) {
            throw 'Chapter preflight marker mismatch.'
        }
        if ($settings.ContainsKey('OF_MOOGLE_ESCORT') -ne [bool]$routeName -or
            $settings.ContainsKey('OF_QUEST_TRIAL') -ne [bool]$routeName -or
            $settings.ContainsKey('OF_SCENES_NEW')) { throw 'Incorrect chapter or inherited selection.' }
        foreach ($key in 'OF_MSQ_BATCH','OF_EXPANSION_TERRAIN','OF_E27_EXPANSION_NPCS','OF_SCENES_NEW','OF_EXPANSION_QUEST_TRIAL') {
            $invalid = $settings.Clone()
            $invalid[$key] = '0'
            $refused = $false
            try { Assert-ProjectChapterBatch $invalid } catch { $refused = $true }
            if (-not $refused) { throw "Accepted invalid chapter setting $key" }
        }
        foreach ($side in 'rules','front') {
            Invoke-WithProjectContent $settings {
                if ($env:OF_MSQ_BATCH -cne '1' -or $env:OF_SCENES_NEW -cne '1' -or $env:OF_EXPANSION_TERRAIN -cne '1' -or
                    $env:OF_E27_EXPANSION_NPCS -cne '1' -or [bool]$env:OF_MOOGLE_ESCORT -ne [bool]$routeName) {
                    throw "Incomplete batch on $side"
                }
            }
            if (Test-Path -LiteralPath 'Env:OF_MSQ_BATCH') { throw 'Chapter option leaked after launch scope.' }
        }
    }
}
'PASS chapter batch selection, all escort combinations, markers, refusal and restoration'
if ($BatchOnly) { return }
$routes = 'uldah-archon','gridania-archon','limsa-archon','uldah-finale','gridania-finale','limsa-finale','uldah-dawn','gridania-dawn','limsa-dawn','uldah-escort','gridania-escort','limsa-escort','uldah-crown','gridania-crown','limsa-crown','thunder-check','thunder-phases-check','tidal-check'
foreach ($session in 'live-65781004','live-ced46277') {
    foreach ($routeName in $routes) {
        if ((& $bind -Session $session -Route $routeName) -cne $routeName) { throw 'Bad explicit route binding.' }
    }
    foreach ($cityName in 'uldah','gridania','limsa') {
        if ((& $bind -Session $session -City $cityName) -cne "$cityName-sastasha-check") { throw 'Changed default duty.' }
        foreach ($dutyName in 'sastasha','tamtara','copperbell') {
            if ((& $bind $session $cityName $dutyName) -cne "$cityName-$dutyName-check") { throw 'Changed positional duty.' }
        }
    }
}
foreach ($invalid in (@{Route='all'},@{Route='uldah-council'},@{Route='uldah-dawn-66726'},@{Route='THUNDER-CHECK'},
                      @{Route='uldah-finale,limsa-finale'},@{Route='thunder-check';City='limsa'},
                      @{Route='limsa-archon';Duty='sastasha'},@{Route='uldah-archon';City='uldah';Duty='tamtara'})) {
    try {
        $null = & $bind -Session live-65781004 @invalid
        throw 'Unexpected route accepted.'
    } catch [Management.Automation.ParameterBindingException] {}
}
try {
    $null = & $bind live-65781004 'limsa-archon'
    throw 'Positional route accepted.'
} catch [Management.Automation.ParameterBindingException] {}
$done = 'PASS preflight only. No host or client started.'
$marker = 'Selected ARR route limsa-finale'
$nl = [Environment]::NewLine
foreach ($bad in ($done, $marker, "$marker-extra$nl$done", "$done$nl$marker", "$marker$nl$marker$nl$done",
                  "$marker$nl$done$nl$done", "Selected ARR route uldah-finale$nl$done",
                  "Selected first duty check limsa-finale$nl$done")) {
    if (& $checkResult 'limsa-finale' $bad 0) { throw 'Mismatched preflight output accepted.' }
}
if (& $checkResult 'limsa-finale' "$marker$nl$done" 2) { throw 'Failed preflight accepted.' }

$env:OF_CONTENT_PROFILE = $null
$env:OF_QB59_CONTEST = $null
$env:OF_ARR_PROFILE = $null
$env:OF_QUEST_TRIAL = $null
$env:OF_QUEST_LOCK_INTERIM = '0'
if ((Get-ProjectContentOverlay $py).Count) { throw 'No profile should be selected.' }
# Keep the review list independent from the resolver and exercise every city.
$cityStages = @(
    'sastasha','tamtara','copperbell','camp','ifrit','companies','sylph','sylph-rescue','wine','toto',
    'wilred','manor','coast','contest','banquet','titan','aftermath','highlands','vigil','return',
    'campfire','wind','breakout','council','archon','finale','dawn','escort','crown','sastasha-check','tamtara-check','copperbell-check'
)
$profiles = @('uldah-envoy','gridania-forest','limsa-envoy','thunder-check','thunder-phases-check','tidal-check','arr-handoff')
foreach ($city in 'uldah','gridania','limsa') {
    foreach ($stage in $cityStages) { $profiles += "$city-$stage" }
}
$listed = & $py -I -S -B -X utf8 "$PSScriptRoot/content_profiles.py" --list
if ($LASTEXITCODE -ne 0 -or -not $listed) { throw 'Preset list unavailable.' }
$actual = $listed | ConvertFrom-Json
if ($profiles.Count -ne 103 -or (Compare-Object -ReferenceObject $profiles -DifferenceObject $actual -CaseSensitive)) {
    throw 'Unreviewed preset list.'
}
foreach ($name in $profiles) {
    $env:OF_ARR_PROFILE = $name
    $report = @(Get-ProjectContentOverlay $py 6>&1)
    $settings = $report[-1]
    $messages = @($report | Where-Object { $_ -is [Management.Automation.InformationRecord] })
    if ($name -ceq 'arr-handoff' -or $name -in $routes -or $name -cmatch '-(sastasha|tamtara|copperbell)-check$') {
        if ($messages.Count -ne 1 -or -not (& $checkResult $name "$($messages[0])$nl$done" 0)) {
            throw "Missing or incorrect selection line for $name"
        }
    } elseif ($messages.Count) { throw 'Unexpected preflight marker.' }
    if ($name -ceq 'arr-handoff') {
        Assert-ProjectArrHandoff $settings
        foreach ($key in 'OF_QUEST_TRIAL','OF_MARKET','OF_QUEST_RANGE','OF_QUEST_REPORT_TRADE','OF_QUEST_EOBJ_SPAWN','OF_QUEST_VARS_SEED') {
            $changed = $settings.Clone()
            $changed[$key] = '0'
            $refused = $false
            try { Assert-ProjectArrHandoff $changed } catch { $refused = $true }
            if (-not $refused) { throw "Unverified handoff option accepted: $key" }
        }
    }
    if ($settings.ContainsKey('OF_QB59_CONTEST') -ne ($name -match '-(contest|banquet|titan|aftermath|highlands|vigil|return|campfire|wind|breakout|council|archon|finale|dawn|escort|crown)$')) { throw 'Unexpected contest selection.' }
    if ($settings.ContainsKey('OF_DUTY_TITAN_TRIAL') -ne ($name -match '-(titan|aftermath|highlands|vigil|return|campfire|wind|breakout|council|archon|finale|dawn|escort|crown)$')) { throw 'Unexpected Titan selection.' }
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
    $archon = $name -cmatch '-(archon|finale|dawn|escort|crown)$'
    $crown = $name.EndsWith('-crown')
    $escort = $crown -or $name.EndsWith('-escort')
    if ($settings.ContainsKey('OF_DUTY_MOOGLE_TRIAL') -ne $crown) { throw 'Crown setting missing or leaked.' }
    $dawn = $escort -or $name.EndsWith('-dawn')
    if (($settings.OF_MOOGLE_ESCORT -ceq '1') -ne $escort -or
        @($settings.OF_QUEST_TRIAL.Split(',') | Where-Object { $_ -ceq '66726' }).Count -ne [int]$escort) {
        throw 'Escort setting missing or leaked.'
    }
    $finale = $dawn -or $name.EndsWith('-finale')
    if (($settings.OF_DAWN -ceq '1') -ne $dawn -or ($settings.OF_CHASE -ceq '1') -ne $dawn) {
        throw 'Dawn setting missing or leaked.'
    }
    $tidal = $name -ceq 'tidal-check'
    if ($settings.ContainsKey('OF_DUTY_LEVIATHAN_TRIAL') -ne $tidal) { throw 'Leviathan flag missing or leaked.' }
    $phases = $name -ceq 'thunder-phases-check'
    $thunder = $phases -or $name -ceq 'thunder-check'
    if ($settings.ContainsKey('OF_THUNDER_PHASES') -ne $phases -or
        ($phases -and $settings.OF_THUNDER_PHASES -cne '1')) { throw 'Unexpected Thunder phase option.' }
    if ($thunder) {
        $wrongPhase = $settings.Clone()
        if ($phases) { $wrongPhase.Remove('OF_THUNDER_PHASES') } else { $wrongPhase['OF_THUNDER_PHASES'] = '1' }
        $refused = $false
        try { Assert-ProjectStoryRoute $name $wrongPhase } catch { $refused = $true }
        if (-not $refused) { throw 'Mismatched Thunder mode accepted.' }
    }
    if (($settings.OF_QB5060 -ceq '1') -ne $archon) { throw 'Archon setting missing or leaked.' }
    foreach ($key in 'OF_DUTY_CASTRUM_TRIAL','OF_DUTY_PRAETORIUM_TRIAL','OF_DUTY_ULTIMA_TRIAL','OF_QB5061') {
        if (($settings[$key] -ceq '1') -ne $finale) { throw "Finale setting missing or leaked: $key" }
    }
    if ($archon) {
        $tail = if ($finale) { ',66058,70057,69408,69409,70058' } else { ',66058,70057' }
        if ($dawn) { $tail += ',69410' }
        if ($escort) {
            $tail += ',66726'
            foreach ($badTail in (',66726',',66727',',66728')) {
                $wrongIds = $settings.Clone()
                $wrongIds['OF_QUEST_TRIAL'] += $badTail
                $refused = $false
                try { Assert-ProjectStoryRoute $name $wrongIds } catch { $refused = $true }
                if (-not $refused) { throw 'Duplicate or later trial accepted in escort profile.' }
            }
        }
        if (-not $settings.OF_QUEST_TRIAL.EndsWith($tail) -or
            $settings.OF_QUEST_TRIAL -match '(^|,)(66573|66711|69411|69412|69413|66725|66727|66728|69421)(,|$)') {
            throw 'Incorrect end-of-ARR trial order.'
        }
    }
    if (($settings.OF_DUTY_THUNDER_TRIAL -ceq '1') -ne $thunder -or
        ($settings.OF_EXPANSION_TERRAIN -ceq '1') -ne ($thunder -or $crown -or $tidal)) { throw 'Unexpected trial selection.' }
    if ($thunder -and ($settings.OF_QUEST_TRIAL -cne '69421' -or $settings.OF_QUEST_RANGE -cne '1' -or
        $settings.OF_QUEST_RANGE_FALLBACK -cne '1' -or $settings.OF_DUTY_COMBAT -cne '1' -or
        $settings.OF_DUTY_WIRE -cne 'spawnid,acs-late,finder,finder-929,finder-only-77' -or
        $settings.ContainsKey('OF_THUNDER_REPLAY'))) { throw 'Incomplete Thunder selection.' }
    if ($name -in $routes) {
        $key = if ($tidal) { 'OF_DUTY_LEVIATHAN_TRIAL' } elseif ($escort) { 'OF_MOOGLE_ESCORT' } elseif ($dawn) { 'OF_CHASE' } elseif ($thunder) { 'OF_QUEST_RANGE' } elseif ($finale) { 'OF_QB5061' } else { 'OF_QUEST_EOBJ_SPAWN' }
        foreach ($wrong in ($key,'OF_QUEST_TRIAL','OF_DUTY_WIRE')) {
            $incomplete = $settings.Clone()
            $incomplete[$wrong] = '0'
            $refused = $false
            try { Assert-ProjectStoryRoute $name $incomplete } catch { $refused = $true }
            if (-not $refused) { throw "Bad $wrong accepted for $name" }
        }
    }
    $values = 1..2 | ForEach-Object {
        Invoke-WithProjectContent $settings {
            foreach ($key in $settings.Keys) {
                if ([Environment]::GetEnvironmentVariable($key, 'Process') -cne $settings[$key]) {
                    throw "Host/front option mismatch: $key"
                }
            }
            "$env:OF_QUEST_TRIAL/$env:OF_QUEST_LOCK_INTERIM"
        }
    }
    if ($values.Count -ne 2 -or $values[0] -ne $values[1] -or $values[0] -notmatch '^\d{5}(,\d{5})*/0$') { throw 'Split profile.' }
    try {
        Invoke-WithProjectContent $settings { throw 'simulate startup refusal' }
    } catch { if ($_.Exception.Message -ne 'simulate startup refusal') { throw } }
    if ((Test-Path Env:OF_QUEST_TRIAL) -or (Test-Path Env:OF_QB59_CONTEST) -or $env:OF_QUEST_LOCK_INTERIM -ne '0') { throw 'Profile leaked.' }
    $again = Get-ProjectContentOverlay $py
    if ($again.Count -ne $settings.Count) { throw 'Repeated resolution changed.' }
    foreach ($key in $settings.Keys) {
        if ($again[$key] -cne $settings[$key]) { throw "Setting changed after rollback: $key" }
    }
}
if (Test-Path Env:OF_THUNDER_PHASES) { throw 'Thunder phase setting leaked.' }
'PASS preflight parameter binding for both sessions and exact no-start markers (no wrapper invoked)'
"PASS $($profiles.Count) paired profiles including Archon, finale, Dawn, escort, crown and Thunder"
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
