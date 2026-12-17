# Technical architecture and evidence policy

## 2026-12-17 · Current runtime

The normal host project owns [BatchWriter](../src/Reimagined.OriginalFront/BatchWriter.cs). Packaging builds that same project under a separate output path. The writer takes a snapshot under the queue lock, encodes outside the lock and performs one synchronous write per nonempty batch. The launcher validates the same content profile for both children before it starts them. It closes the front first and allows the rules host to flush deferred writes on EOF.

[Compiled conversations](../work/codex/integration/compiled-routes/README.md) share a pinned route manifest. Each installation verifies the local definitions and rejects incompatible routes. Only immutable ID groups are cached on the front. Every use checks the active options. The host groups placement reads by territory for the lifetime of a catalog load and registers accepted definitions as a batch. The default selection grants no additional story progress. A projected scene order or a terminal fade requires explicit scene review. The [terrain catalog](../work/codex/integration/terrain-runtime/README.md) separates public maps and registered instances. The presence of terrain alone does not authorize entry.

## V3.1 governing implementation

This section supersedes conflicting historical candidate notes below. The earlier four-job contextual combat, heat-only BLM and world simulation priorities are inactive. No level-up choice pauses another player.

`Reimagined.Runs` (.NET8) owns permanent characters, job eligibility, careers, constrained skill offers and atomic settlement. `Reimagined.Combat` consumes the acquired loadout and build strategy for fixed-step casting, movement, damage, resources and warnings. Human and AI actors share legal ability rules. `Reimagined.Server` provides loopback-first owner sessions, validated idempotent commands and snapshots. Rewards come from authoritative combat events. HTTP cannot grant arbitrary XP or boss deaths.

`Reimagined.Client` is the current Godot candidate: native character preview, career/build selection, snapshot display, movement, tactical controls, offers and settlement. Rendering compatibility is still under evaluation. This is not final renderer or visual acceptance. Client session tokens remain private local ignored state.

SceneBridge reads original LGB/SGB instance hierarchies and hashes. TERA terrain plates are separate. Native layer predicates, overrides, PCB collision, lighting, sky and shaders remain separate acceptance gates. Row-vector hierarchy transforms must be compared to the original scene. A derived collision surface cannot be described as original PCB decoding.

An XAT multi-animation exporter defect selected skeleton index rather than animation index. The corrected pipeline exports each requested clip in an isolated one-animation container. Earlier repeated-first-clip motion evidence is superseded. Preserve mature parser licenses and any local dependency patches.

Exact original server scripts are unavailable from assets alone. Reconstructed encounters and progression conditions must be labeled. Tests do not establish human quality, complete original fidelity, actual cooperative play or performance on lower target hardware.

## Boundaries

The original installation, client indices and exported archives are immutable sources. The asset catalog records archive membership, native type evidence, source DAT offsets and known original paths. On-demand cache entries are verified against archive CRC and receive SHA-256 manifests. Rendering conversion outputs are derived artifacts keyed by source hashes, tool version and configuration.

Gameplay authority belongs to one shared rules layer. Offline play runs the same authority locally that a private server runs for cooperative play. Rendering, asset formats, animation playback and network transport are adapters. Offline tactical slowdown is an authority mode, with an explicit prohibition in a multiplayer world containing other players.

## Candidate runtime components

- Asset tools use the bundled Python runtime for archive, SQLite, binary inspection and reproducible orchestration. Reuse validated open-source parsers for complex model/animation conversions.
- The gameplay core language is pending toolchain compatibility evaluation. C# is a candidate because it can share a library with .NET clients and a headless server. No final engine selection has been made.
- Each world owns stable entity IDs, authoritative ticks, bounded event queues and deterministic resource mutations. Commands contain actor, sequence and intended target. Repeated commands must not duplicate rewards or inventory changes.
- Combat action definitions reference semantic roles, conditions, costs, interrupt windows, animation/timeline IDs and effect bindings. They must not encode a universal fixed rotation or burst gauge.
- Job-specific state machines implement PLD defense opportunities, DRG air/ground actions, BLM elemental casting risk and WHM protection/cleansing. Common interactions describe frozen, wet, burning, unstable, grounded and protected states.
- AI adventurers use deterministic utility/behavior rules. Local language models and cloud APIs are optional presentation adapters. Authoritative inventory, relationships and remembered events come from saved game events.
- Near, middle, distant and unloaded simulation tiers have explicit ownership and transition reconciliation. Simulation tiers must preserve inventory, health and event outcomes without duplicating entities.
- Persistent state mutations use atomic transactions. Inventory transfer, reward grants and save checkpoints use operation IDs. Recovery tests must cover crashes before/after commit and reconnect replay.
- Transport selection follows engine validation. All transports must preserve command ordering where required and expose reconnect/session ownership. A local network harness is allowed as evidence, but cannot substitute for real multi-client adventure tests.

## Asset chain that must be demonstrated

Original path or index hash -> source DAT and offset -> verified exported bytes -> parsed model -> matching material -> texture formats -> skeleton -> animation clip -> animation timeline -> hit/event markers -> VFX/audio bindings -> client playback.

World reconstruction additionally requires LVB/LGB/SGB parsing, instance transforms, terrain/scene meshes, collision, lighting, sky and weather. A successfully loaded mesh cannot satisfy this chain alone.

## First asset selection

Use confirmed source paths and small representative asset sets. Select one humanoid with equipment, one monster and one original scene. Prefer mature tooling that already interprets the source shader/material and Havok animation formats. Keep all unknown relationships visible in the catalog. Never infer original filenames solely from a byte signature.

## Decisions requiring evidence

- Unity, Unreal, Godot and native renderer candidates remain open until an original asset test records actual output and missing features.
- A model preview is a compatibility test. The final visual and animation gates require continuous in-game playback and original comparisons.
- Combat design changes must include situational alternatives, behavioral counters and distinct job resources. A shorter automatic cycle alone does not satisfy the master specification.
- Exact original server quest/boss logic is unavailable unless supported by identified evidence. Reconstructed rules and original new rules receive separate provenance.

## Reproducibility

Every evidence artifact records source asset hashes, code/tool version, command, machine details, actual result and limitations. Preserve failures and avoid counting them as successful stages. Keep large source archives and derived binary caches outside version control. Review small scripts, configuration, schemas, manifests, screenshots and test logs.
