# Development and verification workflow

## Resume

Read AGENTS.md, MASTER-SPEC-V3.1.md, progress.md, tasks.md, architecture.md and the relevant entry in [the system reference](system-reference.md). Follow V2 for retained technical and quality requirements. Check active process handles before restarting a long build or scan. Inspect actual source artifacts and working tree changes.

## Source and asset ownership

Source installation and extracted native archives stay at D:/Download/FINAL FANTASY XIV TC. Tools read them without writing. The project stores small code, design, provenance and evidence. state/assets.sqlite and state/cache are local derived data excluded from Git. No game asset is uploaded or committed by this workflow.

## Toolchain

The desktop-bundled Python is used for asset tools. The engine evaluation work contains an official portable .NET 8 SDK, currently work/engine_route/dotnet/dotnet.exe. Its actual location must be validated on resume. Keep DOTNET_CLI_HOME and NUGET_PACKAGES in workspace-owned folders.

## Catalog commands

Run tools/asset_catalog.py build to index changed ZIP/CSV pairs. Run stats for current counts. Run search with a native path, a known path fragment, a path hash or --suffix. Run materialize with an asset ID to read and verify only that resource into the cache. Every cache payload has a source DAT/offset, archive/member, CRC and SHA-256 manifest.

Indexing one archive is atomic. Rerunning an unchanged index must not re-read payloads or replace asset IDs. A failed archive update preserves the previous commit. Cache writes use unique temporary files and atomic replacement. Cached content is rehashed before reuse. Changed archive fingerprints require reindexing.

## Evidence records

Use evidence/<task>-<purpose>.json or .md and include exact commands, code/tool version, input hashes, platform, actual outcome and limitations. Store actual screenshots and continuous capture for rendering/motion. Automated test scores are engineering evidence. Human playability and quality scores remain unproven until a real person plays and records them.

## Required verification layers

1. Unit/invariant tests for conditional behavior, resource ownership, transactions and persistence.
2. Real-asset tests against the installation/export, with source-to-output hashes.
3. Actual client rendering and continuous animation capture.
4. Interactive game flow, party behavior and multiple consecutive boss attempts.
5. Multi-client mixed human/AI sessions with reconnect and save/recovery.
6. Identified hardware performance measurements and human quality review.

Passing an earlier layer cannot stand in for a later layer. Expand testing when changes or unresolved risks justify it.

## Version management

Use the project-local Git repository. Keep tool source, configuration, schemas, docs, evidence manifests and small test fixtures in version control. Review git diff/status before recording checkpoints. Original client resources, downloaded SDKs/libraries, databases and caches are excluded. Record external licenses and versions before distributing a derived tool or client.
