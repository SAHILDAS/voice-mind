# Text-to-Speech

Speech synthesis first establishes how written symbols should sound. Normalization expands numbers and abbreviations, phonemization maps spelling to pronunciation, and prosody includes pitch, rhythm, timing and intonation. A vocoder converts acoustic representations to waveform samples. Neural models may integrate the acoustic and waveform stages.

Tacotron and Tacotron 2 use autoregressive acoustic generation. FastSpeech and FastSpeech 2 predict durations and generate frames in parallel. VITS combines variational learning, flow-based components and adversarial waveform generation. HiFi-GAN is a neural vocoder. Neural codec systems can generate discrete audio representations before decoding them.

VoiceMind uses the CPU ONNX Piper Alba voice. It generates 22,050 Hz WAV audio and exposes speed through duration scaling. In the first smoke run it generated 4.88 seconds of audio in 262 ms after loading. TTS model availability depends on the voice checkpoint, language, and voice-specific terms. Use the in-app player to review pronunciation, especially dates and technical words.
