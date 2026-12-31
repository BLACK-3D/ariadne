# v0.3.2 compact offline search candidate
**Status:** staged, not promoted. The existing v0.3.1 shortcut and prior installation are unchanged. No model weights, prior autonomous assistant, indexed user files, defaults or public binary distribution were changed.

## Finding
The exact bundled Kiwix 4.0.0 catalog reports `_ftindex:yes` in both September 2026 archives. The compact edition has 285,214 abbreviated articles; the extended edition has 290,034 full-text articles. A direct loopback probe returned useful body-text links for "chlorophyll absorbs light" and "water changes from liquid to gas"; a made-up phrase returned zero results. No separate index/download is needed. [Kiwix version documentation](https://github.com/kiwix/kiwix-tools/blob/4.0.0/docs/kiwix-serve.rst).

On an exploratory 18-query panel (16 positive, two absent), title-only matched the specified top-five target or correct absence in 8/18 on both editions. Title-first fallback improved to 13/18 compact, 15/18 extended; body-only scored 11/18 compact, 15/18 extended. Search results are lexical, not vetted facts. Some returned plausible but wrong topics; never treat a hit as an answer. A stopword-removal experiment did not provide a compelling improvement, so it is not included.

## Implementation
- Keep existing title suggestions unchanged. Only on zero title hits, query the already-present article-text index for five results. Label these candidates "[article text]". No result HTML rendered or executed. Parse only the direct results-list links under the pinned archive prefix and validate decoded paths; reject nonlocal, traversal, query/fragment, malformed escape, control and duplicate entries. Keep all owned loopback, proxy-bypass, redirect, size and timeout boundaries. Editorial cards retain their independent ranking and source provenance.
- Screen shows user that this is general encyclopedia lookup, not reviewed safety instructions. PDFs still use the default system handler; if unavailable, the interface and OPEN-ME document point users to the local handbook and cards. No PDF viewer bundled or Windows policy changed.
- Native self-test now records 17 fixed descriptive phrases with before/after top-five exact target checks. Five were selected from development successes; the remaining 12 were newly specified before executing the candidate. These are an informal small panel, not a representative held-out benchmark.

## Actual run
Compact candidate: title-only 0/17, title-first fallback 7/17. Previously untested 12-phrase subset: 0/12 -> 2/12. All ten original exact-topic/read checks passed; fresh absence controls passed; all newly matching articles opened as valid plain text. Warm median title-only 1.45 ms vs fallback 14.86 ms. Cold first exact read 2.216 seconds including archive verification/service startup. No inference or network service other than the owned local archive. Native archive 28/28, vault 26/26, evidence 16/16; repeat all three entry points on exact extracted ZIP passed. Native application SHA-256 `5837ad7cf42be604d92f5d896d755c680559b34c8a117bf029c5da405abc95ee`. See [raw first run](receipts/search-20261231.json), [exact ZIP replay](receipts/search-exact-zip-20261231.json).

## Manual load/render probe
On the current Windows machine, Windows PowerShell 5.1 / Windows.Data.Pdf loaded each of the six hash-verified manuals and rendered page one into memory. This checks actual PDF parsing/rendering independently of the default system viewer, not whether the app's button opens and displays every manual on a clean network-disabled PC. Default handler on test machine is Edge PDF. No visible browser launched and networking was not disabled.

| Manual | Pages | First-page render bytes |
|---|---:|---:|
| FEMA Are You Ready | 36 | 524186 |
| FEMA Caregiver Guide | 21 | 192209 |
| FEMA Hazard Sheets | 35 | 135656 |
| FEMA Winter Storm | 15 | 1255000 |
| NIST Metric Card | 2 | 26352 |
| USGS Water Cycle | 2 | 2203910 |

Replay script: [Test-ManualRender.ps1](Test-ManualRender.ps1), designed for Windows PowerShell 5.1 where local script execution is allowed. PowerShell 7 failed to resolve the WinRT types; launching the proof as an inline 5.1 test succeeded. Running the saved script via `-File` was blocked by the existing Windows script-execution policy; no policy was altered. Candidate manuals are the same hash-pinned originals.

## Package
The compact ZIP is **1,691,831,435 bytes** (1.692 decimal GB), +4,879 bytes vs v0.3.1, 308,168,565 bytes below the strict 2 GB budget. SHA-256 `952c20fd419c82bb8968b5a289ec19a1b88cf8bd37b6ac907e554c158884e9d0`. 46 manifest entries and each independent ZIP entry verified; exact extraction to a new path containing spaces took 4.746 seconds, all 46 extracted hashes and all three reference self-test entry points passed. [Package receipt](receipts/package-v032.json) | [Extraction receipt](receipts/extract-v032.json).

## Decision
Keep title-first fallback as a staged candidate because results improve from zero on novice phrases without changing successful title matches, but the fresh 2/12 rate is inadequate to claim robust natural-language search. Do not automatically replace the installed v0.3.1 or claim full-word knowledge beyond the archive. Next evaluate a curated source-linked topic/synonym routing table on a genuinely separate phrase panel; keep the library usable absent a hit and never generate unsupported solutions. A clean computer, network-disabled launch, actual default-viewer manual opening, trusted publisher signing and redistribution compliance remain release gates. Signing identity can affect the visible publisher; review exact subject before signing and do not purchase/enroll merely for this test.
