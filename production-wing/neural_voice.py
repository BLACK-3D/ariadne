"""Offline narrator for Ariadne. No automatic downloads, no network, no cloning."""
from __future__ import annotations

import hashlib
import math
import subprocess
import tempfile
import wave
from pathlib import Path

VOICES = {"heart": 3, "bella": 2, "michael": 16, "fenrir": 14, "puck": 18}
MODEL_FILES = ("model.onnx", "voices.bin", "tokens.txt", "lexicon-us-en.txt")
MODEL_SHA256 = {
    "model.onnx": "b40f62b166ac8164b0627ef48a0b358eda0985e272fb03ef5252e7206305da11",
    "voices.bin": "1c5a5b983d3d50d8586d437a51f3faa2da7919ce76a013c081e65671a3447c29",
    "tokens.txt": "6ebb6bb288f20f3ae8d004d3c2ca27697da27c037d75e81a60e2a6a663f95425",
    "lexicon-us-en.txt": "7daaab53a181be9885b853a8582bf1838186317e5dadacbcef9c426d6fa0da14",
}
PHONEME_SHA256 = "e9c56f8c7cc79f16b1a2dc482074ed777e5b881da2a215a6f99630284dc4b3b8"
DEFAULT_VOICE = "heart"
DEFAULT_SPEED = 0.97

def digest(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def tree_digest(path):
    root=Path(path); h=hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError("symlink in phoneme data")
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode()+b"\0"+bytes.fromhex(digest(p)))
    return h.hexdigest()

def check_voice(voice, speed, threads):
    if voice not in VOICES:
        raise ValueError(f"unknown stock voice: {voice}; choose {', '.join(VOICES)}")
    if not math.isfinite(speed) or not 0.8 <= speed <= 1.2:
        raise ValueError("speed must be 0.8–1.2")
    if not isinstance(threads,int) or not 1 <= threads <= 8:
        raise ValueError("threads must be 1–8")

def check_model(root):
    p = Path(root).resolve()
    for f in MODEL_FILES:
        if not (p/f).is_file():
            raise FileNotFoundError(f"required local model file missing: {f}")
    if not (p/"espeak-ng-data").is_dir():
        raise FileNotFoundError("required local phoneme data missing")
    return p

class NeuralNarrator:
    def __init__(self, model_dir, voice=DEFAULT_VOICE, speed=DEFAULT_SPEED, threads=2):
        check_voice(voice,speed,threads)
        self.root=check_model(model_dir)
        import sherpa_onnx as sherpa
        if sherpa.__version__ != "1.13.8":
            raise RuntimeError("use pinned sherpa-onnx 1.13.8: v2 lexicon-only frontend can omit words")
        self.sherpa=sherpa
        self.voice=voice
        self.speed=speed
        p=self.root
        self.hashes={f:digest(p/f) for f in MODEL_FILES}
        self.phoneme_hash=tree_digest(p/'espeak-ng-data')
        if self.hashes != MODEL_SHA256 or self.phoneme_hash != PHONEME_SHA256:
            raise ValueError('local model files do not match the reviewed Kokoro v1.0 snapshot')
        kokoro=sherpa.OfflineTtsKokoroModelConfig(
            model=str(p/"model.onnx"), voices=str(p/"voices.bin"),
            tokens=str(p/"tokens.txt"), lexicon=str(p/"lexicon-us-en.txt"),
            data_dir=str(p/"espeak-ng-data"),lang="en-us")
        config=sherpa.OfflineTtsConfig(model=sherpa.OfflineTtsModelConfig(
            kokoro=kokoro, num_threads=threads, provider="cpu", debug=False),
            max_num_sentences=1, silence_scale=0.4)
        if not config.validate():
            raise ValueError("Kokoro configuration failed validation")
        self.tts=sherpa.OfflineTts(config)
        if self.tts.num_speakers <= max(VOICES.values()):
            raise ValueError("wrong Kokoro model; expected v1.0 multi-language stock voices")
    def provenance(self):
        return {"engine":"Kokoro-82M v1.0 full precision via sherpa-onnx",
                "runtime":self.sherpa.__version__, "stock_voice":self.voice,
                "speaker_id":VOICES[self.voice],"speed":self.speed,
                "model_files_sha256":self.hashes, "phoneme_data_sha256":self.phoneme_hash,
                "postprocess":"mono PCM48k, loudnorm I=-16 LUFS TP=-2 dB LRA=7"}
    def synthesize(self, text, output, *, voice=None, speed=None):
        voice=self.voice if voice is None else voice
        speed=self.speed if speed is None else speed
        check_voice(voice,speed,threads=2)
        if not isinstance(text,str) or not 1<=len(text.strip())<=1000:
            raise ValueError("narration must be 1–1000 nonblank characters")
        output=Path(output)
        if output.exists():
            raise FileExistsError(output)
        import numpy as np
        audio=self.tts.generate(text, sid=VOICES[voice], speed=speed)
        samples=np.asarray(audio.samples,dtype=np.float32)
        if (samples.ndim!=1 or not np.isfinite(samples).all() or
                audio.sample_rate <= 0 or len(samples)<audio.sample_rate/10 or
                len(samples)>audio.sample_rate*90 or np.max(np.abs(samples))<1e-4):
            raise ValueError("invalid synthesized narration")
        # Prevent pre-normalization clipping. Floating-point numbers delivered by TTS
        # are scaled only when necessary for lossless int16 representation.
        samples=samples/max(1.,float(np.max(np.abs(samples))))
        with tempfile.TemporaryDirectory(dir=output.parent) as temp:
            raw=Path(temp)/"raw.wav"
            with wave.open(str(raw),"wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(audio.sample_rate)
                w.writeframes(np.rint(samples*32767).astype("<i2").tobytes())
            normalized=Path(temp)/"normalized.wav"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(raw),
                "-af","loudnorm=I=-16:TP=-2:LRA=7","-ac","1","-ar","48000",
                "-c:a","pcm_s16le",str(normalized)],check=True)
            with wave.open(str(normalized),"rb") as w:
                if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,48000) or w.getnframes()==0:
                    raise ValueError("invalid normalized narration")
            normalized.replace(output)
