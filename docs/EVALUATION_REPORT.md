# CPU speech evaluation

This run used the AMD Ryzen 5 7430U laptop with 12 logical CPUs, Ubuntu, Python 3.12, Faster Whisper 1.2.1, CTranslate2 4.9.2, Piper 1.9.0, and ONNX Runtime 1.32.0. Whisper used CPU INT8, four threads, Silero VAD, and the pinned Base revision. The combined evaluator peaked at **655 MiB RSS**. The detailed local report records each case, hypothesis, and timing.

## Human ASR

The benchmark used 10 US English and seven Hindi readings from the first eligible members of the corresponding test archives at [Google FLEURS revision 86d16ae](https://huggingface.co/datasets/google/fleurs/tree/86d16aee3bf3cff25a23a354882b8e36a721f9b1), CC BY 4.0. `evaluation/fetch_fleurs.py` reconstructs that subset without retaining the full corpus. JiWER compares NFC-normalized, case-folded strings with Unicode punctuation replaced by spaces and whitespace collapsed. WER uses word units, and CER uses Python Unicode code points including spaces.

| Language | Decoding | WER | CER | Mean inference | p95 inference | Median RTF |
|---|---|---:|---:|---:|---:|---:|
| English | Auto, beam 1 | 8.96% | 3.97% | 2,337 ms | 2,797 ms | 0.230 |
| English | Forced, beam 1 | 8.96% | 3.97% | 1,320 ms | 1,531 ms | 0.132 |
| English | Forced, beam 5 | 8.02% | 3.47% | 1,482 ms | 1,970 ms | 0.167 |
| Hindi | Auto, beam 1 | 109.57% | 87.68% | 4,771 ms | 11,458 ms | 0.231 |
| Hindi | Forced, beam 1 | 103.72% | 88.71% | 4,347 ms | 9,677 ms | 0.286 |
| Hindi | Forced, beam 5 | 111.17% | 92.92% | 3,561 ms | 10,848 ms | 0.155 |

Auto language detection correctly labeled all 17 clips, while Hindi transcription produced substantial substitutions and insertions. Insertions can raise WER above 100%. A larger beam helped slightly on this English subset and made the Hindi WER worse. Odia was excluded because the checkpoint lacks an Odia token. These are small convenience samples with no broad accent or code-switching claims. Timings exclude upload, decode, and queueing and depend on laptop workload.

## Controlled probes

- **VAD.** On one known silence-padded utterance, the fixed RMS threshold missed the quiet source, giving precision, recall, and F1 of zero under the evaluator’s zero-prediction convention. Silero scored 1.000 precision, 0.806 recall, and 0.893 F1. The entire source utterance duration was used as a proxy speech interval, so intra-utterance pauses count toward this rough measurement.
- **Preprocessing.** On one deterministic additive-noise English clip, unprocessed noisy WER was 157.89%, normalization 152.63%, trimming 163.16%, and denoising 142.11%. Repetitions and invented substitutions dominated. The denoising result remains poor and does not establish a general benefit.
- **TTS.** Six Alba probes produced 22,050 Hz WAV files between 1.36 and 4.27 seconds. Inference took 123–365 ms and RTF ranged from 0.086 to 0.180. Voice setup took 509 ms for the first probe. Increasing speed from 1.0× to 1.25× shortened all three prompts. The browser verified playable WAV structure and download. Formal listening scores were not collected.
- **Hindi speech translation.** One FLEURS utterance about unstable atomic nuclei was decoded to English in 4,826 ms. The translation included “a kind of Kendra” and altered the meaning, illustrating that a supported translation task still needs quality review.
- **Microphone workflow.** The browser smoke test captured and uploaded a synthetic microphone stream. The shipping application uses batch transcription after recording, so there is no UI first-partial latency figure.

Reproduce with `python evaluation/fetch_fleurs.py` and `python -m evaluation.run`. The public repository includes the evaluator and summary, while recordings and complete per-clip artifacts stay under local `data/`.

The separate [chunk replay experiment](STREAMING_AUDIO.md#chunk-replay-experiment) estimated **5.16 s** to first partial and measured **0.95 s** tail decode. Chunk WER was **47.62%** versus **9.52%** for batch on the same clip. First ASR model setup in the human benchmark took **889 ms**. Some forced-Hindi outputs switched scripts entirely or rendered English words, even when auto-detection had identified the source language correctly.
