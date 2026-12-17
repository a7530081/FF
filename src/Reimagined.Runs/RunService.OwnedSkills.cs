using System.Text.Json;

namespace Reimagined.Runs;

public sealed partial class RunService
{
    private static bool ReplacesOriginal(AbilityDefinition skill) =>
        skill.Category == AbilityCategory.Evolution &&
        !(skill.Gameplay.ValueKind == JsonValueKind.Object &&
          skill.Gameplay.TryGetProperty("originalKeepsReplaced", out var keep) && keep.ValueKind == JsonValueKind.True);

    // Action.UnlockLink belongs to the action initially taught. A level-only upgrade of that action must not
    // skip the original quest. A separate quest, an independent action or an ambiguous replacement ends the walk.
    private bool OriginalUpgradeUnlocked(RunState run, AbilityDefinition skill)
    {
        if (skill.RequiredQuestId > 0 || !ReplacesOriginal(skill)) return true; // direct gates checked by PermanentlyEligible
        var job = catalog.Job(run.JobId);
        var remaining = catalog.Abilities.Count; // Validate rejects cycles. Bound the walk even if a loaded catalog is mutated.
        while (ReplacesOriginal(skill) && skill.Replaces.Count == 1)
        {
            if (--remaining < 0) throw new InvalidDataException("Original skill replacement cycle at " + skill.Id);
            var previous = catalog.Ability(skill.Replaces[0]);
            if (previous.SourceActionIds.Count == 0 || previous.MinPermanentLevel > skill.MinPermanentLevel ||
                previous.Category is not (AbilityCategory.Active or AbilityCategory.Evolution) || !job.CanUseClassSkill(previous) ||
                !(job.AllowedSkillIds.Contains(previous.Id) || job.CoreAbilityIds.Contains(previous.Id))) break;
            var quest = previous.RequiredQuestId;
            if (quest > 0)
            {
                if (run.AbilityQuestsAtEntry.Contains(quest)) return true;
                // Ignore stale or missing links. Only an actual quest row in the current sheet imposes a new gate.
                var source = previous.SourceActionIds[0];
                return !catalog.Kits.Values.Any(k => k.Generated != null && k.Generated.Actions.TryGetValue(source, out var action) &&
                    action.UnlockLink == quest && action.UnlockQuestStatus == "ok");
            }
            skill = previous;
        }
        return true;
    }
}
