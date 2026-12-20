# Called once before startup. No services or player data are opened here.
function Get-ProjectContentOverlay {
    param([Parameter(Mandatory)][string]$Python)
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
    foreach ($entry in $settings.PSObject.Properties) {
        if (($observation -or $followup) -and $specific.ContainsKey($entry.Name)) {
            if ($entry.Name -cnotmatch '^OF_[A-Z0-9_]+$' -or $entry.Value -isnot [string] -or
                $entry.Value -cne $specific[$entry.Name]) { throw 'Unexpected duty option.' }
            $overlay.Add($entry.Name,$entry.Value)
            continue
        }
        if ($entry.Name -in 'OF_CITY_FLIGHT','OF_CITY_FLIGHT_CONFIRM','OF_DUTY_SASTASHA_GATE','OF_SASTASHA_PRESENCE','OF_E27_LOOT_COFFERS','OF_DUTY_EOBJ_HANDLER','OF_DUTY_ENTER_ARG') { throw 'Unexpected duty probe.' }
        if ($entry.Name -cnotmatch '^OF_[A-Z0-9_]+$' -or $entry.Value -isnot [string] -or
            $entry.Value -cnotmatch '^(?:[01]|instance|candidate|spawnid,acs-late|[0-9]{5}(?:,[0-9]{5})*)$') {
            throw 'Invalid value in content profile.'
        }
        $overlay.Add($entry.Name,$entry.Value)
    }
    if ($env:OF_CONTENT_PROFILE -and -not $overlay.ContainsKey('OF_EXPANSION_QUEST_TRIAL')) { throw 'Missing chapter selection.' }
    if ($env:OF_ARR_PROFILE -and -not $overlay.ContainsKey('OF_QUEST_TRIAL')) { throw 'Missing trial selection.' }
    if ($observation -or $followup) {
        foreach ($key in $specific.Keys) {
            if ($overlay[$key] -cne $specific[$key]) { throw 'Incomplete duty selection.' }
        }
        if ($followup) { Write-Host "Selected follow-up duty check $($env:OF_ARR_PROFILE)" }
        else { Write-Host "Selected first duty check $($env:OF_ARR_PROFILE)" }
    }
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
