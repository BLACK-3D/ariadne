# Ariadne Field Edition — Offline human knowledge and recovery

## Product commitment

Ariadne should be a **standalone digital knowledge library and local assistant**, not a developer project the end user has to assemble. Download one verified installer or portable archive before the network goes away. Open one icon. Browse essential reference material immediately. Ask a local model only when useful; never wait for inference to read life-critical instructions.

The aim is practical resilience: survive an immediate disruption, recover basic infrastructure, then preserve and transmit the skills needed to build healthy communities. It is not an assurance that any software can rebuild civilization or safely replace trained people, local authorities, or field-tested manuals.

## Experience

- Home: search, **First 72 hours**, **Knowledge Vault**, Chat, and Council; no developer controls in the normal flow.
- Guide tiles: water and sanitation, health/first aid, food production and preservation, shelter and climate, energy, basic measurement/math/science, communication, education, community recovery and governance.
- Reference text available directly from the offline corpus. Show source, reviewed date, applicability, limitations, and uncertainty. A zero-result query is visibly a coverage gap, not permission to fabricate instructions.
- AI is optional. Native retrieval finds relevant vetted passages; an answer can cite them, show the exact passages and distinguish supported facts from suggestions. Safety-critical questions prioritize editorial references over model improvisation.
- Basic calculators, printable reference cards, local maps (when licensed and included), stock lists and communication templates. Core references work when the GPU is absent, model file is corrupted, or AI stops.
- One deliberate user action to open; no connection, account, API key, terminal, JavaScript download, auto-updater, or hidden background worker. Import signed content packs explicitly, offline if necessary. A USB copy can be carried to another compatible computer.

## Distribution design

| Package | Contents | Target (not a measured release size) |
| --- | --- | --- |
| Essentials | Native search, critical field cards, vetted manuals, calculators; optional separately qualified compact CPU model | Fit on an ordinary USB drive; goal a single <2 GiB release asset if quality and licenses permit |
| Field | Essentials + local qualified model(s), deeper agriculture, construction safety, math/science, teaching, public health references, broad offline encyclopedia index | Single verified installer/archive; size determined by actual weights and archives |
| Archive | Field + broad multilingual encyclopedia, public-domain literature, maps, textbooks, selected technical manuals | Large user-selectable offline media bundle, no hidden network dependency |

GitHub is the source, release catalog and verification record. [GitHub's release asset cap](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) is under 2 GiB per file; the demonstrated Qwen3-4B GGUF alone is 2,497,280,256 bytes. Do not promise an all-in-one GitHub asset with this model. Options: qualify a smaller CPU-capable model for the compact edition, or host a signed one-file Field archive on suitable distribution storage linked from Releases. Split assets may be offered as a secondary recovery option, not the default one-click promise.

For each OS/hardware family, package the shell, engine, model, retrieval index, reference data and required redistributable libraries. Do not ship development toolchains or duplicate weights. Mac-like refers to the user experience; actual macOS and non-NVIDIA builds require their own signed packages and tests. Use preflight hardware detection, a CPU route where validated, and a knowledge-only fallback even if no engine can run. Ship with a manifest containing artifact name, size, SHA-256, OS/architecture, pinned source/revision, license and notices. Install to a user-selected location without admin rights where possible. Sign releases and verify an update before replacing a working copy. Preserve a rollback copy. Never install or execute a content pack.

## Knowledge acquisition and review

Start with editorially checked, dated, source-linked essentials. Acquire only materials whose actual editions and assets are permitted for redistribution and AI retrieval use; keep attributions and license text. A website's public accessibility is not a license. Validate file signatures/hashes, remove active scripts, treat retrieved text as untrusted data, and keep browsing read-only. Keep medical, food, structural, electrical and other life-critical guidance edition- and context-specific. Do not use AI-produced operating instructions as primary source material.

Candidate sources to evaluate individually (not included in the starter preview):

- [FEMA Are You Ready?](https://www.ready.gov/sites/default/files/2021-11/are-you-ready-guide.pdf), [CDC emergency water](https://www.cdc.gov/water-emergency/about/), and [USDA food safety](https://ask.fsis.usda.gov/article/How-do-you-keep-food-safe-during-a-power-failure) for immediate resilience.
- [Kiwix offline archive catalog](https://get.kiwix.org/en/solutions/catalog/) for broad offline knowledge; verify source ZIM hash, per-archive license/attribution, scripts, size, reading and retrieval adapters. Index permitted content rather than retraining weights on an unreviewed archive.
- [OpenStax catalog](https://openstax.org/higher-education) for structured learning; licenses vary by edition and AI-use restrictions, so do not bundle entire collections without review.
- Local agricultural extension services, approved public health and emergency-management resources, open educational courses, public-domain engineering fundamentals and vetted trade manuals. Cover climate/geography, languages, accessibility, dates and corrections.

The compact embedded corpus in this prototype is a set of original summaries with source URLs; it is **not** an imported encyclopedia, medical manual, or exhaustive recovery library.

## Release gates

1. Verify manifest and clean-room install from a single downloaded file (including prerequisites). Reject corrupt, swapped or partial artifacts and preserve the prior installation.
2. Run disconnected, with network disabled at OS boundary, from an ordinary SSD and USB; zero outbound requests, no missing content, no account prompts. Open search and reference cards without GPU. Target p95 first usable library screen <1 second on a documented reference machine, p95 typical queries <100 ms at planned corpus size; measure, do not assume.
3. Test AI separately on supported hardware (CPU and GPU individually). Report first answer latency, memory/GPU footprint, quality, retrieval and citation recall, refusal/uncertainty on missing evidence, and cancellation. Do not hide AI startup behind a fake instantly-ready indicator.
4. Editorial review and source-version receipts for life-critical cards; test searches for crisis vocabulary, alternate units, contradiction, stale guidance, no results, and localization. A safety-critical answer should surface primary source text, scope and limits.
5. Test no execution from retrieved files, no prompt injection privilege escalation, no self-modifying permissions, no passive telemetry, and explicit recovery/roll-back. Keep original Moonshot control gates independent.
6. Provide full source, build recipe, package checksum, licenses, independent verification results and change history in Releases. Do not call a local build or source ZIP a public release.

## Progress

Field Edition v0.1 starts with the already verified Blood native engine and Windows shell. The new candidate embeds 16 search-ready reference cards, covering immediate survival, sanitation, food, shelter, first aid, education and cooperative recovery, plus local AI as a separate mode. This small corpus is the seed of the library. A realistic release requires much broader reviewed content, CPU qualification, signing, licensing and clean-machine offline acceptance. Follow [the packaging folder](portable/README.md) and the existing [Moonshot roadmap](ROADMAP.md).
