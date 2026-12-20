# Only for the isolated Ruby Sea probe. No host, client or player data here.
$script:RubyFocusRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$allowedRoots = @(
    [IO.Path]::GetFullPath((Join-Path $script:RubyFocusRoot 'work/codex/integration/msq-focus'))
    [IO.Path]::GetFullPath((Join-Path $script:RubyFocusRoot 'work/codex/cache/arr28-profiles'))
)
if ($PSScriptRoot -notin $allowedRoots -or
    ((Get-Item -LiteralPath $PSScriptRoot -ErrorAction Stop).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Unexpected isolated Ruby probe directory.'
}
. (Join-Path $script:RubyFocusRoot 'work/original-client-run/content_profile.ps1')

function Assert-RubyFocusProfile {
    param([Parameter(Mandatory)][string]$ProjectRoot, [switch]$Dive)
    $resolved = (Resolve-Path -LiteralPath $ProjectRoot -ErrorAction Stop).ProviderPath
    if ($resolved -ne $script:RubyFocusRoot) { throw 'Ruby probe project root mismatch.' }
    # Check before the runner cleans inherited variables. Do not accept a
    # caller-supplied quest, dive ability, travel override or second route.
    $allowed = @{OF_CONTENT_PROFILE='chapters-batch'; OF_LOCAL_SERVICES='systems'
                 OF_NO_TRAVEL='0'; OF_NO_QUESTS='0'; OF_DIVE='0'}
    foreach ($name in [Environment]::GetEnvironmentVariables('Process').Keys) {
        if ($name -notlike 'OF_*') { continue }
        if (-not $allowed.ContainsKey($name)) { throw 'Unexpected inherited option in Ruby probe.' }
        $value = [Environment]::GetEnvironmentVariable($name,'Process')
        if ($value -and $value -cne $allowed[$name]) { throw 'Conflicting option in Ruby probe.' }
    }
    $python = Join-Path $resolved 'work/original-client-study/venv/Scripts/python.exe'
    $selector = @{OF_CONTENT_PROFILE='chapters-batch'; OF_LOCAL_SERVICES='systems'}
    $settings = Invoke-WithProjectContent $selector { Get-ProjectContentOverlay -Python $python }
    foreach ($key in 'OF_MSQ_BATCH','OF_SCENES_NEW','OF_E27_EXPANSION_NPCS','OF_EXPANSION_TERRAIN') {
        if ($settings[$key] -cne '1') { throw "Missing Ruby probe gate $key" }
    }
    foreach ($key in 'OF_DIVE','OF_FLIGHT','OF_NO_TRAVEL','OF_NO_QUESTS','OF_QUEST_TRIAL','OF_ARR_PROFILE') {
        if ($settings.ContainsKey($key)) { throw "Unexpected Ruby probe option $key" }
    }
    # The test process alone receives this request. It clears it on entry,
    # verifies dry ground with dive off, then asks the host to verify swimming.
    if ($Dive) { return @{OF_DIVE='1'} }
    return @{}
}
