# Validate the effective values, including settings already supplied by Play-Trial.
# The Python resolver intentionally emits only changes to that environment.
function Assert-ProjectStoryRoute {
    param([Parameter(Mandatory)][string]$Selector, [Parameter(Mandatory)][hashtable]$Overlay)
    $required = @{OF_QUEST_LOCK_INTERIM='0'; OF_SCENES_NEW='1'; OF_DUTY='1'; OF_DUTY_COMBAT='1'}
    if ($Selector -ceq 'tidal-check') {
        $required += @{OF_QUEST_TRIAL='66897'; OF_DUTY_LEVIATHAN_TRIAL='1'; OF_EXPANSION_TERRAIN='1'
                       OF_ROOM_WARP='1'; OF_QUEST_VARS='1'; OF_DUTY_WIRE='spawnid,acs-late,finder,finder-929'}
        if ($env:OF_CONTENT_PROFILE -or $env:OF_MSQ_BATCH -or $Overlay.ContainsKey('OF_MSQ_BATCH') -or
            $Overlay.ContainsKey('OF_EXPANSION_QUEST_TRIAL') -or $Overlay.ContainsKey('OF_DUTY_MOOGLE_TRIAL') -or
            $Overlay.ContainsKey('OF_DUTY_THUNDER_TRIAL')) { throw 'Mixed Leviathan selection.' }
    } elseif ($Selector -cin 'thunder-check','thunder-phases-check') {
        $required += @{OF_QUEST_TRIAL='69421'; OF_DUTY_THUNDER_TRIAL='1'; OF_QUEST_RANGE='1'
                       OF_QUEST_RANGE_FALLBACK='1'; OF_EXPANSION_TERRAIN='1'
                       OF_DUTY_WIRE='spawnid,acs-late,finder,finder-929,finder-only-77'}
        if ($Selector -ceq 'thunder-phases-check') {
            $required['OF_THUNDER_PHASES'] = '1'
        } elseif ($Overlay.ContainsKey('OF_THUNDER_PHASES') -or $env:OF_THUNDER_PHASES) {
            throw 'Unexpected Thunder reinforcements.'
        }
        if ($env:OF_THUNDER_REPLAY -eq '1' -or $Overlay.ContainsKey('OF_THUNDER_REPLAY') -or
            $Overlay.ContainsKey('OF_EXPANSION_QUEST_TRIAL')) { throw 'Mixed Thunder profile.' }
    } elseif ($Selector -cmatch '^(uldah|limsa|gridania)-(archon|finale|dawn|escort|crown)$') {
        $first = @{uldah='66207'; gridania='65981'; limsa='65643'}[$Matches[1]]
        $crown = $Matches[2] -ceq 'crown'
        $escort = $crown -or $Matches[2] -ceq 'escort'
        $dawn = $escort -or $Matches[2] -ceq 'dawn'
        $finale = $dawn -or $Matches[2] -ceq 'finale'
        $tail = if ($finale) { ',66058,70057,69408,69409,70058' } else { ',66058,70057' }
        if ($dawn) { $tail += ',69410' }
        if ($escort) { $tail += ',66726' }
        $trials = $Overlay['OF_QUEST_TRIAL']
        if (-not $trials -or -not $trials.StartsWith("$first,") -or -not $trials.EndsWith($tail) -or
            $trials -match '(^|,)(66573|66711|69411|69412|69413|66725|66727|66728|69421)(,|$)' -or
            @($trials.Split(',') | Where-Object { $_ -ceq '66726' }).Count -ne [int]$escort -or
            (-not $dawn -and $trials -match '(^|,)69410(,|$)') -or
            (-not $finale -and $trials -match '(^|,)(69408|69409|70058)(,|$)')) {
            throw 'Incorrect city or ARR story order.'
        }
        $required += @{OF_QB5060='1'; OF_QUEST_EOBJ='1'; OF_QUEST_EOBJ_SPAWN='1'; OF_QUEST_VARS='1'
                       OF_QB_PROMPT='1'; OF_QUEST_BATTLE='instance'; OF_DUTY_WIRE='spawnid,acs-late'}
        if ($finale) {
            $required += @{OF_QUEST_EMOTE='1'; OF_DUTY_CASTRUM_TRIAL='1'; OF_DUTY_PRAETORIUM_TRIAL='1'
                           OF_DUTY_ULTIMA_TRIAL='1'; OF_QB5061='1'}
        }
        if ($dawn) {
            $required += @{OF_DAWN='1'; OF_CHASE='1'; OF_QUEST_ALLOW_HANDOVER='1'; OF_QUEST_EVENT_ENEMIES='1'
                           OF_QUEST_RANGE='1'; OF_QUEST_RANGE_FALLBACK='1'; OF_QUEST_VARS_SEED='1'}
        }
        if ($crown) {
            $required['OF_DUTY_MOOGLE_TRIAL'] = '1'
            $required['OF_EXPANSION_TERRAIN'] = '1'
            $required['OF_DUTY_WIRE'] = 'spawnid,acs-late,finder,finder-929'
        } elseif ($Overlay.ContainsKey('OF_DUTY_MOOGLE_TRIAL')) {
            throw 'Unexpected Moogle duty trial.'
        }
        if ($escort) {
            $required['OF_MOOGLE_ESCORT'] = '1'
        } elseif ($Overlay.ContainsKey('OF_MOOGLE_ESCORT')) {
            throw 'Unexpected escort trial.'
        }
    } else { throw 'Unknown ARR story check.' }
    foreach ($key in $required.Keys) {
        $effective = if ($Overlay.ContainsKey($key)) { $Overlay[$key] }
                     else { [Environment]::GetEnvironmentVariable($key,'Process') }
        if ($effective -cne $required[$key]) { throw "Incomplete ARR route option: $key" }
    }
}

# The general batch inherits the reviewed chapter menu. The dedicated escort
# must remain in the ARR trial selector, never the general chapter selector.
function Assert-ProjectChapterBatch {
    param([Parameter(Mandatory)][hashtable]$Overlay)
    if ($Overlay['OF_MSQ_BATCH'] -cne '1' -or
        $Overlay['OF_EXPANSION_QUEST_TRIAL'] -cne '67125,67127,67132,67136,67149,67178,67778,67891,69546,69549,69550,70062,67122,67129,67121,67128') {
        throw 'Unexpected chapter batch or trial list.'
    }
    foreach ($key in 'OF_SCENES_NEW','OF_EXPANSION_TERRAIN','OF_E27_EXPANSION_NPCS','OF_EXPANSION_ROUTES','OF_EXPANSION_SCENE_PROOF') {
        $effective = if ($Overlay.ContainsKey($key)) { $Overlay[$key] }
                     else { [Environment]::GetEnvironmentVariable($key,'Process') }
        if ($effective -cne '1') { throw "Incomplete chapter option: $key" }
    }
    if (-not $env:OF_ARR_PROFILE -and ($Overlay.ContainsKey('OF_QUEST_TRIAL') -or $Overlay.ContainsKey('OF_MOOGLE_ESCORT'))) {
        throw 'Unexpected ARR selection in standalone chapters.'
    }
}

# Standalone ARR handoff. Check the exact effective switches in both children.
function Assert-ProjectArrHandoff {
    param([Parameter(Mandatory)][hashtable]$Overlay)
    if ($env:OF_ARR_PROFILE -cne 'arr-handoff' -or $env:OF_CONTENT_PROFILE -or
        $env:OF_MSQ_BATCH -or $env:OF_EXPANSION_QUEST_TRIAL -or $env:OF_QUEST_VARS_COMPLETE -or
        ($env:OF_QUEST_BATTLE -and $env:OF_QUEST_BATTLE -cne 'instance')) { throw 'Mixed ARR handoff.' }
    $required = @{
        OF_QUEST_TRIAL='65900,65901,65904,65965,65954,65956,65957,65958,65959,65960,65962,65963'
        OF_QUEST_LOCK_INTERIM='0'; OF_QUEST_CUTSCENE_FLAGS='0'
        OF_MARKET='1'; OF_CRATE='1'; OF_INTERCEPT='1'; OF_OATH='1'; OF_CROSSROADS='1'
        OF_SEARCH65956='1'; OF_FORK65956='1'; OF_BANQUET='1'; OF_SCENES_NEW='1'
        OF_QUEST_VARS='1'; OF_QUEST_VARS_SEED='1'; OF_QUEST_SCENE_FLAGS='1'
        OF_QUEST_RANGE='1'; OF_QUEST_RANGE_FALLBACK='1'; OF_QUEST_EVENT_ENEMIES='1'
        OF_QUEST_EOBJ='1'; OF_QUEST_EOBJ_SPAWN='1'; OF_QUEST_ALLOW_HANDOVER='1'; OF_QUEST_REPORT_TRADE='1'
    }
    foreach ($key in $Overlay.Keys) {
        if (-not $required.ContainsKey($key)) { throw 'Unexpected ARR handoff option.' }
    }
    foreach ($key in $required.Keys) {
        $effective = if ($Overlay.ContainsKey($key)) { $Overlay[$key] }
                     else { [Environment]::GetEnvironmentVariable($key,'Process') }
        if ($effective -cne $required[$key]) { throw "Incomplete ARR handoff option: $key" }
    }
}

# Called once before startup. No services or player data are opened here.
function Get-ProjectContentOverlay {
    param([Parameter(Mandatory)][string]$Python)
    if (Test-Path -LiteralPath 'Env:OF_DUTY_LEVIATHAN_TRIAL') { throw 'Use the named Leviathan duty profile.' }
    if (Test-Path -LiteralPath 'Env:OF_DUTY_MOOGLE_TRIAL') { throw 'Use the named Moogle duty profile.' }
    if (Test-Path -LiteralPath 'Env:OF_MSQ_BATCH') { throw 'Use the named chapter profile for the batch.' }
    if (-not $env:OF_ARR_PROFILE -and -not $env:OF_CONTENT_PROFILE -and -not $env:OF_QB59_CONTEST) { return @{} }

    $resolver = Join-Path $PSScriptRoot 'content_profiles.py'
    $raw = & $Python -I -S -B -X utf8 $resolver
    if ($LASTEXITCODE -ne 0 -or -not $raw) { throw 'Invalid or unsupported content profile.' }
    $settings = $raw | ConvertFrom-Json
    $overlay = @{}
    $observation = $env:OF_ARR_PROFILE -cmatch '^(uldah|limsa|gridania)-sastasha-check$'
    $specific = @{OF_DUTY_SASTASHA_GATE='1'; OF_SASTASHA_PRESENCE='1'; OF_E27_LOOT_COFFERS='1'; OF_DUTY_EOBJ_HANDLER='coral'; OF_DUTY_ENTER_ARG='1'; OF_DUTY_WIRE='spawnid,acs-late,finder'}
    $followup = $env:OF_ARR_PROFILE -cmatch '^(uldah|limsa|gridania)-(tamtara|copperbell)-check$'
    if ($followup) {
        $condition = if ($env:OF_ARR_PROFILE.EndsWith('-tamtara-check')) { 2 } else { 3 }
        $specific = @{OF_CITY_FLIGHT='1'; OF_CITY_FLIGHT_CONFIRM='1'; OF_DUTY_WIRE="spawnid,acs-late,finder,finder-929,finder-only-$condition"}
    }
    $story = $env:OF_ARR_PROFILE -cmatch '^(uldah|limsa|gridania)-(archon|finale|dawn|escort|crown)$'
    $tidal = $env:OF_ARR_PROFILE -ceq 'tidal-check'
    if ($tidal) {
        $specific = @{OF_QUEST_TRIAL='66897'; OF_DUTY_LEVIATHAN_TRIAL='1'; OF_DUTY_WIRE='spawnid,acs-late,finder,finder-929'}
    }
    $thunder = $env:OF_ARR_PROFILE -cin 'thunder-check','thunder-phases-check'
    if ($thunder) {
        $specific = @{OF_QUEST_TRIAL='69421'; OF_DUTY_THUNDER_TRIAL='1'; OF_DUTY_WIRE='spawnid,acs-late,finder,finder-929,finder-only-77'}
        if ($env:OF_ARR_PROFILE -ceq 'thunder-phases-check') { $specific['OF_THUNDER_PHASES'] = '1' }
    }
    if ($story) {
        $specific = @{OF_QB5060='1'}
        if ($env:OF_ARR_PROFILE.EndsWith('-crown')) {
            $specific += @{OF_DUTY_MOOGLE_TRIAL='1'; OF_DUTY_WIRE='spawnid,acs-late,finder,finder-929'}
        }
        if ($env:OF_ARR_PROFILE -cmatch '-(escort|crown)$') { $specific['OF_MOOGLE_ESCORT'] = '1' }
        if ($env:OF_ARR_PROFILE -cmatch '-(dawn|escort|crown)$') { $specific += @{OF_DAWN='1'; OF_CHASE='1'} }
        if ($env:OF_ARR_PROFILE -cmatch '-(finale|dawn|escort|crown)$') {
            $specific += @{OF_DUTY_CASTRUM_TRIAL='1'; OF_DUTY_PRAETORIUM_TRIAL='1'; OF_DUTY_ULTIMA_TRIAL='1'; OF_QB5061='1'}
        }
    }
    $career = $env:OF_CONTENT_PROFILE -ceq 'chapters-jobs'
    $jobs = @{OF_HW_JOBS='1'; OF_HW_ENTRY='1'; OF_HW_QUALIFICATION='1'; OF_HW_QUESTS='1';
        OF_OPTIONAL_JOBS='MCH,DRK,AST'; OF_CLASS_CHANGE='1'; OF_SOUL_CRYSTALS='1'}
    foreach ($entry in $settings.PSObject.Properties) {
        if ($career -and $jobs.ContainsKey($entry.Name)) {
            if ($entry.Name -cnotmatch '^OF_[A-Z0-9_]+$' -or $entry.Value -isnot [string] -or
                $entry.Value -cne $jobs[$entry.Name]) { throw 'Unexpected career option.' }
            $overlay.Add($entry.Name,$entry.Value)
            continue
        }
        if (($observation -or $followup -or $thunder -or $tidal -or $story) -and $specific.ContainsKey($entry.Name)) {
            if ($entry.Name -cnotmatch '^OF_[A-Z0-9_]+$' -or $entry.Value -isnot [string] -or
                $entry.Value -cne $specific[$entry.Name]) { throw 'Unexpected duty option.' }
            $overlay.Add($entry.Name,$entry.Value)
            continue
        }
        if ($entry.Name -in 'OF_DUTY_LEVIATHAN_TRIAL','OF_DUTY_MOOGLE_TRIAL','OF_MOOGLE_ESCORT','OF_DAWN','OF_CHASE','OF_QB5060','OF_QB5061','OF_DUTY_CASTRUM_TRIAL','OF_DUTY_PRAETORIUM_TRIAL',
            'OF_DUTY_ULTIMA_TRIAL','OF_DUTY_THUNDER_TRIAL','OF_THUNDER_PHASES','OF_THUNDER_REPLAY') { throw 'Unexpected story option.' }
        if ($entry.Name -in 'OF_CITY_FLIGHT','OF_CITY_FLIGHT_CONFIRM','OF_DUTY_SASTASHA_GATE','OF_SASTASHA_PRESENCE','OF_E27_LOOT_COFFERS','OF_DUTY_EOBJ_HANDLER','OF_DUTY_ENTER_ARG') { throw 'Unexpected duty probe.' }
        if ($entry.Name -cnotmatch '^OF_[A-Z0-9_]+$' -or $entry.Value -isnot [string] -or
            $entry.Value -cnotmatch '^(?:[01]|instance|candidate|spawnid,acs-late|[0-9]{5}(?:,[0-9]{5})*)$') {
            throw 'Invalid value in content profile.'
        }
        $overlay.Add($entry.Name,$entry.Value)
    }
    if ($env:OF_CONTENT_PROFILE -and -not $overlay.ContainsKey('OF_EXPANSION_QUEST_TRIAL')) { throw 'Missing chapter selection.' }
    if ($env:OF_ARR_PROFILE -and -not $overlay.ContainsKey('OF_QUEST_TRIAL')) { throw 'Missing trial selection.' }
    if ($env:OF_ARR_PROFILE -ceq 'arr-handoff') {
        Assert-ProjectArrHandoff -Overlay $overlay
        Write-Host "Selected ARR route $($env:OF_ARR_PROFILE)"
    }
    if ($observation -or $followup -or $thunder -or $tidal -or $story) {
        foreach ($key in $specific.Keys) {
            if ($overlay[$key] -cne $specific[$key]) { throw 'Incomplete duty selection.' }
        }
        if ($thunder -or $tidal -or $story) {
            Assert-ProjectStoryRoute -Selector $env:OF_ARR_PROFILE -Overlay $overlay
            Write-Host "Selected ARR route $($env:OF_ARR_PROFILE)"
        }
        elseif ($followup) { Write-Host "Selected follow-up duty check $($env:OF_ARR_PROFILE)" }
        else { Write-Host "Selected first duty check $($env:OF_ARR_PROFILE)" }
    }
    if ($career) {
        if ($env:OF_ARR_PROFILE) { throw 'Use one standalone chapter selection.' }
        foreach ($key in $jobs.Keys) {
            $actual = if ($overlay.ContainsKey($key)) { $overlay[$key] }
                      else { [Environment]::GetEnvironmentVariable($key,'Process') }
            if ($actual -cne $jobs[$key]) { throw "Incomplete career option: $key" }
        }
        Assert-ProjectChapterBatch -Overlay $overlay
        Write-Host 'Selected chapter profile chapters-jobs'
    } elseif ($env:OF_CONTENT_PROFILE -ceq 'chapters-batch') {
        Assert-ProjectChapterBatch -Overlay $overlay
        Write-Host 'Selected chapter profile chapters-batch'
    } elseif ($overlay.ContainsKey('OF_MSQ_BATCH')) { throw 'Unexpected chapter batch.' }
    return $overlay
}

# Older Windows PowerShell lacks Start-Process -Environment. Keep the overlay
# local to each launch. Never let it leak into a later session or client copy.
function Invoke-WithProjectContent {
    param([hashtable]$Overlay,[scriptblock]$Action,[System.Collections.IList]$Started)
    $prior = @{}
    try {
        foreach ($name in $Overlay.Keys) {
            $prior[$name] = [Environment]::GetEnvironmentVariable($name,'Process')
            [Environment]::SetEnvironmentVariable($name,$Overlay[$name],'Process')
        }
        $result = & $Action
        # Retain each handle before rollback, even if cleanup of a later setting fails.
        if ($null -ne $Started -and $null -ne $result) {
            [void]$Started.Add($result)
            # Windows PowerShell 5.1 can lose ExitCode with redirected streams
            # unless we open the native handle while the child is still alive.
            if ($result -is [System.Diagnostics.Process]) { [void]$result.Handle }
        }
        $result
    } finally {
        foreach ($name in $prior.Keys) {
            # PowerShell may coerce a missing string into an existing empty key.
            if ($null -eq $prior[$name]) {
                if (Test-Path -LiteralPath ('Env:' + $name)) {
                    Remove-Item -LiteralPath ('Env:' + $name) -ErrorAction Stop
                }
            } else {
                [Environment]::SetEnvironmentVariable($name,$prior[$name],'Process')
            }
        }
    }
}

# Keep the actual handles from this launch. Never look up unrelated processes by name.
function Stop-ProjectHosts {
    param([System.Collections.IList]$Started)
    # Start order is [rules, front]. Closing the front delivers EOF to the
    # rules loop, which persists final positions and drains deferred writes.
    # A failed first startup has no front, so it cannot trigger this path.
    $paired = $Started.Count -eq 2
    for ($i = $Started.Count - 1; $i -ge 0; $i--) {
        $child = $Started[$i]
        try {
            if ($paired -and $i -eq 0) {
                if ($child.HasExited -or $child.WaitForExit(10000)) {
                    $code = $child.ExitCode
                    if ($null -eq $code) {
                        Write-Warning 'Rules host exit code unavailable. Check the rules log before resuming.'
                    } elseif ($code -ne 0) {
                        Write-Warning "Rules host exited with code $code. Check the rules log before resuming."
                    } else {
                        Write-Host 'Rules host exited with code 0.'
                    }
                    continue
                }
                Write-Warning 'Rules host timed out while closing. Pending changes may not have been saved.'
            }
            if (-not $child.HasExited) {
                $child.Kill()
                if (-not $child.WaitForExit(3000)) { Write-Warning 'Local host did not stop in time.' }
            }
        } catch {
            Write-Warning 'Local host cleanup could not be confirmed.'
        } finally {
            if ($child -is [IDisposable]) { $child.Dispose() }
        }
    }
    $Started.Clear()
}
