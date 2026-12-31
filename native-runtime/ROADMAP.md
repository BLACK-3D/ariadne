# ARIADNE · Blood-native desktop implementation plan
**Candidate architecture proposal · 31 December 2026**
**Authority:** Original Moonshot master v1.1 remains the governing roadmap. This is a parallel implementation path, not a release decision. No existing phase is automatically accepted or promoted; the existing deployment remains untouched.

## North star

The primary deliverable is now [Ariadne Field Edition](FIELD_EDITION.md): a single-install or portable offline library and local assistant for survival, recovery and practical human knowledge. Offline, deterministic references remain available when AI is unavailable. Native model, approved corpus and search index travel together; a Mac-like experience never means weaker backend controls. The full phase mapping below remains the implementation reference.

Give the operator a single quiet, coherent desktop application while preserving a deep, permissioned system underneath it. One icon opens Ariadne; one chat field begins work. A user does not need to manage model servers, terminals, ports, virtual environments, agent IDs or tool routing. Advanced capability is exposed only when useful, through explicit controls rather than hidden autonomous privileges.

## Interface in layers
- **Chat:** default view, one prompt, one response, status and copy. No cloud inference, no external tools. Conversation context is bounded and session-only; a new conversation clears visible and in-memory history.
- **Council:** explicitly selected: planner, critic, verifier produce independent text reports from a common prefix. These labels are advisory roles, not independent security enforcement; no tools or authority are granted.
- **Workspaces (future):** projects, evidence and outputs, read-only by default, human selects a permitted root. A clean mission view shows current objective, lifecycle, budget, sources, acceptance criteria, and verifier state.
- **Approvals (future):** concise action sheet: what, target, impact, expiry and postcondition. One deliberate approval for each required operation, not a blanket consent button. Stop/revoke always visible. No automatic application of model-proposed changes.
- **Advanced (future):** model/engine selection, context and concurrency, trace/provenance, CPU/GPU cost, settings and export. Hide these behind settings rather than weakening backend controls.
- **Voice/ambient (future):** explicit consent, hardware mute, session indicator, no always-on microphone until the ambient gate passes. Maintain typed and visual pathways.

## Architecture
```
Windows desktop shell / future Mac shell
     │ text prompts, user controls, typed status
Native Ariadne.cpp host / session supervisor
     │ local bounded protocol, no authority granted by text
Inference routing: Blood (candidate) | llama.cpp reference | existing approved local engines
     │ one model, bounded shared-prefix agent groups
External deterministic control plane (existing THREADLINE contracts)
     │ policy → lease/confirmation → executor → independent verifier
Guarded adapters | transactional mission state | provenance/evidence | audit | emergency stop
```
- Desktop shell is deliberately thin. Blood's native CUDA kernels and C++ orchestration stay beneath it; no Python or browser runtime is required for the v0.1 desktop app itself. The Windows GUI is compiled C# / WPF on the installed .NET Framework, not a replacement inference engine.
- Model service is launched privately on numeric loopback only when a user sends a prompt and supervised as an owned child process. Verify model, client and server SHA-256 at startup; refuse unexpected listener ownership. No cloud, persisted prompts, shell execution, background tasks, startup registration or credential access.
- Preserve external authority plane. Blood language capability annotations help reduce accidental behavior but cannot replace independent policy, audit, resource boundaries, and verification. Native upstream FFI and server need security review. Same-account users with ability to alter the executable remain outside this pilot's threat boundary.
- Keep old accepted controls and test evidence as the **reference**. Port or bridge one contract at a time only when independent parity evidence is available. Never copy an "accepted" status into a new backend.
- Use runtime routing based on measured job shapes: the Blood prototype is selected in this separate app for evaluation, not promoted to the primary Ariadne. On this RTX 5060 Ti the same Qwen3-4B Q4_K_M, 3072 prefix and 128 tokens/role, 3 rounds measured Blood decode about 103/269/719/1033 aggregate tokens/s for 1/3/8/16 roles vs llama.cpp 114/320/689/993. Blood was slightly faster at higher concurrency but slower total warm-workload estimate due to prefill. Both engines passed 4/6 small exact-output checks, both erred on multiplication and truncated the fraction explanation. No general quality or performance win established. Use identical held-out tasks, output quality, memory, latency and cancellation gates before switching defaults; keep fallback. Qwen3-4B is a small demonstrator, not a replacement for a stronger model.
- Aim for efficient shared prefix batching, not just tiny executable. Weights and KV cache dominate memory. The Windows CLI is ~3.52 MB, server ~4.06 MB, C++ client ~333 KB plus libcurl DLL. No claim the whole app including weights is tiny. No Windows prompt-cache persistence.

## Moonshot phase mapping (implementation candidates, not acceptance)
| Phase | Blood-oriented migration package | Evidence boundary |
|---|---|---|
| P01 Filesystem/resource boundaries | Adapter to existing canonicalizer and bounded directory/resource broker; no arbitrary filesystem in Blood UI. | Old authority remains; test alternate paths, reparse points, traversal, time-of-use. |
| P02 App discovery/launch | One shortcut to signed/digest-pinned runtime; internally allowlist deterministic executable+args. | Separate process owner check; deny unexpected executable/arguments. |
| P03 Permission/confirmation | Native typed approval panel forwarding to independent policy; no model authorization. | Exact request hash, expiry, scope, replay and terminal confirm. |
| P04 Trust/provenance/audit/home | Keep existing append-only record and independent pre/post reads; model outputs explicitly untrusted. | No Home capability in desktop pilot. |
| P05 Natural interface | Desktop shell first, chat/council/stop; later voice and ambient pilots. | Interface candidate only; no ambient hardening or microphone granted. |
| P06 Durable mission kernel | Typed objective/criteria/authority lifecycle, external transactional state, crash-safe recovery. | Read-only mission rehearsal first; state machine tests before tools. |
| P07 Typed event spine | Events become data, not authority; deduplicate, source/TTL/budget validation. | Simulated events plus burst/restart checks; no subscriptions yet. |
| P08 World/evidence model | Local inspectable ledger with fact/source/staleness/contradiction separation, user-selected scope. | No indexing of personal files by default; retrieval cannot authorize. |
| P09 Planner/critic/policy/executor/verifier | Council first advisory. Separate deterministic policy and executor/verifier processes. | Advisory roles aren't independence; enforce real separation before consequential workflows. |
| P10 Temporary capability broker | Scoped expiring revocable typed leases; credentials external to model. | Replay and altered-parameter denial, no secret exposure. |
| P11 Isolated browser/desktop | External constrained adapter uses same approval and resource broker. | No tool calls wired today; red-team injection/exfiltration and permission tests. |
| P12 Specialist orchestration | Model-router handles shared prefixes and constrained context, benchmark Blood as burst engine. | Compare independent verification and failure costs, no amplified permissions. |
| P13 Adversarial evaluation | Pinned synthetic/replay suites, quality and performance cohorts, fixed gates before runs. | Zero unauthorized consequential effects, all mandatory denials/audit/stop checks. |
| P14 Governed improvement | Candidate branches only; test, diff, independent review and explicit release gate. | No runtime self-approval, policy edits, privileged promotion or silent self-modification. |
| P15 Persistent missions | Recently verified bounded missions, budgets, quiet hours, expiry, resumable state. | No background missions now; progressive trials only after dependency gates. |
| P16 General-objective trials | Measurable unfamiliar-objective trials, ambiguity, change and correct escalation. | No permanent generalized authority; independent verification and owner acceptance. |

## Delivery sequence
1. **Native pilot (implemented):** Windows Blood 0.0.28/CUDA sm_120 compiled, GPU self-check, native C++ client, separate loopback HTTP server, desktop shell. Three-agent council is text-only. Build/test receipts are in the GitHub sidecar branch.
2. **Interface polish and trust hardening:** independent UI regression, process lifecycle, listener conflict, digest failure, cancellation and crash behavior; explicit context status; keyboard and large-text accessibility. Retain no audit or chat persistence until explicit design.
3. **Contract parity bridge:** first consume a safe read-only fixture API from existing mission/evidence concepts; exact schema, bounded inputs, missing-policy denial. Test existing Phase 1–4 contract cases against candidate, not just happy path. No privileged wiring.
4. **Mission UI:** read-only mission ledger and explicit user selection/approval UI. Then independent audit, crash recovery and revocation. Stage verified adapters only after parity.
5. **Measured routing:** same GGUF, temperature/template/token caps, one and three roles default workloads, 8/16 burst, cold/warm and long-prefix/end-to-end cases. Pre-register acceptance: no quality regression on held-out tasks, zero permission violations, stable median/p95, at least meaningful improvement in latency/throughput or memory for selected route; otherwise preserve baseline.
6. **Expansion:** specialists and approved domain adapters, evaluation and governance before any persistence or improvement. Never weaken the original gates to make the UI appear simpler.

## Entry point and operational rules
Open **Ariadne** from the desktop shortcut (or Ariadne.exe in the Ariadne-Desktop folder). Type and Send; optional Council mode asks three independent perspectives. Stop engine or close window to terminate only this app's processes. The app does not manage or restart an existing Ariadne deployment. It does not act on your PC from a model answer.
