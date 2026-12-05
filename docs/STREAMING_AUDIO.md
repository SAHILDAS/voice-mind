# Streaming audio

VoiceMind uses MediaRecorder to collect chunks from a user-approved microphone. On stop, it assembles those chunks into one playable media blob. The user previews the result and explicitly uploads it. FFmpeg decodes it before the batch inference worker runs.

Native streaming ASR maintains state and can emit new output as audio arrives. Chunked inference uses a batch model on successive excerpts. A future browser AudioWorklet can deliver PCM to a WebSocket with sequence numbers. A bounded buffer must account for sample positions, resampling state, connection stalls, and discontinuities. Monotonic timestamps and overlapping windows help prevent dropped or duplicated words at chunk edges. Backpressure protects latency by rejecting input or discarding superseded partial requests according to an explicit policy.

Capture-to-first-partial latency includes accumulation time, network time, queue delay, and inference. Finalization latency starts when input stops. VoiceMind’s shipping microphone flow is batch. The measured laptop RTF is evidence about compute speed, while a streaming transport and overlap policy require their own tests.

## Chunk replay experiment

Run `python -m experiments.chunks` after preparing the FLEURS subset. An 8.76-second English clip replayed in four-second windows with one-second overlap produced an estimated 5.16 seconds to first partial and 0.95 seconds to decode the tail. Midpoint stitching gave 47.62% WER, compared with 9.52% for batch decoding of the same clip. These estimates omit browser transport and scheduling. The quality regression is the reason the workspace ships with microphone-to-batch transcription.
