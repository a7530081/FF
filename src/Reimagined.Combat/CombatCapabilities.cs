using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>Host-side runtime filter; it does not modify audit, prerequisites or permanent unlock rules.</summary>
public static class CombatCapabilities
{
    public static bool Supports(AbilityDefinition ability) => Gameplay.Supported(ability);
    public static IReadOnlySet<string> SupportedAbilityIds(SkillCatalog catalog) =>
        catalog.Abilities.Where(Supports).Select(ability => ability.Id).ToHashSet(StringComparer.Ordinal);
}
