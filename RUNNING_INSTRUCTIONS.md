# Running VoiceMind

## Local setup

Use Python 3.12, Node 24, and FFmpeg/FFprobe on PATH. If already approved on Ubuntu, the system media tools can be installed with `sudo apt-get install ffmpeg`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --prefix frontend
npm run build --prefix frontend
```

Install the two pinned model artifacts when ready. The download needs about 211 MB for weights. After setup, inference runs offline.

```bash
HF_HOME="$PWD/.cache/hf" python scripts/get_models.py
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Open [VoiceMind](http://127.0.0.1:8000), then use the Guide in the sidebar. The API is on the same origin and its OpenAPI reference is at [localhost/docs](http://127.0.0.1:8000/docs). Run a single Uvicorn worker. The service creates its SQLite schema at startup. Set `VOICEMIND_DATA` and `VOICEMIND_MODELS` to override the default local directories.

## Tests and experiments

```bash
python -m pip install pytest httpx
python -m pytest -q
npm run check --prefix frontend
npm run build --prefix frontend
python -m experiments.dsp
python evaluation/fetch_fleurs.py
python -m evaluation.run
python -m experiments.chunks
python -m scripts.browser_smoke --base http://127.0.0.1:8000
```

The browser check requires Chromium or Chrome and uses a temporary browser profile and fake microphone. Run it against a disposable VoiceMind data directory if you want to keep the regular library free of demo results. It writes screenshots under `docs/screenshots/`. DSP and evaluation outputs go under ignored `data/`.

## Docker Compose

```bash
docker compose config -q
docker compose up --build
```

Provision models first using the local setup command. Compose mounts them read-only, publishes localhost port 8000, and stores media and SQLite data in a named volume. Stop the local Uvicorn process before using that port with Compose.

## Troubleshooting

- **Microphone permission denied.** Open localhost or HTTPS, enable microphone access in the browser, and choose a working input device. You can also upload a recording made elsewhere.
- **Model unavailable.** Verify that the model setup command completed and the dashboard sees the expected assets. If configured, point `VOICEMIND_MODELS` at the directory containing both models and restart the service.
- **Unsupported media.** Verify that a real audio track is present and its decoded duration is 15 minutes or less. Try converting a trusted input to WAV with `ffmpeg -i input.mp4 -vn -c:a pcm_s16le output.wav`.
- **Port already in use.** Start Uvicorn with another port and open the corresponding localhost URL.
