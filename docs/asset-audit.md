# Asset capability audit

Source client version 2026.11.05.0000.0000. Source assets remain local.

The catalog contains 1,647,381 resources. Of 971,323 BIN resources, 62,914 have header evidence and 908,409 remain unscanned.

## Observed BIN formats

| Format | Evidence confidence | Resources |
|---|---|---:|
| unknown | unknown | 46,215 |
| mtrl | structure | 7,636 |
| pap | signature | 6,695 |
| avfx | signature | 1,642 |
| shcd | signature | 241 |
| tmb | signature | 234 |
| sklb | signature | 130 |
| lvb | signature | 63 |
| shpk | signature | 58 |

## Dependency evidence

Observed 75,335 unique source-to-path relations. Uniquely resolved 75,303; missing or ambiguous 32.

## Capability gates

| Capability | Current evidence |
|---|---|
| verified_on_demand_extraction | Engineering checks and four actual cached resources passed. |
| original_mesh_and_material_render | pending |
| skeleton_animation_playback | pending |
| vfx_timeline_attachment | pending |
| original_scene_collision_and_environment | pending |
| native_audio_playback | pending |
| regional_gameplay_tables | Sampled _tc rows; full semantic import pending. |

## Evidence limits

- Native file suffixes are export labels, not semantic completeness evidence.
- Signature matches identify containers; they do not establish payload playback.
- Candidate formats require full structure validation before promotion.
- Embedded paths are dependency observations; relative or distant strings may be absent.
- Missing-or-ambiguous counts do not establish missing files in the source installation.

Unversioned earlier scanner records: 62,914. Their source CRC/size was validated on import. Exact scanner source provenance remains unrecorded.
