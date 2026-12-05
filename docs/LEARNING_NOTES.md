# Learning notes

- [Audio Fundamentals](AUDIO_FUNDAMENTALS.md) explains sampling, channels, codec containers, quantization and clipping.
- [Digital Signal Processing](DIGITAL_SIGNAL_PROCESSING.md) connects waveform, FFT, STFT, and log-Mel plots to reproducible audio.
- [Speech Recognition](SPEECH_RECOGNITION.md) and [Whisper Architecture](WHISPER_ARCHITECTURE.md) explain decoder choices and why measuring the lazy segment iterator matters.
- [VAD](VOICE_ACTIVITY_DETECTION.md), [TTS](TEXT_TO_SPEECH.md), and [Multilingual Speech AI](MULTILINGUAL_SPEECH_AI.md) explain each inference path and its quality limits.
- [Streaming Audio](STREAMING_AUDIO.md) documents the actual batch recording flow and the engineering needed for incremental captions.
- [Evaluation Report](EVALUATION_REPORT.md) records preprocessing effects, CPU performance, and differences between languages. Compare configurations on identical clips and preserve the source timeline when trimming a derivative.

The first synthesis smoke test showed that real local inference works without a paid provider. The matching ASR run produced readable timestamps but confused “VoiceMind” and other spoken words. This illustrates why model throughput and transcription accuracy should be reported independently. Future study should include consented code-switching samples, annotated speech boundaries, chunk overlap evaluation, and accent coverage.
