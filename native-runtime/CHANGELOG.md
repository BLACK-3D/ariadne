# Blood Desktop development log

## 2026-12-31 — v0.1 candidate checkpoint

- Native C++17 client, local-only bounded request transport, one or three advisory roles. 12/12 Linux fixture tests on v0.1.0; 12/12 Windows fixture tests on v0.1.1.
- Built Blood 0.0.28 with CUDA sm_120 and narrow Windows/Clang compatibility patch; GPU self-check, localhost server smoke and process cleanup passed.
- Compared same Qwen3-4B Q4_K_M hash on RTX 5060 Ti: Blood aggregate decode 102.5/269.2/718.7/1032.9 tok/s versus llama.cpp 113.5/320.3/688.8/993.3 for 1/3/8/16 roles. Three measured rounds; shared-prefix lengths matched but token contents differed. Cold/load excluded from decode; total warm-workload estimates favor llama.cpp. Both passed 4/6 short exact-answer checks; no quality win or peak VRAM evidence.
- Compiled native Windows WPF desktop shell (47,104 bytes, runtime/model excluded), verified one-click shortcut, live single/three-role selftest, failure closed on wrong DLL digest, corrected after re-verification, no listener afterward.
- Published source, test scripts, benchmark raw data, compatibility patch, artifact hashes, implementation plan and Codex handoff in a dedicated branch. Existing core unchanged; no release promotion.

Immutable implementation checkpoint: [eb225a1](https://github.com/BLACK-3D/ariadne/tree/eb225a1499f8c9072f67eb09a623588adbe1e6fc/native-runtime).
See [desktop selftest](desktop/desktop-selftest.json), [Blood receipt](receipts/blood-rtx5060ti-20261231.json), [baseline receipt](receipts/rtx5060ti-llama-baseline-20261231.json), [client test log](test-results.txt), and [roadmap](ROADMAP.md).
