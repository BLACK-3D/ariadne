# Ariadne Desktop · native pilot

The Windows desktop shell is a thin compiled WPF interface on top of the existing native C++ client and Blood server. Open the app once; the first message starts a verified local engine. Chat is one advisory perspective; Council is three. Stop engine or close the app to stop owned children. No prompt is persisted by the shell. No tool execution, mission scheduling, memory indexing, credential access or permission self-modification.

## Layout expected by v0.1
```
<parent>/
  Ariadne-Blood-Upstream/llama-blood-server.exe
  Ariadne-Blood-Toolchain/
    models/Qwen3-4B-Q4_K_M.gguf
    ariadne-cpp-win-x64/ariadne_cpp.exe
    ariadne-cpp-win-x64/libcurl-x64.dll
    Ariadne-Desktop/Ariadne.exe
```
The UI verifies SHA-256 digests explicitly; rebuilds require independent requalification and matching pins, never skip the gate. It fails closed if port 11891 is in use or listener PID/address is not the process it started. Neither a Windows bind check nor a job-object boundary is a sandbox against arbitrary same-user code. The engine APIs bind 127.0.0.1 only, no persistent KV cache. The Windows job terminates the app's child processes on closure. In memory, at most six prior entries within a bounded prompt; no background work.

Build this frontend with installed Microsoft Roslyn C# compiler, .NET Framework 4.x WPF assemblies, System.Xaml and System.Web.Extensions references; use `/target:winexe /platform:x64 /optimize+ /warnaserror+ /win32icon:Ariadne.ico`. Generate the original icon using `python make_icon.py`. No separate Python process, local web UI, browser, telemetry client or npm environment is used at runtime. Use verified binaries under the layout above; do not download unpinned executables.

Run `Ariadne.exe --self-test` in a disposable instance; it creates a synthetic test receipt, verifies one and three response shapes, kills its own engine. Test on the actual desktop performed; visible Chat, Council, New conversation, Ask Ariadne, Send, Copy last and Stop engine. No long-duration/end-to-end quality or production hardening. The test confirms transport and lifecycle smoke, not semantic correctness or security certification.

Model routing remains independent of the UI. The Blood candidate won a little on high concurrent decode but lost at 1–3 roles and total warm-workload estimates on the test GPU; do not replace an existing core or infer that a small binary means small model memory. Future work must preserve an externally enforced policy/lease/approval/audit/verification control plane; adversarial tests, independent review, and release gates precede authority expansion. This app has none.

## Verified provenance
See adjacent native-runtime/receipts. Windows Ariadne.exe 47,104 bytes SHA-256 `f30c28e429c3d0be666cad895a8580e359936655ecbe2c5c7024e77c004272a6`; source SHA-256 `0ec052c74d9a2b539c592a3db0e1623212ce9874b38e106110b7189a63cdab09`; original icon SHA-256 `0039c3036f2d3c3d7f9dc826137e8eb7a34196adc18e4bb0f78d6cc3983f20fe`. Initial deliberate fail-closed integrity check denied a mistyped DLL hash; corrected only after rehashing the official DLL. Final selftest passed 1 + 3 roles and verified no listener after stop. The compiled app is staged locally; source and receipts only are published, no model weights or personal files.
