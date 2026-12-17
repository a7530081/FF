# This test compiles one private copy of the settlement source. Never edits a shipping source.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$folder = 'optional-qualification-' + [Guid]::NewGuid().ToString('N')
$out = Join-Path $repo "work/e27/suite/results/$folder"
$dotnet = Join-Path $repo 'work/engine_route/dotnet/dotnet.exe'
$nuget = Join-Path $repo 'work/engine_route/nuget'
$project = Join-Path $PSScriptRoot 'OptionalQualificationChecks.csproj'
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
$hook = Join-Path $out 'Boundary.cs'
$source = [IO.File]::ReadAllText((Join-Path $repo 'src/Reimagined.Runs/RunService.Quests.cs'))
function Set-QualificationHook([string]$anchor,[string]$replacement) {
    if ($script:source.IndexOf($anchor,[StringComparison]::Ordinal) -lt 0 -or
        $script:source.IndexOf($anchor,[StringComparison]::Ordinal) -ne $script:source.LastIndexOf($anchor,[StringComparison]::Ordinal)) {
        throw "Review settlement anchor: $anchor"
    }
    $script:source = $script:source.Replace($anchor,$replacement)
}
Set-QualificationHook '        var promotion = OriginalSoulCrystals ? SoulPromotion(questId) : null;' @"
        var qualification = PrepareOptionalQualification(operation,career,q,npc,choice,ReviewedForTest);
        var promotion = OriginalSoulCrystals ? SoulPromotion(questId) : null;
"@
Set-QualificationHook '        if (OriginalSoulCrystals && IsOriginalJobQuest(q))' '        if (qualification == null && OriginalSoulCrystals && IsOriginalJobQuest(q))'
Set-QualificationHook '        if (!paid) EarnQuestAchievements(career, questId);' @"
        if (qualification is not null)
        {
            FaultForTest?.Invoke(career,granted,changed);
            CommitOptionalQualification(qualification,career,exp,granted,changed);
            if (AbortForTest) throw Error("synthetic-rollback");
        }
        if (!paid) EarnQuestAchievements(career, questId);
"@
[IO.File]::WriteAllText($hook, $source, [Text.UTF8Encoding]::new($false))
try {
    foreach ($key in $settings.Keys) {
        $prior[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $settings[$key])
    }
    Write-Output "work/e27/suite/results/$folder"
    & $dotnet build $project --artifacts-path $out --configuration Release --source $nuget --disable-build-servers "-p:BoundaryHook=$hook" -p:NuGetAudit=false -p:UseSharedCompilation=false -m:1 --verbosity quiet
    if ($LASTEXITCODE) { throw "Offline build failed ($LASTEXITCODE)." }
    & $dotnet (Join-Path $out 'bin/OptionalQualificationChecks/release/OptionalQualificationChecks.dll') $repo $folder
    if ($LASTEXITCODE) { throw "Qualification tests failed ($LASTEXITCODE)." }
}
finally {
    foreach ($key in $prior.Keys) {
        [Environment]::SetEnvironmentVariable($key, $prior[$key])
    }
}
