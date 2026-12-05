# Speech AI interview questions

## Fundamentals

1. **What is a sound wave?** A pressure variation propagating through a medium.
2. **What does amplitude measure?** The magnitude of the pressure variation, or its normalized digital representation.
3. **What does frequency measure?** Cycles per second, expressed in hertz.
4. **How are wavelength and frequency related?** Wavelength is propagation speed divided by frequency.
5. **What is phase?** The position within a cycle relative to a reference.
6. **What is sampling?** Measuring signal amplitude at discrete time intervals.
7. **What is the Nyquist frequency?** Half the sampling rate.
8. **What is aliasing?** Ambiguous folding of frequencies above Nyquist into lower observed frequencies.
9. **How do you avoid aliasing while downsampling?** Low-pass filter before discarding samples.
10. **Can upsampling recover discarded bandwidth?** Interpolation adds sample points without adding the original lost information.
11. **What does bit depth control?** The number of available quantization levels and the ideal quantization noise floor.
12. **What is a PCM frame?** A set of simultaneous quantized samples, one for each channel.
13. **How do you compute audio duration from PCM?** Divide frame count by sample rate.
14. **What is uncompressed PCM bitrate?** Multiply sample rate, bit depth and number of channels.
15. **What causes clipping?** Values exceed the representable amplitude and saturate.
16. **What is dBFS?** Logarithmic level relative to digital full scale.
17. **What is SNR?** The ratio of signal power to noise power, normally expressed in decibels.
18. **What is the distinction between codec and container?** A codec encodes or decodes media data, and a container packages streams and metadata.
19. **How do FFmpeg and FFprobe differ?** FFprobe inspects media streams and format metadata, and FFmpeg decodes, filters, encodes, and muxes them.
20. **Why do many ASR systems use 16 kHz mono?** It contains much of the speech band with lower sample and channel counts and matches pretrained model input.

## DSP, recognition and synthesis

21. **What does a Fourier transform represent?** A signal as frequency components with magnitudes and phases.
22. **What is an FFT?** An efficient algorithm to compute the discrete Fourier transform.
23. **What is an STFT?** A sequence of Fourier transforms across time-local windows.
24. **What does windowing do?** It reduces discontinuities at finite frame boundaries and changes spectral leakage behavior.
25. **What are frame size and hop size?** Frame size sets analysis support, and hop size sets the interval between analysis frames.
26. **How do waveform and spectrogram differ?** The waveform plots amplitude over time. The spectrogram plots spectral content across time and frequency.
27. **Why use a Mel scale?** It groups frequency bins with finer resolution at lower frequencies, roughly following perception.
28. **What is an MFCC?** A coefficient derived from a cosine transform of log-Mel filter-bank energies.
29. **What is the spectral centroid?** The energy-weighted center of a spectrum, using a stated magnitude or power weighting.
30. **What is fundamental frequency?** The repetition rate of a periodic component, related to perceived pitch.
31. **When can denoising hurt ASR?** A strong filter can erase low-energy speech cues and introduce artifacts.
32. **What does a traditional ASR pipeline combine?** Acoustic modeling, pronunciation information, and language modeling during decoding.
33. **What is CTC?** A training objective summing over frame alignments, with blanks and label collapse mapping them to text.
34. **How does a transducer differ from CTC?** The prediction component conditions decoding on prior labels.
35. **How does Whisper convert audio into text?** It encodes log-Mel frames and autoregressively decodes text and timestamp tokens using cross-attention.
36. **How do Whisper and Faster Whisper differ?** Whisper defines the model architecture and trained weights. Faster Whisper runs compatible models through CTranslate2.
37. **How do greedy decoding and beam search differ?** Greedy decoding keeps one next-token choice, and beam search maintains multiple prefix candidates.
38. **Why can ASR hallucinate during silence?** A generative decoder can prefer plausible language when acoustic evidence is weak.
39. **How does VAD improve recognition?** It gates silent regions, saving compute and reducing opportunities for silence hallucinations.
40. **How do VAD and diarization differ?** VAD estimates speech timing. Diarization assigns anonymous speaker groups to time regions.
41. **How do TTS systems generate speech?** They use text or pronunciation inputs to predict acoustic structure and generate a waveform.
42. **What is phonemization?** Mapping text to a language-specific sequence of pronunciation units.
43. **What is prosody?** The timing, stress, intonation, pitch and rhythm of an utterance.
44. **What does a vocoder do?** It converts a representation such as a Mel spectrogram into waveform samples.
45. **How do Tacotron and FastSpeech differ?** Tacotron emits acoustic frames autoregressively, while FastSpeech predicts durations and emits frames in parallel.
46. **What is VITS?** A variational, adversarial text-to-waveform architecture with flow-based latent modeling.
47. **Why is Piper suitable for CPU speech synthesis?** It uses compact voice models and optimized ONNX inference.
48. **What is a speech embedding?** A learned vector representation that may preserve phonetic, semantic, speaker or other properties depending on the training objective.

## Engineering and evaluation

49. **Why does ASR quality vary by language?** Training coverage, spoken variety, script tokenization and vocabulary coverage differ.
50. **How would you evaluate Hindi and Odia ASR?** Verify checkpoint support, use audited references in each script, report normalized WER/CER separately, and inspect script and detection failures.
51. **What is code-switching?** A speaker alternates between languages within a passage or utterance.
52. **What is the difference between transcription and translation?** Transcription represents spoken words in text of the source language. Translation renders content in a target language.
53. **How would you collect microphone speech in a browser?** Request permission after a user action, capture with MediaRecorder or AudioWorklet, stop tracks on completion, and give the user feedback about capture.
54. **What do WebSockets offer for audio streaming?** One persistent bidirectional transport for chunks, control messages, and transcript events.
55. **What is backpressure?** A mechanism that bounds queued data and signals producers when consumers cannot keep up.
56. **How does native streaming differ from chunked batch recognition?** Native streaming reuses model state over time. Chunked batch inference repeatedly processes excerpts.
57. **How would you prevent duplicate words in overlapping chunks?** Align candidates using timestamps or a matching suffix/prefix and only commit a stable region once.
58. **How is WER calculated?** Add word insertions, substitutions and deletions, then divide by reference word count.
59. **How is CER calculated?** Apply the same edit-distance calculation to character units under a fixed normalization policy.
60. **What does RTF below one mean?** Processing took less time than the duration of the audio.
61. **How would you optimize CPU inference?** Benchmark quantization, checkpoint size, beam depth, thread count, batching and VAD on representative clips.
62. **How would you evaluate TTS quality?** Track generation time and validity, then assess pronunciation, naturalness, prosody, and intelligibility with human listening.
63. **How would you protect sensitive customer audio?** Require appropriate authorization and consent, encrypt storage and transport, bound access, redact logs, and apply retention and deletion.
64. **How would you design a production voice call platform?** Use consent-aware telephony or WebRTC ingress, streaming ASR, turn-taking and interruption handling, synthesis egress, observability, load controls and human escalation. The local VoiceMind workspace exercises media and inference foundations.
65. **How do you measure cold start fairly?** Measure package and checkpoint loading separately from warm model inference, and describe which caches are cleared.
66. **Why split human and synthetic evaluation?** Synthetic recordings are reproducible and useful for probes, while human recordings capture natural speaker differences, room noise and spontaneous delivery.
