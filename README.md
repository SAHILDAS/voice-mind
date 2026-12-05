# VoiceMind

VoiceMind is a local speech intelligence studio for Project 08/25 of the 90-Day AI Engineering Challenge. It addresses a common media workflow: turning an audio or video recording into an editable, timestamped transcript and accessible subtitles, or turning text into downloadable speech.

## What you can do

- Upload audio or MP4 video, extract its audio, or record a microphone sample and preview it.
- Inspect metadata and waveforms, detect speech activity, and create processed copies with six DSP operations.
- Run multilingual Faster Whisper Base with automatic language detection or English and Hindi selection. Edit timestamped segments and export TXT, JSON, SRT, and VTT.
- Generate and download English speech from the local Piper Alba voice.
- Review local jobs, model availability, and the in-app Guide.

VoiceMind combines deterministic signal processing with pretrained speech inference. ASR generates text conditioned on audio. TTS generates audio conditioned on text. VAD locates probable speech. Each can be measured independently.

## Architecture

```mermaid
flowchart LR
    UI[Dashboard and browser workspaces] --> API[FastAPI]
    UI --> MIC[MediaRecorder]
    MIC --> API
    API --> MEDIA[FFprobe and FFmpeg]
    MEDIA --> DATA[(Local media and SQLite)]
    API --> JOB[Bounded CPU job worker]
    JOB --> DSP[NumPy DSP and energy VAD]
    JOB --> ASR[Faster Whisper Base and Silero]
    JOB --> TTS[Piper Alba through ONNX Runtime]
    DSP --> DATA
    ASR --> DATA
    TTS --> DATA
```

Media is validated and stored locally. The ASR worker decodes 16 kHz mono PCM, runs optional Silero VAD, then passes audio through Whisper to produce segment timestamps. Piper phonemizes text and synthesizes a WAV at the voice’s native sample rate. Browser capture uses batch transcription after recording and preview.

## Run it

See [Running Instructions](RUNNING_INSTRUCTIONS.md) for setup, model downloads, frontend build, local and Docker runs, tests, and troubleshooting. The stack is FastAPI, SQLite, FFmpeg, NumPy, CTranslate2, Faster Whisper, Piper, and a browser-native JavaScript interface built by Vite.

## Evaluation and learning

See [Evaluation Report](docs/EVALUATION_REPORT.md) for measured WER, CER, latency, RTF, and limitations. The [learning notes](docs/LEARNING_NOTES.md), [architecture](docs/ARCHITECTURE.md), and [interview questions](docs/INTERVIEW_QUESTIONS.md) cover the AI and engineering concepts. [Project status](PROJECT_STATUS.md) gives the implementation and verification handoff.

## Screenshots

### Dashboard

![VoiceMind dashboard with app introduction, project idea, and local model status](docs/screenshots/dashboard.png)

### Audio & Transcription

![VoiceMind audio workspace with waveform and editable transcript](docs/screenshots/transcription.png)

### Text-to-Speech

![VoiceMind text-to-speech workspace with voice settings and generated audio](docs/screenshots/speech.png)

### In-app Guide

![VoiceMind step-by-step usage guide](docs/screenshots/guide.png)

## Privacy and scope

The app processes recordings on the machine serving VoiceMind. The repository omits local audio, generated speech, experimental datasets, and model weights. The MVP is designed as a single-user localhost workspace. Odia ASR requires a separate supported checkpoint, and the installed TTS voice is English. Incremental captioning, anonymous diarization, and transcript intelligence are future extensions.
