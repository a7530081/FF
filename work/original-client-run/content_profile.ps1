# Called once before startup. No services or player data are opened here.
function Get-ProjectContentOverlay {
    param([Parameter(Mandatory)][string]$Python)
    if (-not $env:OF_ARR_PROFILE -and -not $env:OF_QB59_CONTEST) { return @{} }

    $resolver = Join-Path $PSScriptRoot 'content_profiles.py'
    $raw = & $Python -I -S -B -X utf8 $resolver
    if ($LASTEXITCODE -ne 0 -or -not $raw) { throw 'Invalid or unsupported content profile.' }
    $settings = $raw | ConvertFrom-Json
    $overlay = @{}
    foreach ($entry in $settings.PSObject.Properties) {
        if ($entry.Name -cnotmatch '^OF_[A-Z0-9_]+$' -or $entry.Value -isnot [string] -or
            $entry.Value -cnotmatch '^(?:[01]|instance|candidate|spawnid,acs-late|[0-9]{5}(?:,[0-9]{5})*)$') {
            throw 'Invalid value in content profile.'
        }
        $overlay.Add($entry.Name,$entry.Value)
    }
    if (-not $overlay.ContainsKey('OF_QUEST_TRIAL')) { throw 'Missing trial selection.' }
    return $overlay
}

# Older Windows PowerShell lacks Start-Process -Environment. Keep the overlay
# local to each launch. Never let it leak into a later session or client copy.
function Invoke-WithProjectContent {
    param([hashtable]$Overlay,[scriptblock]$Action)
    $prior = @{}
    try {
        foreach ($name in $Overlay.Keys) {
            $prior[$name] = [Environment]::GetEnvironmentVariable($name,'Process')
            [Environment]::SetEnvironmentVariable($name,$Overlay[$name],'Process')
        }
        & $Action
    } finally {
        foreach ($name in $prior.Keys) {
            [Environment]::SetEnvironmentVariable($name,$prior[$name],'Process')
        }
    }
}
