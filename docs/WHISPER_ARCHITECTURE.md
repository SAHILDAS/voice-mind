# Whisper architecture

Whisper converts 16 kHz mono audio to a log-Mel spectrogram and uses a Transformer encoder to form contextual acoustic representations. Positional embeddings encode order. The decoder uses causal self-attention over generated tokens and cross-attention over the encoded audio. Language and task tokens control the request. Timestamp tokens anchor transcript boundaries. Long recordings are processed across windows with policies for silence, context, and decoding fallback.

Standard multilingual Whisper can transcribe supported languages or translate speech into English. A Hindi transcript preserves the language of the source. Hindi-to-English translation changes it. VoiceMind runs translation as an evaluation experiment.

Faster Whisper is an optimized Whisper runtime built on CTranslate2. It supports quantized execution and CPU threads. VoiceMind runs Base with INT8 and four CPU threads. Cold setup is timed independently of segment generation, since the decoder returns a lazy iterator. On the initial synthetic smoke clip, inference took 739 ms for 4.88 s of audio, with some brand-name and vocabulary errors. The evaluation report records human-speech results separately.
