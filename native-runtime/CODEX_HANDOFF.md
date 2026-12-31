# Codex continuation · Ariadne Blood Desktop

**Branch:** `blood-desktop` · **Scope:** `native-runtime/` · **State:** runnable Windows candidate, no production migration.

## Product brief

Build the full Ariadne roadmap on a native Blood/C++ candidate, with the simplicity of a Mac application: one icon, quiet interface, one primary input, clear state, minimal setup. Do not simplify the backend contracts. Keep the inference engine replaceable and the authoritative policy, evidence and verification separate. The existing Ariadne deployment is a reference, not a target for automatic edits.

Read [ROADMAP.md](ROADMAP.md), [desktop/README.md](desktop/README.md), [CHANGELOG.md](CHANGELOG.md) and both benchmark receipts before changing anything.

## First work package: Field Edition release foundations

The owner wants one self-contained download that is useful even if the internet is gone. Prioritize [Field Edition](FIELD_EDITION.md) and its tested [portable build](portable/README.md):
- Expand the 16-card seed with genuinely useful reviewed and redistribution-authorized source packs, verified import, complete source/date/license metadata, deterministic offline index, printable fallback, and measurable retrieval coverage. Do not answer safety-critical gaps from model memory alone.
- Qualify a compact CPU-capable engine/model route and retain the current pinned GPU candidate; ensure the library opens without either. Measure actual ready-to-browse and first-token latency separately.
- Build and verify the single-file distributable format on a clean disconnected machine. Keep signing, dependency/license review, SHA-256 manifest, accessibility, recovery and rollback as release gates. GitHub's 2 GiB per-asset constraint requires an approved compact release or suitable one-file artifact host for the larger edition. Do not represent the existing local ZIP as a downloadable public release.
- Keep all proposed changes candidate-only: document each update and independent evidence. Do not restart or modify an existing autonomous deployment.

## Subsequent work package: interface lifecycle and read-only contract parity

1. Preserve the tested Chat, Council, New conversation, Copy, Stop and one-click launcher. Make launcher recovery and context status clear without exposing raw ports or agent IDs. Test keyboard and accessibility, startup failure, port conflict, digest mismatch, cancellation, and application close.
2. Define typed, bounded, synthetic read-only resource/evidence fixtures mapped to P01–P04. Build a pure adapter and offline tests: explicit selected root, canonicalized fixture identity, exact schema, missing-owner/approval denial, stale/conflicting inputs, malformed records, replay, scope and byte limits. Do not wire actual filesystem tools, credentials, browser, process execution, or mission authority into model requests.
3. Add a read-only mission ledger prototype after parity tests. Clearly separate proposed, verifying, rejected, and accepted results. Never label advisory model output an independent verification.
4. Keep UI simple; expose proofs and details on demand. Benchmark real workload shapes against the existing baseline; don't switch engines based on throughput alone.
5. Record changed files, test commands and counts, failure cases, hashes, benchmark settings and limitations. Commit small candidate changes to a separate branch from `blood-desktop`; request review before promoting.

## Acceptance criteria

- Existing local conversation entry point continues to work; existing 12 integration tests and desktop smoke pass before/after.
- New work has deterministic fixture tests, intentional denial tests, and independent verification; no consequential effects outside the fixtures.
- No unexpected listener, orphan process, hidden background worker, or persisted sensitive data.
- Never bypass digest, permission, lease, review, or release gates. No self-editing policy, automated promotion, or blanket permissions.
- No unsupported claims about performance, memory, correctness, or phase acceptance. Document any test that cannot actually be run.

## Suggested starting commands

```sh
git clone --branch blood-desktop https://github.com/BLACK-3D/ariadne.git
cd ariadne/native-runtime
git switch -c candidate/blood-desktop-p01-parity
```

Build commands and local layout are in the desktop and client documentation. No model weights, machine-local binaries, private plans, or personal data are committed. Acquire only the pinned, reviewed dependencies before a new build. The existing desktop installation is separate from this source checkout. Do not overwrite its binaries automatically.

## Evidence

The original implementation checkpoint is [eb225a1](https://github.com/BLACK-3D/ariadne/tree/eb225a1499f8c9072f67eb09a623588adbe1e6fc/native-runtime). All phases remain candidate work unless separately verified and approved; this handoff is not authority to start a background process, execute proposed actions, or deploy a release.
