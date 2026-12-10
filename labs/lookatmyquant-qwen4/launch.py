"""Pinned local-only adapter for a reviewed LookAtMyQuant environment."""
import argparse
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
RUNTIME_COMMIT = "42cd33945fe88e9908b16f2dfe5f41d025f16cb0"
RUNTIME_SOURCE = "https://github.com/ShinMegamiBoson/lookatmyquant.git"
MODEL_REVISION = "1f52bb1fe448f6672f5f551c32af9628b73cdb0c"
MODEL_REPO = "shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-3.5-10.6GB"
SMOKE = "What is 17 times 23? Reply with only the integer."
EXIT_HOLD = 2

def manifest():
    lock = json.loads((HERE / "model-lock.json").read_text(encoding="utf-8"))
    if (lock["repo"], lock["revision"]) != (MODEL_REPO, MODEL_REVISION):
        raise ValueError("unexpected model lock identity")
    return lock

def check_model(path, hash_contents=True, lock=None):
    lock = manifest() if lock is None else lock
    if not path.is_dir():
        raise ValueError("use an existing local model directory, not a repository ID")
    rows = lock["files"]
    names = {row["name"] for row in rows}
    if len(names) != len(rows) or any(not n or Path(n).name != n or n in {".", "..", ".cache"} for n in names):
        raise ValueError("invalid model lock filenames")
    unexpected = sorted(x.name for x in path.iterdir() if x.name not in names and x.name != ".cache")
    if unexpected:
        raise ValueError(f"unexpected model directory contents: {', '.join(unexpected[:6])}")
    for row in rows:
        f = path / row["name"]
        if f.is_symlink() or not f.is_file() or f.stat().st_size != row["size"]:
            raise ValueError(f"missing, linked, or wrong-sized model file: {f.name}")
        if hash_contents:
            method = row["algorithm"]
            if method not in {"sha256", "git-sha1"}:
                raise ValueError("unsupported checksum in model lock")
            h = hashlib.sha256() if method == "sha256" else hashlib.sha1()
            if method == "git-sha1":
                h.update(f"blob {row['size']}\0".encode("ascii"))
            with f.open("rb") as body:
                for chunk in iter(lambda: body.read(8 << 20), b""):
                    h.update(chunk)
            if h.hexdigest() != row["digest"]:
                raise ValueError(f"model file checksum mismatch: {f.name}")
    return sum(row["size"] for row in rows)

def host_device():
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        return "mlx"
    if platform.system() == "Linux" and platform.machine() == "x86_64":
        smi = shutil.which("nvidia-smi")
        wsl_smi = Path("/usr/lib/wsl/lib/nvidia-smi")
        if not smi and wsl_smi.is_file():
            smi = str(wsl_smi)
        if smi:
            proc = subprocess.run([smi, "-L"], capture_output=True, text=True, timeout=8)
            if proc.returncode == 0 and "GPU 0:" in proc.stdout:
                return "cuda"
        raise ValueError("NVIDIA GPU is not visible to Linux/WSL; run nvidia-smi -L there first")
    if platform.system() == "Windows":
        raise ValueError("native Windows is not enabled by this runner; use existing WSL2/Linux with NVIDIA passthrough")
    raise ValueError("this runner supports Apple Silicon or NVIDIA on x86-64 Linux/WSL")

def check_runtime():
    try:
        dist = metadata.distribution("lookatmyquant")
    except metadata.PackageNotFoundError as exc:
        raise ValueError("install the pinned LookAtMyQuant runtime in this environment first") from exc
    info = json.loads(dist.read_text("direct_url.json") or "{}")
    vcs = info.get("vcs_info", {})
    if (info.get("url"), vcs.get("vcs"), vcs.get("commit_id")) != (RUNTIME_SOURCE, "git", RUNTIME_COMMIT):
        raise ValueError("runtime package's installed Git provenance does not match the pin")
    return dist.version

def child_env():
    carry = {"PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "LD_LIBRARY_PATH",
             "CUDA_VISIBLE_DEVICES", "SYSTEMROOT"}
    return {**{k: v for k, v in os.environ.items() if k in carry},
            "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
            "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1", "TRANSFORMERS_OFFLINE": "1",
            "PYTHONIOENCODING": "utf-8"}

def run_model(path, device, prompt, router, tokens, timeout):
    argv = [sys.executable, "-I", "-X", "utf8", "-m", "runtime_mlx.cli",
            "generate", str(path.resolve()), "--device", device,
            "--router-mode", router, "--max-tokens", str(tokens),
            "--temp", "0", "--stats"]
    start = time.monotonic()
    result = subprocess.run(argv, input=prompt, text=True, encoding="utf-8", errors="replace",
                            env=child_env(), cwd=HERE, capture_output=True, timeout=timeout)
    runtime_seconds = round(time.monotonic() - start, 3)
    if result.returncode != 0:
        raise ValueError(f"local runtime exited {result.returncode}: {result.stderr[-1600:].strip()}")
    if not result.stdout.strip():
        raise ValueError("local runtime returned no answer")
    return {"answer": result.stdout.strip(), "seconds": runtime_seconds,
            "runtime_stats": result.stderr.strip()[-1600:]}

def cli(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for mode in ("doctor", "verify", "smoke", "generate"):
        cmd = sub.add_parser(mode)
        cmd.add_argument("--model-dir", type=Path, required=mode != "doctor")
        if mode in {"smoke", "generate"}:
            cmd.add_argument("--router", choices=("stock", "fast"), default="stock")
            cmd.add_argument("--max-tokens", type=int, choices=range(1,513), default=64, metavar="1-512")
            cmd.add_argument("--timeout", type=int, choices=range(1,1801), default=300, metavar="1-1800")
        if mode == "generate":
            cmd.add_argument("--prompt-file", type=Path, required=True)
    a = parser.parse_args(argv)
    try:
        record = {"model": MODEL_REPO, "revision": MODEL_REVISION, "runtime_commit": RUNTIME_COMMIT}
        if a.action == "doctor":
            checks = {}
            for label, check in (("device", host_device), ("runtime", check_runtime)):
                try:
                    checks[label] = check()
                except (ValueError, OSError, subprocess.SubprocessError) as exc:
                    checks[label] = None
                    checks[label+"_hold"] = str(exc)
            if a.model_dir is None:
                checks["model_hold"] = "supply --model-dir to check file sizes"
            else:
                try:
                    checks["model_bytes"] = check_model(a.model_dir, hash_contents=False)
                except (ValueError, OSError) as exc:
                    checks["model_hold"] = str(exc)
            ready = not any(k.endswith("_hold") for k in checks)
            print(json.dumps({**record, **checks, "status": "preflight_only" if ready else "hold"}, indent=2))
            return 0 if ready else EXIT_HOLD
        if a.action == "verify":
            print(json.dumps({**record, "status": "files_verified", "bytes": check_model(a.model_dir)}, indent=2))
            return 0
        device, version = host_device(), check_runtime()
        if a.action == "generate":
            with a.prompt_file.open("rb") as p:
                prompt = p.read(16001)
            if len(prompt) > 16000 or not prompt.strip():
                raise ValueError("prompt file must be nonempty UTF-8 and at most 16,000 bytes")
            prompt = prompt.decode("utf-8")
        else:
            prompt = SMOKE
        size = check_model(a.model_dir)
        output = run_model(a.model_dir, device, prompt, a.router, a.max_tokens, a.timeout)
        passed = a.action != "smoke" or output["answer"] == "391"
        print(json.dumps({**record, "bytes": size, "device": device, "runtime_version": version,
                          "router": a.router, "status": "ok" if passed else "smoke_answer_mismatch", **output}, indent=2))
        return 0 if passed else EXIT_HOLD
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "hold", "reason": str(exc)}), file=sys.stderr)
        return EXIT_HOLD

if __name__ == "__main__":
    raise SystemExit(cli())
