using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    private HeavenswardJobs? projectedJobs;

    private bool TryPlayerAbility(int actionId, [System.Diagnostics.CodeAnalysis.NotNullWhen(true)] out string? ability)
    {
        if (projectedJobs == null) return abilityByAction.TryGetValue(actionId, out ability);
        ability = projectedJobs.PlayerAction(Career().SelectedJobId, actionId, abilityByAction);
        return ability != null;
    }

    private HeavenswardJobs? PrepareHeavenswardJobs(string project)
    {
        if (!HeavenswardJobs.Requested) return null;
        if (!a.LevelHp || OriginalStats() is not { } stats)
            throw new InvalidDataException("OF_HW_JOBS requires level HP and player stats.");
        var profile = new HeavenswardJobs(catalog, optionalSkillCatalog, stats.AttachHeavenswardStats(project));
        catalog = profile.Catalog;
        projectedJobs = profile;
        return profile;
    }

    private bool CanChangeHeavenswardWeapon() =>
        RoomWarpNow() is { InCombat: false, InDuty: false, DeathReturning: false, Mounted: false, ZonePending: false } &&
        qbInstance?.Current == null && !fields.InQuestBattle(CharacterId);

    private InventoryOutcome? ChangeHeavenswardWeapon(InventoryRequest request)
    {
        var preview = runs.PreviewHeavenswardWeapon(Op("hw-weapon-preview"), request, CanChangeHeavenswardWeapon());
        if (preview is null || !preview.Result.Accepted) return preview;
        var present = fields.Present(CharacterId);
        if (present) fields.Leave(CharacterId, "class-change", tick);
        InventoryOutcome outcome;
        try { outcome = runs.ChangeHeavenswardWeapon(Op("hw-weapon"), request, CanChangeHeavenswardWeapon()); }
        finally
        {
            if (present) { fields.Resume(runs.GetCharacter(Owner, CharacterId), tick); ApplyCompanions(); }
        }
        if (outcome.Result.Accepted)
        {
            Emit(new { type = "class-change", jobId = outcome.Job, level = outcome.Level });
            EmitEntered("zone");
        }
        return outcome;
    }
}
