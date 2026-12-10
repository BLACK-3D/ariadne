# Qwen4 LookAtMyQuant local runner

A standalone Ariadne companion, not a replacement for its existing Ollama model. This runs the exact mobile split from the shared Threads post using the original LookAtMyQuant runtime, not a GGUF or an Ollama import. It does not launch a server, install packages, download weights, write prompts to disk, switch Ariadne providers, or use cloud inference. No vendor code or model weights are bundled.

## Start locally

Use Apple Silicon macOS, or NVIDIA on x86-64 Linux. For Windows, try an **existing WSL2** Linux distribution with a visible NVIDIA GPU; this kit deliberately rejects native Windows and does not change Windows features or drivers. In WSL, start by checking `nvidia-smi -L`. Host checks do not prove that PyTorch or the model will initialize. Keep the model on a fast local SSD, preferably inside the WSL filesystem on Windows.

From this directory:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -B launch.py doctor
```

The first doctor will report that runtime and weights are missing. Read the upstream code and dependencies before installing. Use **one** of the following in this separate environment; they explicitly execute third-party build code, and transitive dependencies are not fully locked:

```sh
# Apple Silicon only
python -m pip install 'lookatmyquant @ git+https://github.com/ShinMegamiBoson/lookatmyquant.git@42cd33945fe88e9908b16f2dfe5f41d025f16cb0'
# NVIDIA on x86-64 Linux / WSL2 only
python -m pip install 'lookatmyquant[cuda] @ git+https://github.com/ShinMegamiBoson/lookatmyquant.git@42cd33945fe88e9908b16f2dfe5f41d025f16cb0'
```

Allow at least 25 GB of free disk for weights and download overhead, plus space for the Python/CUDA environment. The next command explicitly downloads the public model snapshot. Use a fresh folder, not Ariadne's checkout or Ollama model store:

```sh
hf download shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-3.5-10.6GB \
  --revision 1f52bb1fe448f6672f5f551c32af9628b73cdb0c \
  --local-dir "$HOME/lamq-qwen4-3.5"
python -B launch.py doctor --model-dir "$HOME/lamq-qwen4-3.5"
python -B launch.py verify --model-dir "$HOME/lamq-qwen4-3.5"
python -B launch.py smoke --model-dir "$HOME/lamq-qwen4-3.5"
```

Run a local text prompt after the smoke test returns `391`:

```sh
printf 'Explain the difference between RAM and SSD storage.' > prompt.txt
python -B launch.py generate --model-dir "$HOME/lamq-qwen4-3.5" --prompt-file prompt.txt
```

The runner checks hashes before inference and supplies an absolute local path plus offline library flags. This is not an OS network sandbox. For sensitive prompts, enforce outbound blocking at the OS level and only use a reviewed installation. Checksum passes prove artifact identity, not safety. Use a read-only model directory or ensure nothing can edit it while running. Wall time in the returned JSON covers the generation subprocess including startup/loading, not the prior integrity scan. Upstream may report throughput in the stats; don't confuse it with end-to-end time. Nothing periodically retries or activates itself.

## Provenance and limits

- [Shared Threads post](https://www.threads.com/@simplifyinai/post/DgwFrMXEdJ8)
- [Pinned upstream runtime](https://github.com/ShinMegamiBoson/lookatmyquant/tree/42cd33945fe88e9908b16f2dfe5f41d025f16cb0)
- [Pinned model card and files](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-3.5-10.6GB/tree/1f52bb1fe448f6672f5f551c32af9628b73cdb0c). Lockfile binds 140 files totaling 18,557,080,459 bytes; SHA-256 for large objects and Git blob hashes for the others. Model card quotes 3.5 GB peak RAM for its setup, not a Windows system or GPU memory guarantee. The author reports 85.17% stock and 74.90% fast on 263 questions. This kit defaults to stock. Those figures were not independently reproduced.
- `python -B -m unittest -v` exercises file integrity, refusal paths, subprocess argument/environment plumbing and the smoke decision using fixtures. Live CUDA/MLX inference is a separate acceptance test, not implied by these unit tests.
