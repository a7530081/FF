# Private copies of the Runs hooks and qualification fixture. No shipping edits.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$folder = 'job-entry-' + [Guid]::NewGuid().ToString('N')
$out = Join-Path $repo "work/e27/suite/results/$folder"
$dotnet = Join-Path $repo 'work/engine_route/dotnet/dotnet.exe'
$nuget = Join-Path $repo 'work/engine_route/nuget'
$project = Join-Path $PSScriptRoot 'JobEntryChecks.csproj'
if (!(Test-Path -LiteralPath $dotnet -PathType Leaf) -or !(Test-Path -LiteralPath $nuget -PathType Container)) {
    throw 'Missing project SDK or package source.'
}
if (Test-Path -LiteralPath $out) { throw 'Refusing an existing directory.' }
$settings = @{
    DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    DOTNET_CLI_HOME = Join-Path $out 'cli'
    DOTNET_NOLOGO = '1'
    DOTNET_CLI_UI_LANGUAGE = 'en-US'
    DOTNET_GENERATE_ASPNET_CERTIFICATE = 'false'
    DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = 'false'
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
    DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE = 'true'
    NUGET_PACKAGES = Join-Path $out 'nuget'
    NUGET_HTTP_CACHE_PATH = Join-Path $out 'http'
    TEMP = Join-Path $out 'temp'
    TMP = Join-Path $out 'temp'
}
$prior = @{}
[void][IO.Directory]::CreateDirectory($settings.TEMP)
$hook = Join-Path $out 'boundaries'
[void][IO.Directory]::CreateDirectory($hook)
function Write-EntryCopy([string]$name) {
    [IO.File]::WriteAllText((Join-Path $hook $name),$script:source,[Text.UTF8Encoding]::new($false))
}
$source = [IO.File]::ReadAllText((Join-Path $repo 'src/Reimagined.Runs/RunService.Quests.cs'))
function Set-EntryHook([string]$anchor,[string]$replacement) {
    if ($script:source.IndexOf($anchor,[StringComparison]::Ordinal) -lt 0 -or
        $script:source.IndexOf($anchor,[StringComparison]::Ordinal) -ne $script:source.LastIndexOf($anchor,[StringComparison]::Ordinal)) {
        throw "Review entry anchor: $anchor"
    }
    $script:source = $script:source.Replace($anchor,$replacement)
}
Set-EntryHook '        var promotion = OriginalSoulCrystals ? SoulPromotion(questId) : null;' @"
        var qualification = PrepareOptionalQualification(operation,career,q,npc,choice,EntryReviewed);
        var promotion = OriginalSoulCrystals ? SoulPromotion(questId) : null;
"@
Set-EntryHook '        if (OriginalSoulCrystals && IsOriginalJobQuest(q))' '        if (qualification == null && OriginalSoulCrystals && IsOriginalJobQuest(q))'
Set-EntryHook '        if (!paid) EarnQuestAchievements(career, questId);' @"
        if (qualification is not null)
        {
            FaultForTest?.Invoke(career,granted,changed);
            CommitOptionalQualification(qualification,career,exp,granted,changed);
            RecordOptionalEntry(operation,qualification);
            if (AbortForTest) throw Error("synthetic-rollback");
        }
        if (!paid) EarnQuestAchievements(career, questId);
"@
Write-EntryCopy 'RunService.Quests.cs'
$source = [IO.File]::ReadAllText((Join-Path $repo 'src/Reimagined.Runs/RunService.cs'))
Set-EntryHook 'if (job.IsArtisan) throw Error("artisan-enrollment-required");' @"
if (EntryJob(job.Id)) throw Error("hw-entry-mainhand-only");
            if (job.IsArtisan) throw Error("artisan-enrollment-required");
"@
Set-EntryHook 'if (string.IsNullOrWhiteSpace(fieldId)) throw Error("invalid-field");' @"
GuardEntryField(career,levelCap);
            if (string.IsNullOrWhiteSpace(fieldId)) throw Error("invalid-field");
"@
Set-EntryHook 'var permanentLevel = Level(career, job.Id);' @"
if (EntryJob(job.Id)) throw Error("hw-entry-field-only");
            var permanentLevel = Level(career, job.Id);
"@
Set-EntryHook '.Where(id => IsCompanion(career) || AbilityQuestDone(career, id) || InterimSatisfied(id)).ToHashSet();' @"
.Where(id => EntryJob(career.SelectedJobId) ? EntryPaid(career,id)
            : IsCompanion(career) || AbilityQuestDone(career, id) || InterimSatisfied(id)).ToHashSet();
"@
# Distinguish two otherwise identical calls at different sync caps.
Set-EntryHook 'kind = "enter-field-run", operation.CharacterId, fieldId, buildId, seed }' 'kind = "enter-field-run", operation.CharacterId, fieldId, buildId, seed, levelCap }'
Write-EntryCopy 'RunService.cs'
$source = [IO.File]::ReadAllText((Join-Path $repo 'src/Reimagined.Runs/QuestRewards.cs'))
Set-EntryHook 'private void SelectJobEquipment(Career career,string current)' 'private void SelectJobEquipment(Career career,string current,bool verifiedEntry=false)'
Set-EntryHook 'if (career.Equipment.TryGetValue("weapon",out var previous)' @"
if (!verifiedEntry && (EntryJob(career.SelectedJobId) || EntryJob(current))) throw Error("hw-entry-mainhand-only");
        if (career.Equipment.TryGetValue("weapon",out var previous)
"@
Write-EntryCopy 'QuestRewards.cs'
$source = [IO.File]::ReadAllText((Join-Path $repo 'src/Reimagined.Runs/RunService.JobQuestProgression.cs'))
Set-EntryHook 'private bool OriginalOwnsJobQuest(JobQuestDefinition quest) =>' @"
private bool OriginalOwnsJobQuest(JobQuestDefinition quest) =>
        EntryJob(quest.TargetJobId) || EntryJob(quest.BaseJobId) ||
"@
Write-EntryCopy 'RunService.JobQuestProgression.cs'
$source = [IO.File]::ReadAllText((Join-Path $repo 'src/Reimagined.Runs/RunService.Items.cs'))
Set-EntryHook 'if (OriginalSoulCrystals && TouchesSoul(request)) return SoulChange(career, inv, rules, request, notes);' @"
if (EntryJob(career.SelectedJobId) && (TouchesMainHand(request) || TouchesSoul(request)))
                return Outcome(career,inv,rules,rules.Refuse(inv,"hw-entry-mainhand-only",
                    (request.SrcContainer,request.SrcSlot),(request.DstContainer,request.DstSlot)), notes);
            if (OriginalSoulCrystals && TouchesSoul(request)) return SoulChange(career, inv, rules, request, notes);
"@
Set-EntryHook 'if (blocked || !OriginalSoulCrystals || !TouchesSoul(request))' 'if (EntryJob(c.SelectedJobId) || blocked || !OriginalSoulCrystals || !TouchesSoul(request))'
Write-EntryCopy 'RunService.Items.cs'
# Reuse the already reviewed data reader and fixture. Its own Main is never selected.
$source = [IO.File]::ReadAllText((Join-Path $PSScriptRoot '../optional-qualification/Checks.cs'))
Set-EntryHook 'private sealed record Plan(' 'internal sealed record Plan('
Set-EntryHook 'private static QuestDef Source(' 'internal static QuestDef Source('
Write-EntryCopy 'QualificationFixture.cs'
try {
    foreach ($key in $settings.Keys) {
        $prior[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $settings[$key])
    }
    Write-Output "work/e27/suite/results/$folder"
    & $dotnet build $project --artifacts-path $out --configuration Release --source $nuget --disable-build-servers "-p:BoundaryHook=$hook" -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 --verbosity quiet
    if ($LASTEXITCODE) { throw "Offline build failed ($LASTEXITCODE)." }
    & $dotnet (Join-Path $out 'bin/JobEntryChecks/release/JobEntryChecks.dll') $repo $folder
    if ($LASTEXITCODE) { throw "Job entry checks failed ($LASTEXITCODE)." }
}
finally {
    foreach ($key in $prior.Keys) {
        [Environment]::SetEnvironmentVariable($key, $prior[$key])
    }
}
