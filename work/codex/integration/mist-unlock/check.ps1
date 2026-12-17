#requires -Version 7.2
[CmdletBinding()]
param(
    [ValidatePattern('^[a-f0-9]{32}$')] [string] $LandingRun,
    [switch] $AsJson
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$client = 'data/original-client'
$lane = "$client/quests/e27-side-lanoscea"
$q = 66750
$checks = [System.Collections.Generic.List[string]]::new()

function Read-MistTable([string]$Relative) {
    $path = Join-Path $root $Relative
    $file = Get-Item -LiteralPath $path
    if ($file.Length -gt 4MB -or $file.LinkType) { throw "Unexpected file $Relative" }
    return Get-Content -LiteralPath $path -Raw -Encoding utf8 | ConvertFrom-Json -AsHashtable -Depth 60
}
function Confirm-MistEvidence([bool]$Pass, [string]$Label) {
    if (!$Pass) { throw "Evidence mismatch: $Label" }
    $checks.Add($Label)
}
function Get-MistRow($Rows, [string]$Field, [long]$Number) {
    $match = @($Rows | Where-Object { $_[$Field] -eq $Number })
    Confirm-MistEvidence ($match.Count -eq 1) "one $Field=$Number"
    return $match[0]
}
function Test-MistPoint($Left, $Right) {
    if ($Left.Count -ne 3 -or $Right.Count -ne 3) { return $false }
    foreach ($axis in 0..2) {
        if ($null -eq $Left[$axis] -or $null -eq $Right[$axis] -or
            !([Math]::Abs($Left[$axis]-$Right[$axis]) -lt 0.01)) { return $false }
    }
    return $true
}

$side = Read-MistTable "$lane/$q.json"
$scene = Read-MistTable "data/story/scenes/$q.json"
$meta = $side.e27SideLanoscea
$reward = Get-MistRow (Read-MistTable "$client/items/quest-rewards.json").quests 'quest' $q
Confirm-MistEvidence ($side.questId -eq $q -and $scene.questId -eq $q -and $scene.nativeId -ceq 'SubCts805_01214' -and
    $side.nativeId -ceq $scene.nativeId -and $reward.name -ceq $side.name -and $scene.name -ceq $side.name) 'quest identity'
Confirm-MistEvidence ($side.level -eq 5 -and $reward.level -eq 5 -and $meta.classJobCategory.id -eq 1 -and
    $reward.questClassJobCategory -eq 1 -and $meta.hub.territoryId -eq 135 -and $meta.Contains('previous') -and
    $meta.previous.Count -eq 0 -and $reward.issuerEnpc -eq 1002579) 'level, class, issuer and no listed prerequisite'
Confirm-MistEvidence ($reward.gil -eq 132 -and $side.rewards.gil -eq 132 -and $side.rewards.expFactor -eq 50 -and
    $side.rewards.expAmount -eq 175 -and $side.rewards.expAmountLabel -match '^INFERRED' -and
    $reward.fixed.Count -eq 0 -and $reward.options.Count -eq 0) 'reward fields, local experience inferred'

$registry = Read-MistTable "$lane/register.json"
$held = Get-MistRow $registry.closed 'questId' $q
Confirm-MistEvidence ($meta.status -ceq 'closed' -and $side.Contains('steps') -and $side.steps.Count -eq 0 -and
    $held.blockerCodes -contains 'STEPS-NOT-TYPED' -and $meta.blockers.code -contains 'STEPS-NOT-TYPED' -and
    $registry.register -notcontains $q -and $registry.proposedRegister -notcontains $q) 'untyped side quest remains closed'
$vars = Read-MistTable "$client/quests/quest-vars.json"
$player = Read-MistTable "$client/quests/playable.json"
$unlocks = Read-MistTable "$client/quests/unlocks.json"
foreach ($index in @($vars, $player, $unlocks)) {
    Confirm-MistEvidence ($index.quests.Count -gt 0 -and $index.quests.questId -notcontains $q) "not registered by $($index.quests.Count)-row index"
}
$source = "$lane/$q.json"
Confirm-MistEvidence ($vars.inputs[$source] -eq (Get-FileHash -LiteralPath (Join-Path $root $source) -Algorithm SHA256).Hash) 'quest-vars has only a matching input hash'
foreach ($num in 1,2) {
    $gap = Read-MistTable "$client/quests/e27-gap-unlock-$num/register.json"
    $indexRows = @($gap.candidates) + @($gap.held) + @($gap.covered)
    Confirm-MistEvidence ($gap.candidates.Count -gt 0 -and $indexRows.questId -notcontains $q -and
        $gap.register -notcontains $q) "not in gap-unlock-$num"
}
$jobs = Read-MistTable "$client/catalogue/job-quests.json"
$jobRows = @($jobs.jobs.chain) + @($jobs.jobs.classJobUnlockQuests) + @($jobs.jobs.guildJoinQuest) + @($jobs.jobs.unlockQuest)
Confirm-MistEvidence ($jobs.jobs.Count -gt 0 -and $jobRows.id -notcontains $q) 'not a guild, class or job chain step'

$stations = @(
    @{ Actor='ACTOR0'; Zone=135; Base=1002579; Instance=3882427; Role='issuer+target'; Position=@(508.0385,79.1741,-61.9561) }
    @{ Actor='ACTOR1'; Zone=135; Base=1005529; Instance=4505904; Role='involved'; Position=@(593.2255,61.7342,-113.9624) }
    @{ Actor='ACTOR2'; Zone=339; Base=1005881; Instance=4575561; Role='involved'; Position=@(-18.6016,49.0249,-113.4152) }
)
$tables = @{}
foreach ($zone in 135,339,129) { $tables[$zone] = Read-MistTable "$client/npcs/$zone.json" }
foreach ($station in $stations) {
    $actor = $scene.defines[$station.Actor]
    $npc = Get-MistRow $tables[$station.Zone].npcs 'instanceId' $station.Instance
    $handler = Get-MistRow $npc.handlers 'handlerId' $q
    Confirm-MistEvidence ($actor.value -eq $station.Base -and $npc.enpcBaseId -eq $actor.value -and
        $actor.name -ceq $npc.name -and $npc.levelRow.row -eq $station.Instance -and
        $npc.levelRow.territory -eq $station.Zone -and (Test-MistPoint $npc.position $station.Position) -and
        $handler.kind -ceq 'Quest' -and $handler.questId -eq $q -and $handler.role -ceq $station.Role -and
        $handler.level -eq 5) "scene, position, quest handler and role $($station.Actor)"
    if ($station.Role -eq 'involved') {
        Confirm-MistEvidence ($npc.spawn.policy -ceq 'quest-gated' -and $npc.spawn.questIds -contains $q) "gated $($station.Actor)"
    } else { Confirm-MistEvidence ($npc.spawn.policy -ceq 'standing') 'standing issuer' }
}
$zoneLines = (Read-MistTable "$client/travel/zone-lines.json").zoneLines
$inbound = Get-MistRow $zoneLines 'exitInstanceId' 4387469
$outbound = Get-MistRow $zoneLines 'exitInstanceId' 4323017
Confirm-MistEvidence ($inbound.territory -eq 135 -and $inbound.destTerritory -eq 339 -and $inbound.bg -ceq 's1f2' -and
    $outbound.territory -eq 339 -and $outbound.destTerritory -eq 135 -and $outbound.bg -ceq 's1h1' -and
    $inbound.paired -and $outbound.paired -and $inbound.destInstanceId -eq 4323020 -and
    $outbound.destInstanceId -eq 4374794 -and $inbound.returnInstanceId -eq $outbound.destInstanceId -and
    $outbound.returnInstanceId -eq $inbound.destInstanceId -and $scene.defines.TERRITORYTYPE0.value -eq 339) 'paired walk to 339 and back to 135'
Confirm-MistEvidence ($outbound.territoryCandidates -contains 136 -and $outbound.territoryCandidates -contains 339 -and
    $outbound.territory -ne 136) 'shared source 136 is not the active housing territory'

$captain = Get-MistRow $tables[129].npcs 'instanceId' 2470161
$warp = Get-MistRow $captain.handlers 'handlerId' 131160
$route = Get-MistRow (Read-MistTable "$client/travel/warps.json").warps 'warpRow' 131160
$sheet = Get-MistRow (Read-MistTable 'data/territories/travel-index.json').warps 'warpRow' 131160
$holder = Get-MistRow $route.holders 'sourceId' 1000868
Confirm-MistEvidence ($captain.enpcBaseId -eq 1000868 -and $captain.levelRow.territory -eq 129 -and
    $warp.kind -ceq 'Warp' -and $warp.condition.row -eq 25 -and $warp.destTerritory -eq 339 -and
    $warp.destPopRange -eq 4664433 -and $route.popRange -eq 4664433 -and $route.destTerritory -eq 339 -and
    $route.warpCondition -eq 25 -and $sheet.warpCondition -eq 25 -and $sheet.destTerritoryId -eq 339 -and
    $sheet.destPopRangeId -eq 4664433 -and $holder.territory -eq 129 -and $sheet.sourceId -eq 1000868 -and
    $sheet.territoryId -eq 129 -and $holder.placements.instanceId -contains 2470161 -and
    $sheet.placements.instanceId -contains 2470161) 'ferry 129 to 339 via warp 131160 condition 25'
foreach ($row in $sheet, $holder, $warp.condition) {
    Confirm-MistEvidence ($row.gil -eq 0 -and $row.requiredQuests.Count -eq 1 -and $row.requiredQuests[0] -eq $q) 'free ferry, only required quest is 66750'
}

Confirm-MistEvidence (($scene.scenes.scene -join ',') -ceq '0,1,2,3,4,5,6,7') 'scene set and order in static data'
$sc = $scene.scenes
$offer = Get-MistRow $sc[0].steps 'id' 1
Confirm-MistEvidence ($offer.method -ceq 'QuestOffer' -and $sc[1].steps.method -contains 'QuestAccepted' -and
    @($sc[0].steps | Where-Object { $_.condition -ceq 'ret#1' -and $_.args[0] -eq 1 }).Count -eq 1 -and
    @($sc[0].steps | Where-Object { $_.condition -ceq 'not (ret#1)' -and $_.args[0] -eq 0 }).Count -eq 1) 'offer result and acceptance are distinct'
foreach ($k in 1,2,4,5,6,7) {
    $speaker = @{1='AHCTKOEN';2='ROEGANLONA';4='ROEGANLONA';5='SHGUIDE';6='AHCTKOEN';7='SHGUIDE'}[$k]
    $talks = @($sc[$k].steps | Where-Object { $_.method -ceq 'Talk' })
    Confirm-MistEvidence ($talks.Count -gt 0 -and @($talks | Where-Object { $_.speakerKey -cne $speaker }).Count -eq 0) "speaker keys in scene $k"
}
$s2 = @($sc[2].steps | Where-Object { $_.method -ceq 'SystemTalk' })
$s4 = @($sc[4].steps | Where-Object { $_.method -ceq 'SystemTalk' })
Confirm-MistEvidence ($s2.Count -eq 1 -and $s4.Count -eq 1 -and $s2[0].textKey -ceq $s4[0].textKey) '2 and 4 share a system prompt'
Confirm-MistEvidence (($sc[3].steps.method -join ',') -ceq 'BeginCutScene,PlayCutScene,EndCutScene,return' -and
    $sc[3].steps[1].cutsceneIds[0] -eq 414 -and $scene.defines.CUT_SCENE_01.value -eq 414) 'scene 3 references cutscene 414'
$rewardStep = Get-MistRow $sc[6].steps 'id' 8
Confirm-MistEvidence ($rewardStep.method -ceq 'QuestReward' -and $scene.defines.LOG_HOUSINGAREA_WARP_UNLOCK.value -eq 3706 -and
    $scene.defines.UNLOCK_IMAGE_HOUSING_LIMSA.value -eq 159) 'reward, unlock log and image'
foreach ($method in 'QuestCompleted','ScreenImage','LogMessage') {
    $one = @($sc[6].steps | Where-Object { $_.method -ceq $method })
    Confirm-MistEvidence ($one.Count -eq 1 -and $one[0].condition -ceq 'ret#8' -and $one[0].i -gt $rewardStep.i) "successful reward precedes $method"
}
Confirm-MistEvidence ($sc[6].steps[11].args[0].define -ceq 'UNLOCK_IMAGE_HOUSING_LIMSA' -and
    $sc[6].steps[12].args[0].define -ceq 'LOG_HOUSINGAREA_WARP_UNLOCK') 'quest completion notification bindings'
$events = @(
    @{ S='SEQ_2'; T='BASE_ID_TERRITORY_TYPE'; Announce=$true }
    @{ S='SEQ_2'; T='ACTOR1'; Announce=$false }
    @{ S='SEQ_FINISH'; T='ACTOR0'; Announce=$true }
    @{ S='SEQ_FINISH'; T='ACTOR2'; Announce=$false }
)
foreach ($i in 0..3) {
    $accept = $scene.hooks.IsAcceptEvent.steps[$i]
    $announce = $scene.hooks.IsAnnounce.steps[$i]
    $event = $events[$i]
    Confirm-MistEvidence ($accept.condition -ceq $announce.condition -and $accept.condition.Contains("== $($event.S) and ") -and
        $accept.condition.EndsWith("p3 == $($event.T)") -and $accept.args[0] -is [bool] -and $accept.args[0] -and
        $announce.args[0] -is [bool] -and $announce.args[0] -eq $event.Announce) "$($event.S) $($event.T) event versus announcement"
    $todo = $scene.hooks.GetTodoArgs.steps[$i+1]
    Confirm-MistEvidence ($todo.condition.EndsWith("p2 == $i") -and $todo.args[0].expr -ceq 'p1:GetQuestUI8AL(p0:GetQuestId())') "todo $i reads UI8AL only"
}
$landing = 'NOT_CHECKED'
if ($LandingRun) {
    $result = Read-MistTable "work/e27/suite/results/mist-landing-$LandingRun/result.json"
    $walk = @($result.checks | Where-Object { $_.Contains('exitId') -and $_.exitId -in 4387469,4323017 })
    Confirm-MistEvidence (($walk.exitId -join ',') -ceq '4387469,4387469,4323017,4387469,4323017' -and
        $walk[0].enabled -eq $false -and $walk[0].zones -eq 0 -and $walk[0].actual -eq 135) 'closed control and two ordered loops'
    foreach ($step in $walk[1..4]) {
        $pair = if ($step.exitId -eq 4387469) { $inbound } else { $outbound }
        Confirm-MistEvidence ($step.enabled -and $step.from -eq $pair.territory -and $step.zones -eq 1 -and
            $step.actual -eq $pair.destTerritory -and $step.pop -eq $pair.destInstanceId -and $step.steps -gt 0 -and
            (Test-MistPoint $step.landed $pair.destPosition)) "observed host walk $($step.exitId)"
    }
    $landing = 'OFFLINE_WALK_ONLY'
}

# Integration plan for a future human-reviewed trial. No server registration or authority to grant a quest.
$report = [ordered]@{
    schema='mist-unlock-evidence/1'
    questId=$q
    validation='STATIC_MATCH'
    assertions=$checks.Count
    registration='CLOSED_STEPS_NOT_TYPED'
    landing=$landing
    landingRun=$LandingRun
    client='OPEN'
    prerequisite=@{ minLevel=5; classJobCategory=1; previous=@() }
    actors=$stations
    proposedObservations=@(
        @{ action='offer'; actor='ACTOR0'; scene=0; positiveResultOnly=$true }
        @{ action='accept'; actor='ACTOR0'; scene=1 }
        @{ action='talk'; actor='ACTOR1'; scene=2 }
        @{ action='walk'; from=135; exit=4387469; to=339; pop=4323020 }
        @{ action='territory-event'; zone=339; scene=3; cutscene=414 }
        @{ action='talk'; actor='ACTOR2'; scene=5 }
        @{ action='walk'; from=339; exit=4323017; to=135; pop=4374794 }
        @{ action='complete'; actor='ACTOR0'; scene=6; positiveResultOnly=$true }
        @{ action='verify-ferry'; from=129; npc=1000868; instance=2470161; warp=131160; to=339; pop=4664433 }
    )
    repeatCandidates=@(4,7)
    eventFlags=$events
    open=@('exact sequence transitions','UI8AL writes','arrival callback and cutscene return','client result and repeat observations')
}
if ($AsJson) { $report | ConvertTo-Json -Depth 8 }
else { $report | Select-Object -Property @{n='Quest';e={$_['questId']}},@{n='Checks';e={$_['assertions']}},@{n='Registration';e={$_['registration']}},@{n='Landing';e={$_['landing']}},@{n='Client';e={$_['client']}} }
