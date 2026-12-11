using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    /// <summary>The owned, level-reached ability that declares a resource ("resource" gameplay key); no ability ids in code.</summary>
    private AbilityDefinition? ResourceAbility(ActorState actor, string resource)
    {
        foreach (var id in actor.Abilities.Keys)
        {
            var ability = catalog.Ability(id);
            if (ability.MinPermanentLevel <= actor.PermanentLevel && Gameplay.Text(ability, "resource") == resource) return ability;
        }
        return null;
    }
    private int ElementalMaximum(ActorState actor) => ResourceAbility(actor, "elements") is { } aspects
        ? (int)Gameplay.AtLevel(aspects, "elementalMaximumByLevel", actor.PermanentLevel,
            actor.PermanentLevel >= 35 ? 3 : actor.PermanentLevel >= 20 ? 2 : 1) : 0;
    private bool EnochianEligible(ActorState actor) => ResourceAbility(actor, "enochian") is not null;
    private bool EnochianActive(ActorState actor) => EnochianEligible(actor) && (actor.AstralFire > 0 || actor.UmbralIce > 0);
    private int HeartsMaximum(ActorState actor) => ResourceAbility(actor, "umbralHearts") is { } hearts
        ? (int)Gameplay.Number(hearts, "maximum", 3) : 0;
    private int SoulMaximum(ActorState actor) => ResourceAbility(actor, "astralSoul") is { } soul
        ? (int)Gameplay.Number(soul, "maximum", 6) : 0;
    private bool ParadoxEligible(ActorState actor) => ResourceAbility(actor, "paradox") is not null;
    private int PolyglotMaximum(ActorState actor) => ResourceAbility(actor, "polyglot") is { } polyglot && EnochianEligible(actor)
        ? (int)Gameplay.AtLevel(polyglot, "maximumByLevel", actor.PermanentLevel, 0) : 0;

    /// <summary>Generic gauges from the job kit (data/jobs/curated/&lt;job&gt;.kit.json); zero until the unlock level/ability.</summary>
    private int GaugeMaximum(ActorState actor, string id)
    {
        var definition = KitResources(actor).FirstOrDefault(r => r.Id == id);
        if (definition is null) return 0;
        if (definition.RequiresAbility is { } required && !(actor.Abilities.ContainsKey(required) &&
            catalog.Ability(required).MinPermanentLevel <= actor.PermanentLevel)) return 0;
        return definition.MaximumAt(actor.PermanentLevel);
    }

    private void AddGauge(ActorState actor, string id, int amount)
    {
        var maximum = GaugeMaximum(actor, id);
        if (maximum <= 0 || amount == 0) return;
        var before = actor.Gauge(id);
        actor.SetGauge(id, Math.Clamp(before + amount, 0, maximum));
        if (amount > 0 && before + amount > maximum) Emit("resource-overcapped", actor.Id, null, id, before + amount - maximum, 0, null);
    }

    /// <summary>The snapshot "resources" view: every gauge the actor can hold, BLM's legacy fields included.</summary>
    private IReadOnlyDictionary<string, ResourceSnapshot> ResourceView(ActorState actor)
    {
        var view = new SortedDictionary<string, ResourceSnapshot>(StringComparer.Ordinal);
        void Add(string id, int value, int maximum) { if (maximum > 0 || value != 0) view[id] = new(value, maximum); }
        var elements = ElementalMaximum(actor);
        Add("astralFire", actor.AstralFire, elements);
        Add("umbralIce", actor.UmbralIce, elements);
        Add("umbralHearts", actor.UmbralHearts, HeartsMaximum(actor));
        Add("polyglot", actor.Polyglot, PolyglotMaximum(actor));
        Add("astralSoul", actor.AstralSoul, SoulMaximum(actor));
        Add("paradox", actor.Paradox ? 1 : 0, ParadoxEligible(actor) ? 1 : 0);
        Add("mana", actor.Mana, actor.MaxMana);
        foreach (var r in KitResources(actor).Where(r => !view.ContainsKey(r.Id))) Add(r.Id, actor.Gauge(r.Id), GaugeMaximum(actor, r.Id));
        return view;
    }

    /// <summary>E24: the kit gauge definitions of an actor (one place for GaugeMaximum, the snapshot view and auto-attack gains).</summary>
    private IEnumerable<ResourceDefinition> KitResources(ActorState actor)
    {
        var seen = new HashSet<string>(StringComparer.Ordinal);
        // Only the actor's own kit: the gauge traits are per ClassJob in TC (work/lane-gauge-audit/data/gauge-rules.json, e.g. 忠義
        // trait 209 is PLD-only, cj19), so a class does not inherit its job's gauges.
        if (catalog.Kits.TryGetValue(actor.JobId, out var own))
            foreach (var r in own.Resources) if (seen.Add(r.Id)) yield return r;
    }
}
