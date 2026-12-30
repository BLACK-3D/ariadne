# Ariadne Productions v0.2.0
Local-first, original short-form media wing; standalone and deliberately isolated from Ariadne's protected runtime. The examples are fictional educational illustrations, not live game stats or recycled footage.

## Roles
- Research/editorial: select original ideas, verify numerical claims and record sources/rights; no fabricated earnings or identity.
- Script/storyboard: create structured scene briefs (see examples).
- Render: local Pillow graphics, Kokoro neural narration and FFmpeg encoding, captions and H.264/AAC MP4. No music, third-party footage or licensed material assumed.
- QA: independently recompute claims, check visuals, audio levels, full decoding, dimensions, duration, and manifest hashes. Review captions and voice quality before external use.
- Distribution: disabled by default. Only the expressly authorized channel ID, explicit visibility and exact rendered bytes may pass the publishing gate. Duplicate/ambiguous attempts need read-only reconciliation; no automatic retry or channel switching.
- Learning: collect actual YouTube Studio metrics after publication; record production time, average view duration, retention and eligible metrics, compare by topic rather than raw views; never invent counts or optimize using a single viral post.

## Setup
Python 3.12 recommended, Pillow, FFmpeg/ffprobe, and fonts. No subscription or cloud inference is needed. The default CLI now requires a locally installed neural narrator and fails closed rather than silently returning to robotic narration. The separate upload workflow and existing API remain unchanged.

```
python -m venv .venv
# Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-voice.txt
python prepare_voice_model.py models
python production.py render examples/01-dps.json --voice-model-dir models/kokoro-multi-lang-v1_0
python -m unittest discover -s tests -v
```

[Hexgrad Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) weights Apache 2.0, [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) Apache 2.0, audited full precision v1.0 stock voices. No voice cloning, no private input transferred. One-time model archive ~334 MiB; CPU inference. The setup helper checks exact archive and model-file SHA-256 before loading; if a release changes, stop and re-review. Tested Linux Python 3.12; Windows support is documented by sherpa, not live-tested by us.

Voice default: **heart** (developer model-card grade A), selected from same-text auditions. Other allowed presets: bella, michael, fenrir, puck via `--voice`. `--voice-speed 0.97` controls pace, and `ARIADNE_VOICE_MODEL_DIR` supplies a configured path. Full precision CPU synthesis, consistent pronunciation lexicon, mono 48 kHz, EBU loudness target -16 LUFS/true peak -2 dB. Write narration with spelled-out numbers and unfamiliar terms phonetically where needed; independently transcribe and review new scripts before publishing. Production pins Sherpa 1.13.8 with its English phoneme fallback (2.0.4 skipped some common words); the model and stock voice are unchanged. Unusual technical terms still require review.

Each job creates a new directory with PNGs, voice/scene renders, SRT captions re-timed from actual generated audio, MP4, exact brief and manifest (including voice/model file hashes). Existing output directories are not overwritten. Legacy comparison only: `python production.py render examples/01-dps.json --legacy-voice` (requires FFmpeg with libflite; leave ARIADNE_VOICE_MODEL_DIR unset). The Python render API without a narrator preserves previous behavior for compatibility. External publishing still disabled until verified channel and exact authorization.

## Publishing
Create a separate branded YouTube channel or explicitly select an existing one. Set up OAuth via the official instructions at https://developers.google.com/youtube/data/guides/uploading_a_video. Use both channel-read and upload scopes, with a user-approved OAuth grant. Copy config.example.json to a private local config, specify the confirmed channel ID and visibility (private for initial verification) and token path. OAuth tokens must not be shipped with code or examples.
```
python -m pip install google-api-python-client google-auth
python production.py upload out/01-dps-is-not-damage --config local-config.json
```
Never enable public mode just for a test. Live integration has NOT been tested, no account token or channel is configured, and no upload has occurred. The local publisher retains an exclusive pending marker even after an insert returns a video ID. A separate read-only videos.list must confirm exact ID, channel, visibility, processing success and processed upload status before recording REMOTE_VERIFIED. If the result is PROCESSING, use the reconcile command below after waiting; it never inserts a second video. If the insert returned no ID, a mismatch occurs or both pending and receipt remain, reconcile manually in Studio without re-uploading. Existing v0.1 receipts are not proven by this change. Review YouTube's platform monetization and copyright rules: https://support.google.com/youtube/answer/1311392.

## Learning loop
Use `python analytics.py studio_metrics.csv` for comparable seven-day snapshots with columns `video_id,topic,days_since_publish,engaged_views,average_view_seconds,duration_seconds`. A topic requires at least five distinct videos and 500 engaged views before comparison. The reported mean is a per-video average (replays can exceed 100%); it is descriptive, not a causal estimate. No promotion or monetization claim from this check.

## Private pilot and publisher verification (v0.1.1)
Start in YouTube Studio with one explicitly private upload on the confirmed branded channel; inspect mobile crop and audio, add/check the full narration SRT manually, verify remote channel and visibility and processing state, then release only to the intended channel under owner authorization. The uploader does **not** transmit the SRT: captions displayed in the MP4 are abbreviated scene captions and the SRT is a separate timed narration track. The receipt explicitly records srt_uploaded=false. It is not a quality or rights certification; manual editorial checks remain required.
```
python production.py reconcile out/01-dps-is-not-damage --config local-config.json
```
Use the same channel and visibility as the original attempt. No blanket public publishing, scope expansion, new account, or OAuth token grants are made by this code. For ongoing API use, independent channel validation and durable authorization are required. Google removed the private-only restriction for unverified API projects on Nov. 2, 2026; explicit privacy is still essential. [YouTube video readback](https://developers.google.com/youtube/data/reference/rest/v3/videos/list), [status fields](https://developers.google.com/youtube/data/reference/rest/v3/videos), [current audit policy](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits), [OAuth token expiry](https://developers.google.com/identity/protocols/oauth2#expiration). Studio role access does not automatically grant API authority. Test apps may have short-lived refresh tokens.

All 37 local tests cover original artifacts, math, analytics, upload gates, mock remote verification and ambiguous insert lifecycle. No real upload or authentication was attempted by these tests.
