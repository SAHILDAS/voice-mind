# Model selection

| Asset | Revision or runtime | License and role |
|---|---|---|
| Faster Whisper Base | `ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66` | MIT-listed checkpoint. Multilingual Transformer ASR. About 148 MB to download. CPU INT8. |
| Piper Alba medium | `0ca208afc2a2ee102b1e961e72e0a7e4907be3d0` | CC BY 4.0 voice attribution per its pinned upstream card. VITS-derived English ONNX voice, about 63 MB. |
| Piper runtime | Tested with `piper-tts 1.9.0` and ONNX Runtime `1.32.0` | GPL-3.0-or-later engine. Engine and voice terms are separate. |
| Silero VAD | Bundled by Faster Whisper `1.2.1` | MIT-licensed VAD model used in the ASR path. |

Tiny (about 78 MB) is an alternative when reducing memory or latency. Small (about 486 MB) is a candidate when measured quality justifies more compute. Base allows measurement at modest CPU cost. Initial estimates were 0.6–1.3 GiB for Base and 0.2–0.6 GiB for the Piper process. See the evaluation report for the combined process high-water mark. AI4Bharat IndicConformer is a candidate for Odia and needs separate provisioning and evaluation. Only Base and Alba were provisioned.

- [SYSTRAN checkpoint](https://huggingface.co/Systran/faster-whisper-base)
- [Pinned Alba model card and dataset attribution](https://huggingface.co/rhasspy/piper-voices/blob/0ca208afc2a2ee102b1e961e72e0a7e4907be3d0/en/en_GB/alba/medium/MODEL_CARD)
- [Piper runtime](https://github.com/OHF-Voice/piper1-gpl)
- [Silero VAD](https://github.com/snakers4/silero-vad)
