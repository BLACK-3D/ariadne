# Blood Desktop development log

## 2026-12-31 — v0.3.1 troubleshooting candidate

- Prompt ablation 3/12 → 5/12 → 10/12. Native client 0.1.2 preserves user content; 13 regressions passed. Real desktop exact identifier passed, fresh format panel 10/12. Compare records deterministic 16/16; vault/reader 46/46. ZIP 1,691,826,556 bytes, 46 hashes verified, shortcut updated with rollback. [Detailed troubleshooting](essentials/TROUBLESHOOTING.md).

## 2026-12-31 — Field Essentials v0.3 local evaluation (not publicly promoted)

- Built strict 1,691,820,739-byte compact ZIP (285,214 abbreviated Wikipedia articles) and 2,074,512,122-byte extended ZIP (290,034 full-text articles); both fit GitHub 2 GiB asset limit, compact fits decimal 2 GB target.
- New native read-only article title search and 30 source-linked cards, six verified local PDFs, optional experimental CPU inference using prior native C++ client. 46/46 archive entry hashes both variants; 184 vault/reader check instances including exact compact extraction and model-free test. 1.5B Q3/Q4 10/12 fictional reference cases; integrated response shape passed but identifier failed. No safety AI qualification.
- Compact locally installed with verified new desktop shortcut. Public signing, license review and clean-room offline qualification still required. [Source, manifest, receipts, release gates](essentials/README.md).

## 2026-12-31 — v0.2 library-first candidate (not promoted)

- Default launch opens Knowledge Vault; optional local Chat/Council is deliberate, with a strict reference-only entry retained. Existing packages/checkpoints unchanged.
- Built the separate candidate, 23/23 vault checks with full payload and 23/23 with only the executable. Full archive eight entry digests verified; 48,188-byte reader preview three entry digests verified.
- No cold-launch or clean-machine qualification, no broader corpus loaded, no signed public release. [Acceptance and compact edition candidates](portable/LIBRARY-FIRST-ACCEPTANCE.md).

## 2026-12-31 — Field Edition v0.1 local portable proof

- Added [Field Edition specification](FIELD_EDITION.md), 16 embedded source-linked starter reference cards, deterministic native WPF vault search, printed-text handbook, and portable packaging source.
- Separate Windows shell 76,288 bytes (not whole distribution). All 21 vault checks passed twice, including executable-only run without any model/server directory; 1,200 query replays each. Library data load measured 51–56 ms, not full app cold-launch latency.
- Real local single and Council responses passed; owned loopback port clean afterward. No model-generated field instructions from the reference search.
- Copied only the pinned four inference inputs to a relocatable local payload; ZIP 2,505,565,889 bytes, eight payload entry digests verified; corruption-fixture rejection and archive builder fixture passed. Separate one-click shortcut verified. [Test receipts](portable/receipts/).
- Not publicly released: model size exceeds individual GitHub release asset limit, broader corpus/licensing, signing, dependency/CPU and clean-machine disconnected acceptance still outstanding.

## 2026-12-31 — v0.1 candidate checkpoint

- Native C++17 client, local-only bounded request transport, one or three advisory roles. 12/12 Linux fixture tests on v0.1.0; 12/12 Windows fixture tests on v0.1.1.
- Built Blood 0.0.28 with CUDA sm_120 and narrow Windows/Clang compatibility patch; GPU self-check, localhost server smoke and process cleanup passed.
- Compared same Qwen3-4B Q4_K_M hash on RTX 5060 Ti: Blood aggregate decode 102.5/269.2/718.7/1032.9 tok/s versus llama.cpp 113.5/320.3/688.8/993.3 for 1/3/8/16 roles. Three measured rounds; shared-prefix lengths matched but token contents differed. Cold/load excluded from decode; total warm-workload estimates favor llama.cpp. Both passed 4/6 short exact-answer checks; no quality win or peak VRAM evidence.
- Compiled native Windows WPF desktop shell (47,104 bytes, runtime/model excluded), verified one-click shortcut, live single/three-role selftest, failure closed on wrong DLL digest, corrected after re-verification, no listener afterward.
- Published source, test scripts, benchmark raw data, compatibility patch, artifact hashes, implementation plan and Codex handoff in a dedicated branch. Existing core unchanged; no release promotion.

Immutable implementation checkpoint: [eb225a1](https://github.com/BLACK-3D/ariadne/tree/eb225a1499f8c9072f67eb09a623588adbe1e6fc/native-runtime).
See [desktop selftest](desktop/desktop-selftest.json), [Blood receipt](receipts/blood-rtx5060ti-20261231.json), [baseline receipt](receipts/rtx5060ti-llama-baseline-20261231.json), [client test log](test-results.txt), and [roadmap](ROADMAP.md).
