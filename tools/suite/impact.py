"""Bounded offline selection for run.py impacted. No changed path is a command."""
import re

# Start from the previously exercised 46-suite offline batch, plus reviewed lanes.
# Discovery in run.suites() includes arbitrary test_*.py files and port tests. Do
# not auto-enrol a discovered script or trust a glob in map.json to admit one.
REVIEWED = frozenset("""
Combat RoleActions JobEngine JobQuests JobProgression Artisans services Server
Items Quests Travel Duty Store IntroTour QuestTrial QuestRange StationTrial TradeMulti QuestVars
RoomWarp selftest suite-selection registration-audit arr-status ArrDutyHp ArrDutyOpeners
duty-hp-evidence arr-offers arr-entry AdaptMail AdaptMarket AdaptMarket.Glue
Crafting ManualCraft Gathering GeometrySynthetic check_duty_data check_travel_data
battle-registers job-registers expansion-definitions expansion-territories
ArrSastasha ArrTamTara ArrCopperbell ArrCities ArrLimsa
""".split()) | frozenset('py:test_' + name + '.py' for name in """
content_profiles compiled_routes qb59_contest arr_profile artisan_handins artisan_routes duty_contracts duty_director event_flow
expansion_quests ice local_services party_refresh quest_trial sastasha_interactions
service_queries snow unlock_routes world_e19 expansion_fields expansion_scene_proof
expansion_catalogs expansion_placements quest_battle_result qb_instance quest_vars
station_flow scene_flow travel_flow trade_multi
""".split())

# A generic project prefix is not evidence of the changed code's consumers.
SHARED = frozenset("""
src/Reimagined.Combat/ src/Reimagined.Geometry/ src/Reimagined.Domain/
src/Reimagined.OriginalFront/ src/Reimagined.Runs/ src/Reimagined.Server/
src/Reimagined.OriginalFront/Program.cs src/Reimagined.OriginalFront/QuestHost.cs
src/Reimagined.Runs/RunService.Quests.cs src/Reimagined.Runs/ClientQuests.cs
src/Reimagined.Runs/JobData.cs
""".split())


def relative_path(value):
    path = value.replace('\\', '/').removeprefix('./')
    if (not path.strip() or re.search(r'[:*?"<>|\x00-\x1f]', path)
            or any(p in ('', '.', '..') for p in path.split('/'))):
        raise ValueError('expected a repository-relative file path: ' + repr(value))
    return path


def plan(mapped, every, port_group):
    allowed = {s.name for s in every if s.name in REVIEWED and s.tier == 'fast'
               and not s.skip and s.group != port_group}
    if len({s.name for s in every}) != len(every):
        raise ValueError('duplicate suite name')
    if allowed != REVIEWED:
        raise ValueError('missing or unsafe offline tests: ' + ', '.join(sorted(REVIEWED - allowed)))
    reasons, fallback, excluded, skipped = {}, {}, set(), []
    for path, prefix, picked in mapped:
        if path.lower().endswith('.md'):
            skipped.append(path)
            continue
        target = picked & allowed
        excluded.update(picked - allowed)
        if prefix in SHARED or path.endswith(('.csproj', '.props', '.targets', '.sln')):
            fallback[path] = 'shared code or build'
        elif prefix is None:
            fallback[path] = 'unmapped'
        elif not target:
            if not picked and path.lower().endswith(('.txt', '.rst', '.png', '.jpg')):
                skipped.append(path)
                continue
            fallback[path] = 'no reviewed coverage'
        elif target == allowed:
            fallback[path] = 'full map rule'
        if path in fallback:
            target = allowed
        for name in sorted(target):
            reasons.setdefault(name, path)
    selected = [s for s in every if s.name in reasons]
    return selected, reasons, dict(fallback=fallback, excluded=sorted(excluded), skipped=skipped)
