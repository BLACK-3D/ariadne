# Ariadne Field Essentials v0.3 — one-click offline knowledge

**v0.3.1 update:** See [troubleshooting and validated repairs](TROUBLESHOOTING.md). New compact ZIP 1,691,826,556 bytes with verified hashes and reversible shortcut. The v0.3 report below records its original packages and test results; this branch changes the compact prompt handling and structured record tool.

**Local evaluation build, 2026-12-31. Public distribution not yet approved.** The default icon opens the searchable library; CPU model startup is deliberate. The existing Blood GPU desktop and prior Field Edition are unchanged. No background agent, network account, automated actions, or self-modification.

## Two measured packages

| | Compact (recommended; decimal target) | Extended full-text package |
|---|---:|---:|
| ZIP bytes | **1,691,820,739** | 2,074,512,122 |
| Decimal GB / GiB | 1.692 GB / 1.576 GiB | 2.075 GB / 1.932 GiB |
| Directory payload bytes before manifest | 1,776,651,657 | 2,148,240,629 |
| Wikipedia catalog articles | 285,214 | 290,034 |
| Article edition | Abbreviated, no pictures | Full text, no pictures |
| Local optional CPU model | Qwen2.5 1.5B Q4_K_M | Qwen2.5 1.5B Q3_K_M |
| 30 authored cards + 6 preserved source PDFs | Yes | Yes |
| ZIP payload entry hashes checked | 46 | 46 |
| SHA-256 | c95e51a64c76f9e5b5359ccf7393261340e482092a2b260609ce3430bb93cb5b | 9e8a81fe47ccd4e27350a0ad070a45813340ed3e4f44aae5595d170e29b67584 |

Both fit [GitHub's per-release-asset limit](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) of under 2 GiB; only compact meets the stronger decimal 2,000,000,000-byte target. Compact is about 32.5% smaller than v0.1 (2,505,565,889 bytes) while vastly expanding the knowledge library. Full is 17.2% smaller than v0.1 but misses the decimal target by 74,512,122 bytes. Compressed ZIP retains already-compressed ZIM unchanged and uses .NET optimal ZIP compression on other payloads; excludes build tools, duplicate weights, test output and input ZIPs. No loss of article text within the specific mini/full ZIM editions; mini intrinsically has shorter articles.

## Verified behavior

- 30 source-linked original cards; 26/26 checks both variants. Search is deterministic with no AI process. Starter card load ~49 ms on existing Windows workstation, not measured full cold click-to-usable time.
- Complete September 2026 Simple English Wikipedia ZIM files from [Kiwix](https://download.kiwix.org/zim/wikipedia/), matching complete publisher SHA-256 and actual local OPDS catalog metadata. Actual title search, plain-text article display, ten known topic searches, no-result query, path traversal rejection, markup stripping and six PDF hashes passed (20/20 each). First archive query including runtime hash verification: compact ~1.89s, full ~3.42s. Subsequent nine topic search + read tests ~3.2–11.8ms on this PC. These are sample timings, not release p95. Title search only, not indexed full-text search or AI RAG.
- Official documents: FEMA Are You Ready, hazard sheets, winter storm and caregiver preparedness; NIST metric conversion card; USGS water-cycle diagram. Original PDF files, sources and SHA-256 in asset-lock. USDA soil PDF returned access refusal; not included. Source review and practical boundaries on 30 cards; encyclopedia is not curated expert emergency doctrine. PDF signatures and digests checked; no claim of complete active-content audit or public redistribution clearance.
- Extracted the exact compact ZIP into a fresh location containing spaces, verified all 46 payload hashes, retested 26/26 and 20/20. Separate copy omitted model and CPU folders and passed 26/26 and 20/20 again. Total 184 vault/archive check instances across the four runs. Verified a new one-click shortcut locally. Extraction took 4.635s on this machine, not clean-room performance. Neither test required GPU inference.
- Native C++ client CPU integration returns one and three advisory-role response shapes and cleans up owned loopback processes, verified for both. Original exact identifier was not returned in either integrated smoke test. This is **transport pass, semantic failure**, not a quality certification.

## Model screening

Same CPU b13707 engine, four threads, 2,048 context, no GPU layers, one slot, reasoning off, temperature 0; 12 invented source-reference/absent/conflict/injection fixtures with exact normalized response check. Qwen3-0.6B Q4: **3/12**; Qwen2.5-1.5B Q2: **5/12**; Q3 and Q4: **10/12** each; Qwen3-4B Q4 existing reference: **10/12**. Q3/Q4 passed the single quoted-injection case but failed both conflict checks; 4B failed one conflict and quoted injection. This small toy panel is not a general evaluation. No model qualified to write field instructions. Default references display original source text and no model. Optional AI Lab asks for explicit acknowledgement of experimental status; never send retrieved articles or documents to it automatically. No shell/tools/authority. Maintain distinct Blood GPU option in the preceding branch.

## Build and replay

Use verified pinned inputs in [asset-lock.json](asset-lock.json). Download from publisher URLs, never run an installer from a random mirror. For input root structure: `llama-cpu/` is the extracted b13707 CPU ZIP (official attestation in lock), `kiwix/` the extracted Kiwix 4.0.0 tools ZIP, `downloads/` the archive renamed to the lock's specified archiveSource and model source filename, `manuals/` the six exact PDF files. PriorRuntime contains the verified native client and libcurl DLL from the previous branch; compiler and icon inputs are the previously verified Roslyn compiler and project icon. Verify all upstream and locked file digests before copying.

```powershell
.\Build-Essentials.ps1 -Variant mini -InputRoot '<verified-inputs>' -Compiler '<Roslyn csc.exe>' -Icon '<Ariadne.ico>' -PriorRuntime '<verified-native-client-folder>' -OutputDir '<new-folder>'
.\Pack-Essentials.ps1 -PayloadDir '<new-folder>' -ZipPath '<new-archive.zip>'
```

Use `full` to build full-text package. Build script checks no existing destination, hashes all inputs and outputs, emits payload manifest, and builds read-only library. Pack script verifies every input and all stored entries, reports both size limits, refuses overwrite. User extracts ZIP then opens Ariadne.exe. Strict `--library` mode omits AI Lab; `--vault-self-test`, `--archive-self-test`, `--self-test` return separate receipts. CPU benchmark replay via Benchmark-Model.ps1 with verified runtime and model; test exact outputs not merely exit status. Test artifacts are not included in ZIP.

[Raw verification receipt](receipts/validation-20261231.json) · [fresh extraction and no-model receipt](receipts/install-20261231.json) · [third-party provenance](THIRD-PARTY-NOTICES.txt).

## Public release gates, not completed

1. The local Windows machine had no current-user code-signing cert with private key; Windows Sandbox executable was absent and administrative feature query could not run. No cert created, no trust modifications, no operating-system feature/network changes, no paid hosting. To sign, obtain owner-approved publicly trusted signing service/certificate; use [Authenticode signing](https://learn.microsoft.com/powershell/module/microsoft.powershell.security/set-authenticodesignature?view=powershell-7.5), verify chain/signature, regenerate manifest after signing, rebuild and rehash archive. Self-signed certificate isn't a publicly trusted release.
2. Licensing: [Kiwix Tools GPLv3 or later](https://github.com/kiwix/kiwix-tools#license), separate unmodified executable calls over owned localhost. Before public distribution provide corresponding source and required dependencies/build instructions and notices for exact upstream release, verify ICU and transitive licenses. Keep Qwen [Apache 2.0 model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/9a67271e685adc64b524e200885c9c726227a5c3) license/notice, llama.cpp MIT and LLVM notice, curl notices; preserve exact [Wikimedia terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use#7._Licensing_of_Content) and article contributors/attribution. Review individual government document imagery/third-party terms. Local evaluation ZIP not a cleared redistribution package.
3. Clean-machine acceptance on standard-user Windows x64 with no compiler, installed inference runtime or discrete GPU, and networking disabled at OS boundary in disposable environment. Test single archive, SSD and exFAT USB, cold time from icon to usable library and typical query p95 with >=30 cold starts/100 mixed queries, verify both reference-only and CPU model, corrupted/missing model/damaged archive, no outbound requests, no account, no unsafe script execution. Model-free same-PC test already passes, but not proof of clean machine or network-disabled operation. Verify accessibility and local PDF reader prerequisites. Never change the user's active PC firewall or network for this test.
4. Once signed and independently tested, use GitHub Releases to upload the exact qualifying ZIP and detached checksum, corresponding source/notices, release notes and reproducible build/acceptance receipts. Compact and full actual size fit. Do not upload the current unsigned evaluation packages as public production releases; no claim of automated hosting or public download today.
