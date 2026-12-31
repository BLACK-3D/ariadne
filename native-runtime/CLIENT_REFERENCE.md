# Ariadne.cpp / Blood evaluation pilot v0.1

A small C++17, model-agnostic **local client**, not a new transformer engine. It
runs one or three bounded, text-only perspectives over the same prefix using
either Ollama's native chat API or an OpenAI-compatible local server. No shell,
filesystem tools, automatic model download, scheduler, self-modification,
persistent prompt cache, or agent authority. The backend performs all
inference. This does not replace or start the existing Ariadne.

## Why Blood

The upstream project originally linked as blood.cpp is now
[llama.blood](https://github.com/Heman10x-NGU/llama.blood/tree/7accbc030a445b399b7f8cfc548fdd378aa971d1),
MIT, using [Blood](https://github.com/anomalyco/blood) plus Metal/CUDA kernels.
Its README advertises up to 3.92x on an H100 for 16 concurrent Llama 3.2 3B
agents (322.2 vs 358.4 tokens/s for one agent, 2533 vs 646.3 for 16).
That is an upstream result, not this pilot's measurement. Single-stream may
lose. Small binary size excludes model weights, GPU allocations, context,
and libraries. Shared-prefix cache reuse is an engine property; this client
only supplies a common initial prompt. The backend may serialize calls or
use different tokenization. This is not a fork and includes no upstream code.

Upstream documents experimental Windows CUDA building with Blood 0.0.28,
Git Bash, MSVC/Windows SDK/Clang and nvcc; Windows was tested upstream on RTX
4090. Inkling 2 is not supported on Windows. Do not use Windows disk prompt
caching (upstream refuses it). Newer Qwen checkpoints are not assumed to
be compatible. Start with a supported small GGUF (e.g. Llama 3.2 3B Q4_K_M)
and compare the **same hash** on both engines. Do not install or run a
third-party installer blindly: inspect pinned source, verify publisher and
hash, review native bridges and locked dependencies, isolate build and
benchmark using synthetic text. No cloud or model download by this client.

## Build and run

Linux with gcc 14 and libcurl 8.14.1 tested:
```sh
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Werror -pthread main.cpp -lcurl -o ariadne_cpp
strip ariadne_cpp
python3 test_pilot.py ./ariadne_cpp
python3 bench_mock.py ./ariadne_cpp
```

Windows (build instructions, not tested here): install an approved C++17
toolchain, CMake and libcurl >=7.85 (e.g. reviewed, pinned vcpkg dependency
curl:x64-windows). From an x64 Native Tools Developer shell, assuming vcpkg
already installed at VCPKG_ROOT:
```powershell
cmake -S . -B build -A x64 "-DCMAKE_TOOLCHAIN_FILE=$env:VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake"
cmake --build build --config Release
python test_pilot.py .\build\Release\ariadne_cpp.exe
```
No system changes or auto installs are performed. The DLLs must be on PATH
or beside the executable; use the toolchain's official deployment method.

Only when you have independently confirmed the local inference process,
its loaded model, cloud-disabled config and port (example values):
```powershell
'Explain why model weights and runtime binary sizes differ.' | .\build\Release\ariadne_cpp.exe --backend ollama --port 11445 --model your-installed-model --agents 1 --tokens 128
'Review a fictional inventory forecast.' | .\build\Release\ariadne_cpp.exe --backend openai --port 8081 --model local --agents 3 --tokens 64
```
Send only prompts you intend to disclose to that local backend. The second
example requires a separately installed/started Blood or llama.cpp server
on loopback port 8081; no live Blood service is bundled. Numeric loopback is
enforced in the client, not a guarantee that an arbitrary local service
cannot relay traffic. API endpoint is fixed, redirects and proxies disabled,
16 KiB prompt, 1 MiB response per role, up to 512 new tokens per call,
connect/deadline bounds, no retries. The result is one JSON object per role
in stable order. `transport_ok` means HTTP 200 with nonempty UTF-8, not
validated model success. `body` is the raw response as an escaped JSON
string, not executable code. Parse it for the backend-specific model text.
For three roles, suggestions are independent reports, not a plan that
executes itself. Treat output as untrusted; do not auto-apply it.

## Reproducible evidence

`test_pilot.py`: twelve loopback integration tests; single, three actually
overlapping mock requests, both API paths, exact prompt encoding, proxy
suppression, invalid args/UTF-8/oversize, HTTP errors, redirect refusal,
timeout. `benchmark.json`: raw 50 paired cold-process timings each arm at
one and three concurrent requests against the same local synthetic HTTP
server (200 measured process launches, 400 measured mock responses). The
Python reference is a matched stdlib script; this is overhead only, not a
comparison with existing Ariadne or a GPU benchmark. Binary dynamically
links libcurl and platform libraries; no Python dependency for client runtime.
`comparison-test.txt`: paired-engine comparator smoke using two **mock**
servers, not actual inference. `compare_engines.py` is an optional
operator-run paired harness for explicitly started, trusted local endpoints,
identical GGUF, quantization, context/template, decoding, and workloads.
It checks model response structure and prints all outputs and measured
end-to-end latency/aggregate tokens per second; no fabricated token counts.
Prefer isolated sequential engine measurements when two loaded models would
compete for RAM/VRAM. No TTFT measurement in this nonstreaming version.
Check token quality/parity, model config, process memory and GPU allocations
before claiming a win. Keep candidate behind a manually reviewed gate:
same model hashes and settings, no regressions on held-out math/code tasks,
and meaningful throughput or memory improvement across fresh matched runs.

## Status
Linux client compiled and mock-tested. Windows compiler + CUDA toolkit and
Blood runtime were not available in preflight; real Windows executable,
native Blood inference, local token rate, VRAM, and actual Ariadne parity
remain unverified. No live service or paused project modified.

### Measured mock results (Linux x86-64; not inference)

| Roles | C++ median | Python median | Ratio Python/C++ |
|---|---:|---:|---:|
| 1 | 21.170 ms | 139.904 ms | 6.609x |
| 3 | 23.605 ms | 129.863 ms | 5.502x |

Stripped executable: 56,136 bytes, dynamically linked. Benchmark test responses are fictional.
