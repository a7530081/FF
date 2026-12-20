$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/ruby-focus.ps1"
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$off = Assert-RubyFocusProfile -ProjectRoot $root
$on = Assert-RubyFocusProfile -ProjectRoot $root -Dive
if ($off.Count -or $on.Count -ne 1 -or $on.OF_DIVE -cne '1') { throw 'Incorrect isolated options.' }
$prior = $env:OF_DIVE
Invoke-WithProjectContent $on {
    if ($env:OF_DIVE -cne '1') { throw 'Dive request missing in launch scope.' }
}
if ($env:OF_DIVE -cne $prior) { throw 'Dive request leaked.' }
try {
    Invoke-WithProjectContent $on { throw 'probe startup interrupted' }
} catch { if ($_.Exception.Message -cne 'probe startup interrupted') { throw } }
if ($env:OF_DIVE -cne $prior) { throw 'Dive request survived interruption.' }
foreach ($item in (@{OF_DIVE='1'}, @{OF_NO_QUESTS='1'}, @{OF_NO_TRAVEL='1'}, @{OF_FLIGHT='1'},
                    @{OF_CONTENT_PROFILE='chapters-scenes'}, @{OF_ARR_PROFILE='tidal-check'},
                    @{OF_QUEST_TRIAL='68022'}, @{OF_MSQ_BATCH='1'}, @{OF_PREGRANT='1'})) {
    Invoke-WithProjectContent $item {
        $refused = $false
        try { $null = Assert-RubyFocusProfile -ProjectRoot $root -Dive } catch { $refused = $true }
        if (-not $refused) { throw 'Unsafe inherited setting accepted.' }
    }
}
Invoke-WithProjectContent @{OF_CONTENT_PROFILE='chapters-batch'; OF_LOCAL_SERVICES='systems'
                            OF_NO_TRAVEL='0'; OF_NO_QUESTS='0'; OF_DIVE='0'} {
    $request = Assert-RubyFocusProfile -ProjectRoot $root -Dive
    if ($request.OF_DIVE -cne '1' -or $env:OF_DIVE -cne '0') { throw 'Unexpected inherited state.' }
}
$wrongRoot = $false
try { $null = Assert-RubyFocusProfile -ProjectRoot $PSScriptRoot -Dive } catch { $wrongRoot = $true }
if (-not $wrongRoot) { throw 'Wrong project accepted.' }
'PASS chapter probe only, no client or host, default off, explicit on, cleanup, disabled travel and mixed options rejected.'
