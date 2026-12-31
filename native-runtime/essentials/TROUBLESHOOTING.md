# v0.3.1 troubleshooting: prompt preservation and evidence disagreement

## Failures and root cause

The v0.3 compact Qwen2.5-1.5B Q4 model scored 10/12 on the direct fictional reference panel but chose one side of both conflicting records. It answered 12 where the second source stated 15, and chose west where another source stated east. No priority was supplied. The larger 4B model also failed one conflict and one quoted-instruction case. Generating a plausible answer is not validating evidence; no model is qualified for safety-critical field instructions.

The integrated exact identifier test produced a generic answer despite HTTP transport success. Native C++ inspection found that it unconditionally appended "Perspective: assistant. Give only your own assessment." to the user message. The system instruction additionally demanded evidence and limitations even on trivial exact-output tasks. The old mock test only checked that the transmitted user text started with the prompt, so it missed the suffix. The desktop self-test reported PASS for response shape without asserting the exact identifier.

## Isolating the cause

Same Qwen2.5 Q4 weights, llama.cpp b13707, 4 CPU threads, 3 slots, context 6144, reasoning off, temperature 0, max 80 tokens; 12 exact synthetic format tasks, including the original failure.

| Prompt arm | Exact pass |
|---|---:|
| Original system + perspective suffix | 3/12 |
| Original system, exact user message | 5/12 |
| Revised system, exact user message | 10/12 |

Original native client separately reproduced the generic assistant response (HTTP 200). Revised prompt copied both identifiers correctly but failed uppercase for one and exact unspaced JSON for another. Narrow same-model tests, not broad certification.

## Implemented and verified

- Native client 0.1.2: preserves user text byte-for-byte for all roles. Concise system message honors explicit output constraints. Planner/critic/verifier role directions live in system, not appended to user. Retains untrusted-source, local transport and no-tools boundaries. /W4 /WX MSVC build. All 13 loopback regressions passed, including exact user text, distinct advisory systems, proxy bypass, invalid input, redirects, response bound and timeout. The mock timeout produced a Windows connection-aborted exception when the client cancelled, expected in fixture; unittest was OK. Binary SHA-256 41628430713ee9e2bb4666243631ca8d2631121c028aa0a248f26d5d25c4d340. New code in [native-client](native-client/), prior native-runtime client remains intact. Rebuild with MSVC /std:c++17 /EHsc /O2 /W4 /WX, prior verified curl headers and import library; run python test_pilot.py against resulting client.
- Desktop self-test now validates exact identifier, labels semantic failure and exits 3 when it fails. Real candidate returned ARIADNE-LOCAL-7 and three role response shapes; both loopback listeners cleared. The three council answers were identical on the smoke question: same weights and overlapping prompts do not equal independent verification.
- Fresh 12-case format panel through actual desktop/native path, no tuning on these examples: 10/12. It returned a sentence where only a number was requested, and code-fenced/spaced JSON rather than exact unspaced JSON. Partial result exits 3 and remains disclosed. HTTP success alone is not model quality.
- New **Compare records** UI. For one field/question, type source label | value per line; use blank or ? for missing. Deterministic exact string comparison: unequal supplied values => CONFLICT; no known values => NOT FOUND; partial missing => INCOMPLETE; one known source => SINGLE SOURCE; multiple exact matching values => AGREEMENT (not validated truth). Duplicate source labels invalid; supplied values displayed directly. No model call, source ranking, inference from arbitrary text, or assertion that sources are independent. E.g. 12 versus 12.0 remains unresolved; compare consistent units. Sixteen tests plus window constructor passed.
- All 26 vault and 20 live-archive/manual checks passed. Content set and model unchanged. 46 payload entries in the revised compact ZIP rehashed; size 1,691,826,556 bytes, SHA-256 40c440e8a3428e01eaef4794ea2d86619930a5abc9429d9648658e044803e4f4. Local shortcut updated after verified package, previous shortcut backed up and installation unchanged.

## Replay and release boundary

[Prompt ablation script](Prompt-Ablation.ps1) parameterized for verified runtime, model and prior client. [Raw prompt, model-free evidence, live app and manifest receipts](receipts/troubleshooting-20261231.json). Run --self-test, --format-self-test, --evidence-self-test, --vault-self-test and --archive-self-test on the compiled app. Format test status PARTIAL is explicit. No new corpus or permissions. No public release/signing/clean-machine network-off claim. Next: schema-constrained output for actual structured tasks, evidence extraction validated separately, and independent checks rather than voting among copies of the same model.
