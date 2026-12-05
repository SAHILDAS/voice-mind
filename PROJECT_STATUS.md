# VoiceMind project status

**Phase 7 complete for the local batch MVP.** The approved continuation replaced per-phase approval stops. VoiceMind runs on Python 3.12 and Node 24 with local SQLite, a bounded CPU worker, and a Vite production build.

| Phase | Delivered and verified |
|---|---|
| 0 | Environment, model, scope and architecture review. |
| 1 | DSP experiment recovered 440 and 1,200 Hz tones and the 2,500 Hz alias. Produced a waveform, STFT, log-Mel plot, and energy-VAD span. |
| 2 | Media upload, FFprobe validation, video extraction, waveform and preview, six derivative operations, SQLite, job state, and cleanup. |
| 3 | Real Whisper Base CPU inference, English and Hindi decoding, segment edits and four export formats, Silero and energy VAD, and measured accuracy and speed. |
| 4 | Real Piper Alba CPU synthesis, speed control, audio playback and WAV download. |
| 5 | Landing dashboard, audio workspace, synthesis, history, guide, theme, responsive layout, and browser microphone recording. Chunk replay is an offline experiment. |
| 6 | Backend integration and security suite, browser smoke test, production frontend bundle, benchmark scripts, Docker recipe and CI. |
| 7 | Screenshots, setup documentation, learning guides, interview Q&A, and actual evaluation report. |

## Models and validation

- Faster Whisper Base revision `ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66`, CPU INT8. UI offers auto, English, and Hindi.
- Piper `en_GB-alba-medium` revision `0ca208afc2a2ee102b1e961e72e0a7e4907be3d0`, English WAV at 22,050 Hz.
- Seven backend tests passed. Chromium exercised real ASR and TTS, transcript edits and export, guide, history, simulated microphone capture, and responsive dashboard. JavaScript syntax check and Vite bundle passed.
- On the 17 human FLEURS clips, English forced beam-5 scored 8.02% WER and 3.47% CER. Hindi forced beam-1 scored 103.72% WER and 88.71% CER. Six synthesis probes ran at RTF 0.086–0.180. See the [evaluation report](docs/EVALUATION_REPORT.md).

## Decisions and open items

The implementation uses browser-native JavaScript and SQLite with an idempotent startup schema. React, PostgreSQL and Alembic were candidate stack elements in planning. Evaluation results are external JSON and Markdown, and job outcomes are stored in SQLite. The data model preserves original transcript text alongside edits.

The microphone UI uses batch transcription. The experimental chunk replay degraded recognition quality. Hindi requires review, Odia ASR and non-English TTS are unavailable, and testing used a simulated microphone. Compose configuration was validated. Docker container execution and a physical microphone pass remain unverified. Run locally with [Running Instructions](RUNNING_INSTRUCTIONS.md).

Suggested commit message: `Build VoiceMind local speech intelligence studio`.
