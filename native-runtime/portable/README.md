# Field Edition portable packaging pilot

The goal is one click for offline knowledge, and one download including all approved dependencies and the local model. This candidate uses the already tested Blood native GPU binaries and embeds 16 original dated reference cards in the desktop executable. No model or network is needed to search or read them; no generative answer is invented when no card matches.

## Build a local Windows payload

Use the pinned working Blood server, client, matching libcurl DLL, Qwen GGUF, Roslyn compiler and generated icon from the [prior desktop build](../desktop/README.md). Build from reviewed source in a disposable output folder; the build script refuses existing output directories and checks all four runtime/model digests before and after copying them.

```powershell
.\Build-Portable.ps1 -DesktopSource ..\desktop\AriadneDesktop.cs `
  -Compiler '<installed Roslyn csc.exe>' -Icon '<generated Ariadne.ico>' `
  -Server '<verified llama-blood-server.exe>' -Client '<verified ariadne_cpp.exe>' `
  -CurlDll '<verified libcurl-x64.dll>' -Model '<verified Qwen3-4B-Q4_K_M.gguf>' `
  -OutputDir '<new local Field Edition folder>'
```

For a single portable ZIP (and plain-text handbook readable without Ariadne), run `./Pack-Portable.ps1 -PayloadDir '<new local Field Edition folder>' -ZipPath '<new local archive.zip>'`. The script verifies the input manifest, archives only the expected files and rehashes the stored entries. Extract the entire ZIP to a new folder before opening Ariadne. Keep its checksum separately.

The existing shell is transformed with narrowly scoped exact source substitutions for relocatable paths and the library button. Review the generated source in `build-source/`; no permissions, tool adapters or hidden execution added. Payload: `Ariadne.exe`, `runtime/`, `models/`, plain-text `OPEN-ME.txt`, cards JSON, SHA-256 manifest. Double-click the root exe to open the searchable offline Knowledge Vault immediately. Select **Local AI / Council** only when wanted; it checks that the optional runtime and model exist, then opens a separate chat dialog. The model starts on Send, not on opening the library. `Ariadne.exe --library` opens the strict reference-only mode with no AI launcher.

Tests: run `Ariadne.exe --vault-self-test` without a GPU model process and check the generated JSON. The embedded library search supports deterministic word matching, subject filtering, bounded inputs, no-result behavior, source and safety boundaries. `Ariadne.exe --self-test` exercises the actual local model if compatible GPU/driver is present and loopback port 11891 is unused; it starts/stops only its own children. Do not test while another Ariadne chat is using the port.

The current payload remains a **local Windows x64 evaluation package**, not a signed clean-machine installer or public all-in-one release. Windows' .NET Framework/WPF and tested NVIDIA driver are in the OS; clean-machine redistributable dependencies, CPU fallback, Arm/macOS builds, cross-device or offline-network trials, and redistribution permissions remain gates. No model binaries or large copyrighted source documents are committed to Git. The 4B model alone exceeds the per-asset GitHub Releases size limit. See [product specification](../FIELD_EDITION.md).

## Corpus provenance

`cards.json` contains authored, concise source-linked cards, not scraped source text. `Reviewed` is the source-check date; it is not a clinical or engineering approval. Each card explicitly states scope/limits. The library is a preview and does not replace qualified expertise or official local emergency guidance. User-provided data is not indexed, no connection is required, and source URLs are plain text for later verification. The broader knowledge-base archive, citation-grounded AI, calculators, maps and pack installer are future phases.
