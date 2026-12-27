# Ariadne Productions v0.1
Local-first, original short-form media wing; standalone and deliberately isolated from Ariadne's protected runtime. The examples are fictional educational illustrations, not live game stats or recycled footage.

## Roles
- Research/editorial: select original ideas, verify numerical claims and record sources/rights; no fabricated earnings or identity.
- Script/storyboard: create structured scene briefs (see examples).
- Render: local Pillow graphics, FFmpeg speech synthesis/encoding, captions and H.264/AAC MP4. No music, third-party footage or licensed material assumed.
- QA: independently recompute claims, check visuals, audio levels, full decoding, dimensions, duration, and manifest hashes. Review captions and voice quality before external use.
- Distribution: disabled by default. Only the expressly authorized channel ID, explicit visibility and exact rendered bytes may pass the publishing gate. Duplicate/ambiguous attempts need reconciliation in Studio; no automatic retry or channel switching.
- Learning: collect actual YouTube Studio metrics after publication; record production time, average view duration, retention and eligible metrics, compare by topic rather than raw views; never invent counts or optimize using a single viral post.

## Setup
Python 3.10+, Pillow, FFmpeg/ffprobe with libflite, fonts. For optional live upload, Google official API client packages and per-channel OAuth token with youtube.upload plus youtube.readonly scopes. The token must remain outside GitHub. No live connection is necessary to render.
```
python -m pip install Pillow
python production.py render examples/01-dps.json
python production.py render examples/02-probability.json
python -m unittest discover -s tests -v
```
Each job creates a new directory containing PNGs, individual voice/scene renders, SRT captions, video, exact brief and manifest. Existing output directories are not overwritten. Cloud Linux was tested; Windows needs a build of FFmpeg containing flite and fonts.

## Publishing
Create a separate branded YouTube channel or explicitly select an existing one. Set up OAuth via the official instructions at https://developers.google.com/youtube/data/guides/uploading_a_video. Use both channel-read and upload scopes, with a user-approved OAuth grant. Copy config.example.json to a private local config, specify the confirmed channel ID and visibility (private for initial verification) and token path. OAuth tokens must not be shipped with code or examples.
```
python -m pip install google-api-python-client google-auth
python production.py upload out/01-dps-is-not-damage --config local-config.json
```
Never enable public mode just for a test. Live integration has NOT been tested, no account token or channel is configured, and no upload has occurred. The local publisher preserves pending markers on errors; verify response/video state via Studio before reconciliation. Review YouTube's platform monetization and copyright rules: https://support.google.com/youtube/answer/1311392.

## Learning loop
Use `python analytics.py studio_metrics.csv` for comparable seven-day snapshots with columns `video_id,topic,days_since_publish,engaged_views,average_view_seconds,duration_seconds`. A topic requires at least five distinct videos and 500 engaged views before comparison. The reported mean is a per-video average (replays can exceed 100%); it is descriptive, not a causal estimate. No promotion or monetization claim from this check.
