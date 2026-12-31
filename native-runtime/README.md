# Ariadne Blood Desktop

**One icon. One conversation. Native inference underneath.**

This is the dedicated native-runtime development section for Ariadne's Blood-based desktop candidate. It combines the Mac-inspired Windows interface, native C++ client, pinned Blood engine build evidence, and the complete 16-phase migration roadmap. It is not a production replacement for the existing Ariadne.

## Primary product: Ariadne Field Edition

**A downloadable, self-contained offline library and local AI for survival, recovery, learning and rebuilding.** One icon opens essential knowledge immediately, even before the model loads. The eventual distribution includes the model, indexed vetted knowledge, and required runtime in a single verified package; no internet or account at use time.

Read the [Field Edition product specification](FIELD_EDITION.md), [portable packaging and build instructions](portable/README.md), or [offline starter handbook](portable/Knowledge-Handbook.txt).

**Local v0.1 proof:** Windows portable ZIP 2,505,565,889 bytes (2.51 GB), containing the pinned native runtime, 4B GGUF, 16 embedded reference cards, readable plain-text handbook and verified manifest. All 21 library checks passed twice (including an executable-only folder without model or engine), 1,200 query replays per run, real Chat/Council smoke passed, no listener left afterward. Archive's eight payload entries independently rehashed; packaging fixture tamper rejected. [Receipts](portable/receipts/). Local test package only: no public binary release, no offline-network/clean-machine certification, no full encyclopedia. The public single-download target remains blocked on corpus scope, approved redistributables, CPU compatibility, signing and artifact hosting. The existing 4B weights exceed GitHub's under-2-GiB-per-asset limit.

## Start here

| Resource | Purpose |
| --- | --- |
| [Implementation roadmap](ROADMAP.md) | All 16 phases, interface and backend architecture, migration gates |
| [Codex handoff](CODEX_HANDOFF.md) | Exact next work package and acceptance checks |
| [Desktop app](desktop/README.md) | One-click Windows setup, layout, selftest and lifecycle |
| [Native client](CLIENT_REFERENCE.md) | Original C++ build commands, protocol, fixture tests (historical reference; see current status below) |
| [C++ source](main.cpp) · [WPF shell source](desktop/AriadneDesktop.cs) | Inference client and user interface |
| [Benchmarks](receipts/blood-rtx5060ti-20261231.json) · [llama.cpp reference](receipts/rtx5060ti-llama-baseline-20261231.json) | Real GPU raw measurements, settings, hash pins, limitations |
| [Compatibility patch](receipts/compatibility.patch) · [Benchmark runner](receipts/benchmark_blood_windows.py) · [Quality harness](receipts/quality_compare.py) | Reproduce the candidate evaluation |
| [Desktop selftest](desktop/desktop-selftest.json) · [Client tests](test-results.txt) | Recorded end-to-end synthetic smoke and local transport regressions |
| [Changelog](CHANGELOG.md) | Updates and evidence checkpoints |

## Operator experience

Open **Ariadne Blood** from the installed Desktop shortcut. Type a message and Send; the local engine starts for that conversation. Chat gives a single response. Choose Council for three advisory perspectives. Stop engine or close Ariadne to stop its owned processes. No terminal, browser, cloud subscription, or manual server management is needed for the staged Windows installation.

The compiled frontend is a thin WPF desktop shell (47,104 bytes), native C++ client (333,312 bytes), and native Blood CUDA server (4,064,256 bytes). Sizes exclude runtime libraries and model weights; the demonstrated GGUF is about 2.5 GB. There is no model-driven tool execution, automatic mission scheduler, or persisted chat in this candidate.

## Current verified status · 2026-12-31

- Windows x64, MSVC 14.44.35207, CUDA nvcc 13.4.92 targeting sm_120, Blood 0.0.28, RTX 5060 Ti. Native CLI/server compiled and selfchecked; scoped compatibility patch recorded.
- Same pinned Qwen3-4B Q4_K_M GGUF, 3072-token shared prefix workload shape, 128 new tokens per role, three measured rounds per configuration.

| Concurrent roles | Blood aggregate decode tok/s | llama.cpp aggregate decode tok/s | Blood / llama.cpp |
| ---: | ---: | ---: | ---: |
| 1 | 102.5 | 113.5 | 0.90× |
| 3 | 269.2 | 320.3 | 0.84× |
| 8 | 718.7 | 688.8 | 1.04× |
| 16 | 1032.9 | 993.3 | 1.04× |

Blood was modestly faster for 8–16 concurrent decode streams but slower for 1–3 and estimated combined warm-workload elapsed time. Prompt length matched, not token content. Both engines scored 4/6 on small greedy answer checks; neither offers a general quality or speed win. Keep fallback and continue matched workload testing.

Windows native client integration: **12/12 passed**. Desktop smoke: **PASS** (one single response, three Council role responses, verified process cleanup, no remaining listener). Smoke is not full semantic validation or security certification. macOS packaging remains future work; the design approach is Mac-inspired, not a current macOS binary.

## Developer setup

```sh
git clone --branch blood-desktop https://github.com/BLACK-3D/ariadne.git
cd ariadne/native-runtime
```

Build and test the client using [CLIENT_REFERENCE.md](CLIENT_REFERENCE.md). The Blood source is [pinned upstream llama.blood](https://github.com/Heman10x-NGU/llama.blood/tree/7accbc030a445b399b7f8cfc548fdd378aa971d1), MIT. Follow the pinned upstream build instructions after reviewing dependencies, and apply only [the recorded compatibility patch](receipts/compatibility.patch) when relevant. See both receipts for exact versions, source revision, model hash, dependency hashes and benchmark configuration. [Desktop instructions](desktop/README.md) describe required layout, compiler flags and the real smoke entry point. The model and local compiled executables are not tracked here; this is source, documentation, and evidence, not a downloadable packaged installer.

Historical provenance: the original [implementation checkpoint eb225a1](https://github.com/BLACK-3D/ariadne/tree/eb225a1499f8c9072f67eb09a623588adbe1e6fc/native-runtime) preserves the earlier README and build manifest at their recorded paths. `manifest.json` documents that client-build snapshot, not the expanded documentation tree. The [original Linux reference](https://github.com/BLACK-3D/ariadne/tree/503cd71637dbc64eb7fd9b41232f0662bd6d433a/native-runtime) records fixture CPU overhead, not real model throughput.

## Next step

Implement the P01–P04 **read-only fixture contract parity** bridge and lifecycle hardening. The full roadmap preserves deterministic external policy, explicit permission, independent verification, audit, and review gates. Keep the backend rigorous while making the interface feel effortless. See [CODEX_HANDOFF.md](CODEX_HANDOFF.md).
