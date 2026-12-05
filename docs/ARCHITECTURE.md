# Architecture

FastAPI serves the versioned API and the Vite production bundle from one origin. The application groups work into media handling, provider adapters, the job queue, local persistence, and browser workspaces. Browser uploads and preview requests use the HTTP API. Audio files use opaque UUID keys in a project-local directory, while SQLite stores searchable metadata and processing outcomes.

```mermaid
erDiagram
    AUDIO o|--o{ AUDIO : derives
    AUDIO o|--o{ JOBS : supplies
    AUDIO {
        text id PK
        text parent_id FK
        text title
        json metadata
        text created
    }
    JOBS {
        text id PK
        text audio_id FK
        text operation
        text status
        json result
        text error
        text created
        int elapsed_ms
    }
```

Transcript segments, edits, generated speech metadata, VAD intervals, and processed media references are nested typed results. Audio file assets and WAV synthesis outputs live on disk. Evaluation uses a versioned external manifest and local JSON report. Each job retains its operation settings where used by its result. A restarted process marks unfinished jobs failed. The worker runs heavy requests off the event loop and caps the admitted queue at eight jobs.

Preview playback uses a mono WAV derivative and supports HTTP byte ranges. Whisper processes a separately decoded 16 kHz PCM array. A trimmed derivative carries its accumulated offset so exports restore the original timeline. The transcript editor keeps model output alongside saved edits. TXT is plain text, JSON preserves structure, and SRT/VTT retain cue timing.

The model registry resolves trusted local paths. The ASR and TTS adapters lazily load the approved models inside a shared lock. One worker limits CPU contention. Model sessions stay warm while the service runs. The localhost deployment uses same-origin requests and validated loopback hosts.
