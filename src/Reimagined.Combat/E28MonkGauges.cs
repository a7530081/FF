using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E27 lane kit-MNK: the 武僧 gauge rules the generic engine and rotation-PGL 02 (PugilistGauges.cs) do not cover, read from the
/// <c>e28Monk</c> block of the job kit (data/jobs/e28-kits/MNK/kit.json, loaded by Reimagined.Runs.E28KitMnk when OF_E28_KITS names MNK).
/// No ability id appears here; an actor whose kit has no e28Monk block is unchanged (every method returns at once).
/// Rules (TC 7.3 tooltip text quoted in work/e27/lanes/kit-MNK/STATUS.md):
/// <list type="bullet">
/// <item>震腳 / 無相身形: a form weaponskill ignores its form requirement (Action 69「可以無視身形要求發動戰技」, 4262「…同時觸發追加效果」).
/// 無相身形 also triggers the form's additional effects (formlessGains, opo crit) and is spent by the next form weaponskill (INFERRED).</item>
/// <item>脈輪: from Lv60 (Trait 433, quest 67567) each form weaponskill under 震腳 adds one Beast Chakra of the pairing in Action 69; 震腳 needs
/// none held. Masterful Blitz outcomes need 3: one kind / two kinds / three kinds / both 太陰鬥氣 and 太陽鬥氣 (Action 25764), then clear them and
/// set the Nadi (3545 太陰, 25882 太陽, 25765 太陰 then 太陽, 3543 consumes both).</item>
/// <item>鬥氣: 「魔猿身形」中「攻擊必定暴擊」plus Trait 160/245 (戰技暴擊時 80% / 100%) = one 鬥氣 per opo-form crit weaponskill (other crits are not
/// modelled: no crit model). Gains cap at 5 (36940「最多可以累積5階」) and at 10 while 義結金蘭：鬥氣 is up (7396); that status gives its MNK one 鬥氣
/// per weaponskill/spell hit of its bearer at 20% (self 100% from Lv88, Trait 432). 六合星導腳 adds 80 per 鬥氣 and clears them (16476).</item>
/// <item>Trait statuses: 紅蓮極意 at Lv100 adds 乾坤鬥氣彈預備 (Trait 579), 疾風極意 at Lv96 adds 絕空拳預備 (Trait 578).</item>
/// <item>gcdUtilities (演武 4262): a non-attack GCD; refused while the global recast runs, starts it when used.</item>
/// </list>
/// Hooks (one line each, see work/e27/lanes/kit-MNK/HOOKS.md): Kit.cs GaugeRestriction (restriction + form bypass), Casting.cs potency,
/// ActorStatusEffects.cs AfterAttackResolved, Kit.cs FinishUtility.
/// </summary>
public sealed partial class CombatWorld
{
    private readonly Dictionary<string, JsonElement?> e28MonkRules = new(StringComparer.Ordinal);
    /// <summary>State before the attack changed it (captured by the potency hook, read by the after-attack hook).</summary>
    private readonly Dictionary<string, (string? Form, bool Formless, bool PerfectBalance)> e28MonkBefore = new(StringComparer.Ordinal);

    private JsonElement? E28Monk(ActorState actor) => E28RulesFor(actor.JobId);

    private JsonElement? E28RulesFor(string jobId)
    {
        if (e28MonkRules.TryGetValue(jobId, out var cached)) return cached;
        JsonElement? rules = catalog.Kits.TryGetValue(jobId, out var kit) && kit.AdditionalData is { } extra &&
            extra.TryGetValue("e28Monk", out var block) && block.ValueKind == JsonValueKind.Object ? block : null;
        e28MonkRules[jobId] = rules;
        return rules;
    }

    private static string? E28Text(JsonElement map, string key) =>
        map.ValueKind == JsonValueKind.Object && map.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;
    // Older overlays omitted the quest field and were level-only. An invalid explicit gate must never grant the trait.
    private static bool E28TraitUnlocked(ActorState actor, JsonElement rule) =>
        !rule.TryGetProperty("requiredQuestId", out var gate) ||
        (gate.ValueKind == JsonValueKind.Number && gate.TryGetInt32(out var quest) &&
            (quest == 0 || (quest > 0 && actor.GateQuests.Contains(quest))));

    private static bool E28Has(JsonElement rules, string block, string abilityId) =>
        rules.TryGetProperty(block, out var map) && (map.ValueKind == JsonValueKind.Object ? map.TryGetProperty(abilityId, out _) :
            map.ValueKind == JsonValueKind.Array && map.EnumerateArray().Any(x => x.ValueKind == JsonValueKind.String && x.GetString() == abilityId));
    private static double E28AtLevel(JsonElement table, int level, double fallback)
    {
        var best = fallback; var threshold = -1;
        foreach (var p in table.EnumerateObject())
            if (int.TryParse(p.Name, out var l) && l <= level && l > threshold && p.Value.ValueKind == JsonValueKind.Number) { threshold = l; best = p.Value.GetDouble(); }
        return best;
    }

    private string? E28FormOf(JsonElement rules, AbilityDefinition ability) =>
        rules.TryGetProperty("formOf", out var map) ? E28Text(map, ability.Id) : null;

    private string? E28CurrentForm(ActorState actor, JsonElement rules)
    {
        if (!rules.TryGetProperty("formStatus", out var forms)) return null;
        foreach (var p in forms.EnumerateObject())
            if (p.Value.ValueKind == JsonValueKind.String && ActiveStatus(actor, p.Value.GetString()!) is not null) return p.Name;
        return null;
    }

    private bool E28Status(ActorState actor, JsonElement rules, string key) =>
        E28Text(rules, key) is { } name && ActiveStatus(actor, name) is not null;

    private int E28BeastTotal(ActorState actor, JsonElement rules) =>
        rules.TryGetProperty("perfectBalance", out var pb) && E28Text(pb, "total") is { } total ? actor.Gauge(total) : 0;

    /// <summary>Hook (Kit.cs GaugeRestriction, the requiresStatus line): 震腳 / 無相身形 lift the form requirement of a form weaponskill.</summary>
    private bool E28MonkFormFree(ActorState actor, AbilityDefinition ability)
    {
        if (E28Monk(actor) is not { } rules || E28FormOf(rules, ability) is null || !rules.TryGetProperty("formFreeStatuses", out var list)) return false;
        return list.EnumerateArray().Any(s => s.ValueKind == JsonValueKind.String && ActiveStatus(actor, s.GetString()!) is not null);
    }

    /// <summary>Hook (Kit.cs GaugeRestriction, first line): Beast Chakra / Nadi requirements, 震腳 with Beast Chakra held, busy GCD utilities.</summary>
    private string? E28MonkRestriction(ActorState actor, AbilityDefinition ability)
    {
        if (E28Monk(actor) is not { } rules) return null;
        if (E28Has(rules, "gcdUtilities", ability.Id) && (actor.Cast is not null || actor.NextCastAt > Tick)) return "actor-busy";
        if (rules.TryGetProperty("perfectBalance", out var pb) && E28Text(pb, "requiresNoBeastChakraAbility") == ability.Id &&
            actor.PermanentLevel >= Prop(pb, "fromLevel", 60) && E28BeastTotal(actor, rules) > 0) return "beast-chakra-held";
        if (rules.TryGetProperty("blitz", out var blitz) && blitz.TryGetProperty(ability.Id, out var rule))
        {
            if (E28BeastTotal(actor, rules) < 3) return "insufficient-beastChakra";
            var nadi = rules.GetProperty("nadi");
            var both = actor.Gauge(E28Text(nadi, "lunar")!) > 0 && actor.Gauge(E28Text(nadi, "solar")!) > 0;
            if (rule.TryGetProperty("bothNadi", out var b) && b.ValueKind == JsonValueKind.True) return both ? null : "requires-both-nadi";
            if (both) return "blitz-is-tornado";
            var kinds = pb.GetProperty("byForm").EnumerateObject().Count(p => actor.Gauge(p.Value.GetString()!) > 0);
            return kinds == (int)Prop(rule, "distinct") ? null : "beast-chakra-kinds";
        }
        return null;
    }

    /// <summary>Hook (Casting.cs, after the positional / gauge bonus lines): opo-form potency, 鬥氣 per stack; records the state before the hit.</summary>
    private double E28MonkPotency(ActorState actor, AbilityDefinition ability, EnemyState? enemy, double potency)
    {
        if (E28Monk(actor) is not { } rules) return potency;
        var form = E28CurrentForm(actor, rules);
        var formless = E28Status(actor, rules, "formlessStatus");
        var perfect = rules.TryGetProperty("perfectBalance", out var pb) && E28Text(pb, "status") is { } pbName && ActiveStatus(actor, pbName) is not null;
        e28MonkBefore[actor.Id] = (form, formless, perfect);
        if (rules.TryGetProperty("opoFormPotency", out var opo) && opo.TryGetProperty(ability.Id, out var opoPotency) && (form == "opo" || formless))
            potency = Math.Max(potency, opoPotency.GetDouble());
        if (rules.TryGetProperty("chakraPerStack", out var per) && per.TryGetProperty(ability.Id, out var each))
            potency += each.GetDouble() * actor.Gauge("chakra");
        return potency;
    }

    /// <summary>Adds 鬥氣 to a monk: capped at chakraCap, or at the 義結金蘭 cap while its status is on the monk.</summary>
    private void E28AddChakra(ActorState monk, JsonElement rules, int amount, string? abilityId)
    {
        var cap = (int)Prop(rules, "chakraCap", 5);
        if (rules.TryGetProperty("brotherhood", out var bh) && E28Text(bh, "status") is { } name && ActiveStatus(monk, name) is not null)
            cap = (int)Prop(bh, "cap", 10);
        cap = Math.Min(cap, GaugeMaximum(monk, "chakra"));
        var before = monk.Gauge("chakra");
        var after = Math.Min(cap, before + amount);
        if (after <= before) return;
        monk.SetGauge("chakra", after);
        Emit("resource-gained", monk.Id, null, abilityId, after - before, 0, null, "chakra");
    }

    private bool E28Chance(ActorState actor, double chance) => chance >= 1 || chance > 0 && Roll(actor, chance);

    /// <summary>Hook (ActorStatusEffects.cs AfterAttackResolved, first line): every gauge change a resolved MNK attack makes.</summary>
    private void E28MonkAfterAttack(ActorState actor, AbilityDefinition ability)
    {
        E28BrotherhoodHit(actor, ability);
        if (E28Monk(actor) is not { } rules) return;
        var (form, formless, perfect) = e28MonkBefore.GetValueOrDefault(actor.Id);
        e28MonkBefore.Remove(actor.Id);
        var formOf = E28FormOf(rules, ability);
        // 無相身形 triggers the form's additional effect, then is spent by the form weaponskill (INFERRED: one weaponskill).
        if (formless && formOf is not null)
        {
            if (rules.TryGetProperty("formlessGains", out var gains) && gains.TryGetProperty(ability.Id, out var gain))
                foreach (var p in gain.EnumerateObject()) if (p.Value.ValueKind == JsonValueKind.Number) AddGauge(actor, p.Name, (int)p.Value.GetDouble());
            if (E28Text(rules, "formlessStatus") is { } fname && ActiveStatus(actor, fname) is { } fs &&
                fs.AbilityId != ability.Id) actor.Statuses.Remove(fs.Id);
        }
        // 「魔猿身形」中「攻擊必定暴擊」+ Trait 160/245 (戰技暴擊時 80% / 100%)
        if (rules.TryGetProperty("opoCrit", out var crit) && E28Has(crit, "abilities", ability.Id) && (form == "opo" || formless))
        {
            var chance = E28AtLevel(crit.GetProperty("chanceByLevel"), actor.PermanentLevel, 0);
            if (chance > 0 && E28Chance(actor, chance)) E28AddChakra(actor, rules, 1, ability.Id);
        }
        // 震腳 [60-100]: one Beast Chakra per form weaponskill (Trait 433, quest 67567)
        if (perfect && formOf is not null && rules.TryGetProperty("perfectBalance", out var pb) && actor.PermanentLevel >= Prop(pb, "fromLevel", 60) &&
            E28TraitUnlocked(actor, pb) && E28Text(pb, "total") is { } total && E28BeastTotal(actor, rules) < 3 &&
            pb.GetProperty("byForm").TryGetProperty(formOf, out var kind))
        {
            AddGauge(actor, total, 1);
            AddGauge(actor, kind.GetString()!, 1);
        }
        if (rules.TryGetProperty("blitz", out var blitz) && blitz.TryGetProperty(ability.Id, out var rule))
        {
            if (rules.TryGetProperty("perfectBalance", out var pb2))
            {
                if (E28Text(pb2, "total") is { } t) actor.SetGauge(t, 0);
                foreach (var p in pb2.GetProperty("byForm").EnumerateObject()) actor.SetGauge(p.Value.GetString()!, 0);
            }
            var nadi = rules.GetProperty("nadi");
            var lunar = E28Text(nadi, "lunar")!; var solar = E28Text(nadi, "solar")!;
            switch (E28Text(rule, "nadi"))
            {
                case "lunar": AddGauge(actor, lunar, 1); break;
                case "solar": AddGauge(actor, solar, 1); break;
                case "lunarThenSolar": AddGauge(actor, actor.Gauge(lunar) > 0 ? solar : lunar, 1); break;
                case "clear": actor.SetGauge(lunar, 0); actor.SetGauge(solar, 0); break;
            }
        }
        if (rules.TryGetProperty("chakraPerStack", out var per) && per.TryGetProperty(ability.Id, out _)) actor.SetGauge("chakra", 0);
    }

    /// <summary>義結金蘭：鬥氣 on the attacker: its source MNK gains one 鬥氣 per weaponskill / spell hit (20%, the MNK itself 100% from Lv88).</summary>
    private void E28BrotherhoodHit(ActorState actor, AbilityDefinition ability)
    {
        // A teammate may trigger Brotherhood, so test for the loaded kit, not the attacker's job.
        if (E28RulesFor("MNK") is null || IsOffGlobal(ability) || !Gameplay.IsAttack(ability)) return;
        foreach (var s in actor.Statuses.Values.Where(s => s.ExpiresAt > Tick && s.Stacks > 0).ToArray())
        {
            if (!actors.TryGetValue(s.SourceId, out var monk) || monk.Health <= 0 || E28Monk(monk) is not { } rules ||
                !rules.TryGetProperty("brotherhood", out var bh) || PropText(s.Definition, "name") != E28Text(bh, "status")) continue;
            var chance = monk == actor ? E28AtLevel(bh.GetProperty("selfChanceByLevel"), monk.PermanentLevel, 0.2) : Prop(bh, "partyChance", 0.2);
            if (E28Chance(monk, chance)) E28AddChakra(monk, rules, 1, ability.Id);
        }
    }

    /// <summary>Hook (Kit.cs FinishUtility, first line): GCD utilities start the global recast; trait-level statuses of an MNK utility.</summary>
    private void E28MonkAfterUtility(ActorState actor, AbilityDefinition ability)
    {
        if (E28Monk(actor) is not { } rules) return;
        if (E28Has(rules, "gcdUtilities", ability.Id))
        {
            actor.SharedRecastStartedAt = Tick;
            actor.NextCastAt = Tick + GcdTicks(actor, ability);
        }
        if (!rules.TryGetProperty("traitStatuses", out var list)) return;
        foreach (var t in list.EnumerateArray())
        {
            if (E28Text(t, "abilityId") != ability.Id || actor.PermanentLevel < Prop(t, "level", 101)) continue;
            var definition = t.GetProperty("status");
            var id = PropText(definition, "id");
            actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = definition,
                StartedAt = Tick, ExpiresAt = Tick + (long)Math.Ceiling(Prop(definition, "seconds") * TicksPerSecond), Stacks = 1 };
            Emit("status-applied", actor.Id, actor.Id, ability.Id, (int)Prop(definition, "seconds"), SourceAction(ability), null, id);
        }
    }
}
